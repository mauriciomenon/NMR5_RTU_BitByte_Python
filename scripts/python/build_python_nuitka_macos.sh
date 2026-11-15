#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/python/lib/build_common.sh
source "$root_dir/scripts/python/lib/build_common.sh"

if [[ "$(uname -s)" == "Darwin" ]]; then
    printf '%s\n' \
        "Nuitka currently blocks PyQt6 standalone builds on macOS." \
        "Use ./build_macos_<arch>.sh (or scripts/python/build_python_macos.sh) for the validated PyInstaller macOS build." \
        "Use Nuitka scripts on Debian, Arch/Artix, or Windows 11." >&2
    exit 2
else
    echo "build_python_nuitka_macos.sh only targets macOS (uses ditto/codesign)." >&2
    exit 2
fi

version="$(project_version)"
build_dir="$root_dir/build"
stage_build_dir="$root_dir/build.stage.$$"
arch="$(normalize_arch)"
dist_dir="$root_dir/dist/macos/$arch/nuitka"
stage_dist_parent="$root_dir/dist/.stage"
stage_dist_dir="$stage_dist_parent/python-nuitka-macos-$arch-$$"
# shellcheck disable=SC2034
old_dist_dir="$dist_dir.previous.$$"
nuitka_output_dir="$stage_build_dir/nuitka-output"
package_dir="$stage_build_dir/package"
product_name="$app_slug-nuitka"
app_name="$app_display_name Nuitka"
zip_path="$stage_dist_dir/$product_name-$version-macos-$arch.zip"
dmg_path="$stage_dist_dir/$product_name-$version-macos-$arch.dmg"

trap cleanup_failed_build EXIT
prepare_stage

run_nuitka "$nuitka_output_dir" "$product_name"

runtime_dir="$nuitka_output_dir/SCADA_NMR5_tool.dist"
if [[ ! -x "$runtime_dir/$product_name" ]]; then
    echo "Nuitka executable not found: $runtime_dir/$product_name" >&2
    exit 2
fi

cp -R "$runtime_dir" "$stage_dist_dir/${product_name}_runtime"
write_launcher "$stage_dist_dir/$product_name" "\$app_dir/${product_name}_runtime/$product_name"

run_nuitka "$nuitka_output_dir/app" "$app_name" --macos-create-app-bundle --macos-app-name="$app_name"
if [[ -d "$nuitka_output_dir/app/SCADA_NMR5_tool.app" ]]; then
    cp -R "$nuitka_output_dir/app/SCADA_NMR5_tool.app" "$stage_dist_dir/$app_name.app"
elif [[ -d "$nuitka_output_dir/app/$app_name.app" ]]; then
    cp -R "$nuitka_output_dir/app/$app_name.app" "$stage_dist_dir/$app_name.app"
else
    echo "Nuitka app bundle was not produced; keeping executable package only." >&2
fi

mkdir -p "$package_dir"
cp "$stage_dist_dir/$product_name" "$package_dir/$product_name"
cp -R "$stage_dist_dir/${product_name}_runtime" "$package_dir/${product_name}_runtime"
if [[ -d "$stage_dist_dir/$app_name.app" ]]; then
    cp -R "$stage_dist_dir/$app_name.app" "$package_dir/$app_name.app"
fi
COPYFILE_DISABLE=1 ditto -c -k --norsrc "$package_dir" "$zip_path"

if [[ -d "$stage_dist_dir/$app_name.app" ]] && command -v hdiutil >/dev/null 2>&1; then
    if hdiutil create -ov -format UDZO -srcfolder "$package_dir" -volname "$app_name" "$dmg_path"; then
        :
    elif [[ "${NMR5_REQUIRE_DMG:-0}" == "1" ]]; then
        echo "hdiutil failed and NMR5_REQUIRE_DMG=1 is enabled." >&2
        exit 1
    else
        rm -f "$dmg_path"
        echo "hdiutil failed in this environment. Nuitka zip was created. Dmg was skipped." >&2
    fi
fi

publish_dist
rm -rf "$build_dir" "$stage_build_dir"
trap - EXIT

echo "Python Nuitka build finished. Products in: $dist_dir"
