#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/python/lib/build_common.sh
source "$root_dir/scripts/python/lib/build_common.sh"

version="$(project_version)"
build_dir="$root_dir/build"
stage_build_dir="$root_dir/build.stage.$$"
arch="$(normalize_arch)"
dist_dir="$root_dir/dist/debian/$arch"
stage_dist_parent="$root_dir/dist/.stage"
stage_dist_dir="$stage_dist_parent/python-debian-$arch-$$"
# shellcheck disable=SC2034
old_dist_dir="$dist_dir.previous.$$"
binary_dist_dir="$stage_build_dir/binary-dist"
package_root="$stage_build_dir/debroot"
package_name="nmr5-rtu-pyqt"

trap cleanup_failed_build EXIT
prepare_stage

run_pyinstaller "nmr5_rtu" "$binary_dist_dir"
cp -R "$binary_dist_dir/nmr5_rtu" "$stage_dist_dir/nmr5_rtu_runtime"
write_launcher "$stage_dist_dir/nmr5_rtu" "\$app_dir/nmr5_rtu_runtime/nmr5_rtu"

# Single-file binary for "copy and run" use, next to the onedir runtime.
run_pyinstaller "nmr5_rtu" "$stage_build_dir/onefile-dist" --onefile
cp "$stage_build_dir/onefile-dist/nmr5_rtu" "$stage_dist_dir/nmr5-rtu-pyqt-$version-debian-$arch"

mkdir -p "$package_root/DEBIAN" "$package_root/usr/local/bin" "$package_root/opt"
cp -R "$stage_dist_dir/nmr5_rtu_runtime" "$package_root/opt/nmr5_rtu"
write_launcher "$package_root/usr/local/bin/nmr5_rtu" "/opt/nmr5_rtu/nmr5_rtu"
write_deb_control "$package_root/DEBIAN/control" "$package_name" "$version" "$arch" \
    "NMR5 RTU SCADA conversion utility"

zip_from_dir "$stage_dist_dir/nmr5-rtu-pyqt-$version-debian-$arch.zip" "$stage_dist_dir" nmr5_rtu nmr5_rtu_runtime
dpkg-deb --root-owner-group --build "$package_root" "$stage_dist_dir/nmr5-rtu-pyqt-$version-debian-$arch.deb"

publish_dist
rm -rf "$build_dir" "$stage_build_dir"
trap - EXIT

echo "Python Debian build finished. Products in: $dist_dir"
