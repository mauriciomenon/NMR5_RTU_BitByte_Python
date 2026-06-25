#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/python/lib/build_common.sh
source "$root_dir/scripts/python/lib/build_common.sh"

version="$(project_version)"
build_dir="$root_dir/build"
stage_build_dir="$root_dir/build.stage.$$"
arch="$(normalize_arch)"
dist_dir="$root_dir/dist/arch/$arch"
stage_dist_parent="$root_dir/dist/.stage"
stage_dist_dir="$stage_dist_parent/python-arch-$arch-$$"
# shellcheck disable=SC2034
old_dist_dir="$dist_dir.previous.$$"
binary_dist_dir="$stage_build_dir/binary-dist"
package_root="$stage_build_dir/pkgroot"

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

mkdir -p "$package_root/usr/local/bin" "$package_root/opt"
cp "$stage_dist_dir/nmr5_pyqt" "$package_root/usr/local/bin/nmr5_pyqt"
cp -R "$stage_dist_dir/nmr5_pyqt_runtime" "$package_root/opt/nmr5_pyqt"
sed -i 's#nmr5_pyqt_runtime/nmr5_pyqt#/opt/nmr5_pyqt/nmr5_pyqt#' "$package_root/usr/local/bin/nmr5_pyqt"
cmake -E tar cf "$stage_dist_dir/nmr5-pyqt-$version-arch-$arch.zip" --format=zip -- "$package_root"
tar --zstd -cf "$stage_dist_dir/nmr5-pyqt-$version-arch-$arch.pkg.tar.zst" -C "$package_root" .

publish_dist
rm -rf "$build_dir" "$stage_build_dir"
trap - EXIT

echo "Python Arch build finished. Products in: $dist_dir"
