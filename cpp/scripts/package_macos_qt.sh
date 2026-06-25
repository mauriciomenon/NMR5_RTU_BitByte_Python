#!/usr/bin/env bash
set -Eeuo pipefail

exe_path="${1:?missing executable path}"
out_dir="${2:?missing output directory}"
version="${3:?missing version}"

app_name="NMR5"
bundle_executable="$app_name"
bundle_dir="$out_dir/$app_name.app"
zip_path="$out_dir/nmr5-qml-$version-macos-with-qt.zip"
dmg_path="$out_dir/nmr5-qml-$version-macos-with-qt.dmg"
deploy_log="$out_dir/macdeployqt.log"
build_dir="$(cd "$(dirname "$exe_path")" && pwd)"
stage_parent="$out_dir/.stage"
stage_dir="$stage_parent/package-$$"
stage_bundle_dir="$stage_dir/$app_name.app"
stage_zip_path="$stage_dir/$(basename "$zip_path")"
stage_dmg_path="$stage_dir/$(basename "$dmg_path")"
stage_deploy_log="$stage_dir/macdeployqt.log"
stage_lib_dir="$stage_dir/lib"

cleanup_stage() {
    rm -rf "$stage_dir"
    rmdir "$stage_parent" 2>/dev/null || true
    if [[ -d "$out_dir" ]]; then
        find "$out_dir" -name .DS_Store -type f -delete
    fi
}

publish_outputs() {
    mkdir -p "$out_dir"
    rm -rf "$bundle_dir" "$zip_path" "$dmg_path" "$deploy_log" "${out_dir:?}/lib"
    mv "$stage_bundle_dir" "$bundle_dir"
    mv "$stage_zip_path" "$zip_path"
    if [[ -f "$stage_dmg_path" ]]; then
        mv "$stage_dmg_path" "$dmg_path"
    fi
    if [[ -f "$stage_deploy_log" ]]; then
        mv "$stage_deploy_log" "$deploy_log"
    fi
    find "$out_dir" -name .DS_Store -type f -delete
}

if [[ ! -x "$exe_path" ]]; then
    echo "Executable not found or not executable: $exe_path" >&2
    exit 2
fi

macdeployqt_path="${MACDEPLOYQT:-}"
if [[ -z "$macdeployqt_path" ]]; then
    macdeployqt_path="$(command -v macdeployqt || true)"
fi
if [[ -z "$macdeployqt_path" || ! -x "$macdeployqt_path" ]]; then
    echo "macdeployqt not found. Install Qt tools or set MACDEPLOYQT." >&2
    exit 2
fi

trap cleanup_stage EXIT
rm -rf "$stage_dir"
mkdir -p "$stage_bundle_dir/Contents/MacOS" "$stage_bundle_dir/Contents/Resources"
cp "$exe_path" "$stage_bundle_dir/Contents/MacOS/$bundle_executable"
chmod +x "$stage_bundle_dir/Contents/MacOS/$bundle_executable"

cat >"$stage_bundle_dir/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
    "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>$bundle_executable</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleIdentifier</key>
    <string>br.com.menon.nmr5qml</string>
    <key>CFBundleName</key>
    <string>NMR5</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>$version</string>
    <key>CFBundleVersion</key>
    <string>$version</string>
    <key>LSMinimumSystemVersion</key>
    <string>26.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
PLIST
printf 'APPL????' >"$stage_bundle_dir/Contents/PkgInfo"

qt_lib_dir="$(cd "$(dirname "$macdeployqt_path")/../lib" && pwd)"
qt_link_dir="$build_dir/lib"
deploy_link_dir="$stage_lib_dir"
mkdir -p "$qt_link_dir" "$deploy_link_dir"
for framework in "$qt_lib_dir"/Qt*.framework; do
    [[ -e "$framework" ]] || continue
    ln -sfn "$framework" "$qt_link_dir/$(basename "$framework")"
    ln -sfn "$framework" "$deploy_link_dir/$(basename "$framework")"
done
"$macdeployqt_path" "$stage_bundle_dir" \
    -libpath="$qt_lib_dir" \
    -no-codesign \
    -verbose=1 \
    2>&1 | tee "$stage_deploy_log"

if grep -q "ERROR:" "$stage_deploy_log"; then
    echo "macdeployqt reported errors. See $stage_deploy_log" >&2
    exit 1
fi

if command -v codesign >/dev/null 2>&1; then
    codesign --force --deep --sign - "$stage_bundle_dir"
fi

COPYFILE_DISABLE=1 ditto -c -k --norsrc --keepParent "$stage_bundle_dir" "$stage_zip_path"
if command -v hdiutil >/dev/null 2>&1; then
    echo "Creating dmg at $stage_dmg_path"
    if hdiutil create -ov -format UDZO -srcfolder "$stage_bundle_dir" -volname "$app_name" "$stage_dmg_path"; then
        publish_outputs
        echo "Created $zip_path"
        echo "Created $dmg_path"
    elif hdiutil create -ov -format UDBZ -srcfolder "$stage_bundle_dir" -volname "$app_name" "$stage_dmg_path"; then
        publish_outputs
        echo "Created $zip_path"
        echo "Created $dmg_path with fallback format"
    else
        msg="hdiutil failed in this environment. Bundle and zip were created. Dmg was skipped."
        if [[ "${NMR5_REQUIRE_DMG:-0}" == "1" ]]; then
            echo "$msg Use NMR5_REQUIRE_DMG=1 to force fail on this step." >&2
            exit 1
        fi
        publish_outputs
        echo "Created $zip_path"
        echo "$msg" >&2
        exit 0
    fi
else
    msg="hdiutil not found in this environment. Bundle and zip were created. Dmg was skipped."
    if [[ "${NMR5_REQUIRE_DMG:-0}" == "1" ]]; then
        echo "$msg Use NMR5_REQUIRE_DMG=1 to force fail on this step." >&2
        exit 1
    fi
    publish_outputs
    echo "Created $zip_path"
    echo "$msg" >&2
fi
