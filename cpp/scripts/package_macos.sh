#!/usr/bin/env bash
set -Eeuo pipefail

exe_path="${1:?missing executable path}"
out_dir="${2:?missing output directory}"
version="${3:?missing version}"

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source_qml_dir="$root_dir/qml"
app_name="NMR5 RTU"
bundle_executable="$app_name"
bundle_dir="$out_dir/$app_name.app"
zip_path="$out_dir/nmr5-rtu-$version-macos-with-qt.zip"
dmg_path="$out_dir/nmr5-rtu-$version-macos-with-qt.dmg"
deploy_log="$out_dir/macdeployqt.log"
build_dir="$(cd "$(dirname "$exe_path")" && pwd)"
stage_parent="$out_dir/.stage"
stage_dir="$stage_parent/package-$$"
stage_bundle_dir="$stage_dir/$app_name.app"
stage_zip_path="$stage_dir/$(basename "$zip_path")"
stage_dmg_path="$stage_dir/$(basename "$dmg_path")"
stage_deploy_log="$stage_dir/macdeployqt.log"
stage_lib_dir="$stage_dir/lib"
entitlements_path="$stage_dir/nmr5-rtu.entitlements.plist"

remove_macos_metadata() {
    local target_path="$1"

    [[ -e "$target_path" ]] || return 0
    if [[ -d "$target_path" ]]; then
        find "$target_path" -name .DS_Store -type f -delete
    fi
    if command -v xattr >/dev/null 2>&1; then
        xattr -cr "$target_path" 2>/dev/null || true
    fi
}

copy_qml_module() {
    local module_path="$1"
    local source_dir="$qt_qml_dir/$module_path"
    local target_dir="$stage_bundle_dir/Contents/Resources/qml/$module_path"

    if [[ ! -d "$source_dir" ]]; then
        echo "Qt QML module not found: $source_dir" >&2
        exit 2
    fi
    rm -rf "$target_dir"
    mkdir -p "$(dirname "$target_dir")"
    cp -R -L "$source_dir" "$target_dir"
}

is_macho_file() {
    local candidate_path="$1"

    file "$candidate_path" | grep -q "Mach-O"
}

sign_nested_code() {
    local candidate_path
    local framework_path

    while IFS= read -r -d '' candidate_path; do
        [[ "$candidate_path" != *".framework/"* ]] || continue
        if is_macho_file "$candidate_path"; then
            codesign --force --options runtime --sign - "$candidate_path"
        fi
    done < <(find "$stage_bundle_dir/Contents" -type f \( -perm -111 -o -name "*.dylib" -o -name "*.so" \) -print0)

    while IFS= read -r -d '' framework_path; do
        codesign --force --options runtime --sign - "$framework_path"
    done < <(find "$stage_bundle_dir/Contents" -type d -name "*.framework" -print0)
}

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
if [[ ! -d "$source_qml_dir" ]]; then
    echo "QML directory not found: $source_qml_dir" >&2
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

# Values go in through %s, so the format must stay free of other % and backslashes.
printf '<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
    "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>%s</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleIdentifier</key>
    <string>br.com.menon.nmr5.rtu</string>
    <key>CFBundleName</key>
    <string>NMR5 RTU</string>
    <key>CFBundleDisplayName</key>
    <string>NMR5 RTU</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>%s</string>
    <key>CFBundleVersion</key>
    <string>%s</string>
    <key>LSMinimumSystemVersion</key>
    <string>26.0</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
' "$bundle_executable" "$version" "$version" >"$stage_bundle_dir/Contents/Info.plist"
printf 'APPL????' >"$stage_bundle_dir/Contents/PkgInfo"

qt_lib_dir="$(cd "$(dirname "$macdeployqt_path")/../lib" && pwd)"
qt_prefix="$(cd "$(dirname "$macdeployqt_path")/.." && pwd)"
qt_qml_dir=""
for candidate_path in "$qt_prefix/share/qt/qml" /opt/homebrew/share/qt/qml /usr/local/share/qt/qml; do
    [[ -d "$candidate_path" ]] || continue
    qt_qml_dir="$candidate_path"
    break
