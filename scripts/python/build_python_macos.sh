#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/python/lib/build_common.sh
source "$root_dir/scripts/python/lib/build_common.sh"

version="$(project_version)"
build_dir="$root_dir/build"
stage_build_dir="$root_dir/build.stage.$$"
arch="$(normalize_arch)"
dist_dir="$root_dir/dist/macos/$arch"
stage_dist_parent="$root_dir/dist/.stage"
stage_dist_dir="$stage_dist_parent/python-macos-$arch-$$"
# shellcheck disable=SC2034
old_dist_dir="$dist_dir.previous.$$"
package_dir="$stage_build_dir/package"
cli_dist_dir="$stage_build_dir/cli-dist"
app_dist_dir="$stage_build_dir/app-dist"
app_name="NMR5-PyQt6"
bundle_identifier="br.com.menon.nmr5.pyqt6"
zip_path="$stage_dist_dir/nmr5-pyqt-$version-macos-$arch.zip"
dmg_path="$stage_dist_dir/nmr5-pyqt-$version-macos-$arch.dmg"

trap cleanup_failed_build EXIT
prepare_stage

run_pyinstaller "nmr5_pyqt" "$cli_dist_dir"
run_pyinstaller "$app_name" "$app_dist_dir" --windowed --osx-bundle-identifier "$bundle_identifier"

cp -R "$cli_dist_dir/nmr5_pyqt" "$stage_dist_dir/nmr5_pyqt_runtime"
cat >"$stage_dist_dir/nmr5_pyqt" <<'SH'
#!/usr/bin/env bash
set -euo pipefail

app_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$app_dir/nmr5_pyqt_runtime/nmr5_pyqt" "$@"
SH
chmod +x "$stage_dist_dir/nmr5_pyqt"
cp -R "$app_dist_dir/$app_name.app" "$stage_dist_dir/$app_name.app"
finalize_macos_app "$stage_dist_dir/$app_name.app" "NMR5 PyQt6" "$bundle_identifier" "$version"
remove_macos_metadata "$stage_dist_dir"

mkdir -p "$package_dir"
cp "$stage_dist_dir/nmr5_pyqt" "$package_dir/nmr5_pyqt"
cp -R "$stage_dist_dir/nmr5_pyqt_runtime" "$package_dir/nmr5_pyqt_runtime"
cp -R "$stage_dist_dir/$app_name.app" "$package_dir/$app_name.app"
remove_macos_metadata "$package_dir"
COPYFILE_DISABLE=1 ditto -c -k --norsrc "$package_dir" "$zip_path"

if command -v hdiutil >/dev/null 2>&1; then
    if hdiutil create -ov -format UDZO -srcfolder "$package_dir" -volname "$app_name PyQt6" "$dmg_path"; then
        :
    elif [[ "${NMR5_REQUIRE_DMG:-0}" == "1" ]]; then
        echo "hdiutil failed and NMR5_REQUIRE_DMG=1 is enabled." >&2
        exit 1
    else
        rm -f "$dmg_path"
        echo "hdiutil failed in this environment. App and zip were created. Dmg was skipped." >&2
    fi
elif [[ "${NMR5_REQUIRE_DMG:-0}" == "1" ]]; then
    echo "hdiutil not found and NMR5_REQUIRE_DMG=1 is enabled." >&2
    exit 1
else
    echo "hdiutil not found. App and zip were created. Dmg was skipped." >&2
fi

publish_dist
remove_macos_metadata "$root_dir/dist"
rm -rf "$build_dir" "$stage_build_dir"
remove_macos_metadata "$root_dir/dist"
trap - EXIT

echo "Python build finished. Products in: $dist_dir"
