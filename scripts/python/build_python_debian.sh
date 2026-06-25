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
package_name="nmr5-pyqt"

trap cleanup_failed_build EXIT
prepare_stage

run_pyinstaller "nmr5_pyqt" "$binary_dist_dir"
cp -R "$binary_dist_dir/nmr5_pyqt" "$stage_dist_dir/nmr5_pyqt_runtime"
cat >"$stage_dist_dir/nmr5_pyqt" <<'SH'
#!/usr/bin/env bash
set -euo pipefail

app_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$app_dir/nmr5_pyqt_runtime/nmr5_pyqt" "$@"
SH
chmod +x "$stage_dist_dir/nmr5_pyqt"

mkdir -p "$package_root/DEBIAN" "$package_root/usr/local/bin" "$package_root/opt"
cp "$stage_dist_dir/nmr5_pyqt" "$package_root/usr/local/bin/nmr5_pyqt"
cp -R "$stage_dist_dir/nmr5_pyqt_runtime" "$package_root/opt/nmr5_pyqt"
sed -i 's#nmr5_pyqt_runtime/nmr5_pyqt#/opt/nmr5_pyqt/nmr5_pyqt#' "$package_root/usr/local/bin/nmr5_pyqt"
cat >"$package_root/DEBIAN/control" <<CONTROL
Package: $package_name
Version: $version
Section: utils
Priority: optional
Architecture: $arch
Maintainer: Menon
Description: NMR5 PyQt6 SCADA conversion utility
CONTROL

cmake -E tar cf "$stage_dist_dir/nmr5-pyqt-$version-debian-$arch.zip" --format=zip -- "$package_root"
dpkg-deb --build "$package_root" "$stage_dist_dir/nmr5-pyqt-$version-debian-$arch.deb"

publish_dist
rm -rf "$build_dir" "$stage_build_dir"
trap - EXIT

echo "Python Debian build finished. Products in: $dist_dir"