done
if [[ -z "$qt_qml_dir" ]]; then
    echo "Qt QML module root not found. Install Qt QML modules or set a standard Qt prefix." >&2
    exit 2
fi
qt_link_dir="$build_dir/lib"
deploy_link_dir="$stage_lib_dir"
mkdir -p "$qt_link_dir" "$deploy_link_dir"
for framework in "$qt_lib_dir"/Qt*.framework; do
    [[ -e "$framework" ]] || continue
    framework_name="$(basename "$framework")"
    ln -sfn "$framework" "$qt_link_dir/$framework_name"
    ln -sfn "$framework" "$deploy_link_dir/$framework_name"
done
deploy_args=("$stage_bundle_dir" "-libpath=$qt_lib_dir" "-no-codesign" "-verbose=1")
"$macdeployqt_path" "${deploy_args[@]}" 2>&1 | tee "$stage_deploy_log"

if grep -q "ERROR:" "$stage_deploy_log"; then
    echo "macdeployqt reported errors. See $stage_deploy_log" >&2
    exit 1
fi

copy_qml_module "QtQuick/Controls"
copy_qml_module "QtQuick/Templates"
copy_qml_module "QtQuick/Layouts"
copy_qml_module "QtQuick/Window"
printf '%s\n' \
    '[Paths]' \
    'Plugins = PlugIns' \
    'Imports = Resources/qml' \
    'QmlImports = Resources/qml' \
    'Qml2Imports = Resources/qml' \
    >"$stage_bundle_dir/Contents/Resources/qt.conf"
"$macdeployqt_path" "${deploy_args[@]}" 2>&1 | tee -a "$stage_deploy_log"
if grep -q "ERROR:" "$stage_deploy_log"; then
    echo "macdeployqt reported errors. See $stage_deploy_log" >&2
    exit 1
fi

remove_macos_metadata "$stage_bundle_dir"
if command -v codesign >/dev/null 2>&1; then
    printf '%s\n' \
        '<?xml version="1.0" encoding="UTF-8"?>' \
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"' \
        '    "http://www.apple.com/DTDs/PropertyList-1.0.dtd">' \
        '<plist version="1.0">' \
        '<dict>' \
        '    <key>com.apple.security.cs.disable-library-validation</key>' \
        '    <true/>' \
        '</dict>' \
        '</plist>' \
        >"$entitlements_path"
    sign_nested_code
    codesign --force --deep --options runtime --entitlements "$entitlements_path" --sign - "$stage_bundle_dir"
fi

COPYFILE_DISABLE=1 ditto -c -k --norsrc --keepParent "$stage_bundle_dir" "$stage_zip_path"
if command -v hdiutil >/dev/null 2>&1; then
    echo "Creating dmg at $stage_dmg_path"
    if hdiutil create -ov -format UDZO -srcfolder "$stage_bundle_dir" -volname "NMR5 RTU" "$stage_dmg_path"; then
        publish_outputs
        echo "Created $zip_path"
        echo "Created $dmg_path"
    elif hdiutil create -ov -format UDBZ -srcfolder "$stage_bundle_dir" -volname "NMR5 RTU" "$stage_dmg_path"; then
        publish_outputs
        echo "Created $zip_path"
        echo "Created $dmg_path with fallback format"
    else
        msg="hdiutil failed in this environment. Bundle and zip were created. Dmg was skipped."
        if [[ "${NMR5_REQUIRE_DMG:-0}" == "1" ]]; then
            echo "$msg NMR5_REQUIRE_DMG=1 is enabled, failing this step." >&2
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
        echo "$msg NMR5_REQUIRE_DMG=1 is enabled, failing this step." >&2
        exit 1
    fi
    publish_outputs
    echo "Created $zip_path"
    echo "$msg" >&2
fi
