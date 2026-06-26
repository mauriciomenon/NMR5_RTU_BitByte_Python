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

run_pyinstaller "nmr5_rtu" "$binary_dist_dir"
cp -R "$binary_dist_dir/nmr5_rtu" "$stage_dist_dir/nmr5_rtu_runtime"
cat >"$stage_dist_dir/nmr5_rtu" <<'SH'
#!/usr/bin/env bash
set -euo pipefail

app_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$app_dir/nmr5_rtu_runtime/nmr5_rtu" "$@"
SH
chmod +x "$stage_dist_dir/nmr5_rtu"

mkdir -p "$package_root/usr/local/bin" "$package_root/opt"
cp "$stage_dist_dir/nmr5_rtu" "$package_root/usr/local/bin/nmr5_rtu"
cp -R "$stage_dist_dir/nmr5_rtu_runtime" "$package_root/opt/nmr5_rtu"
sed -i 's#nmr5_rtu_runtime/nmr5_rtu#/opt/nmr5_rtu/nmr5_rtu#' "$package_root/usr/local/bin/nmr5_rtu"
cmake -E tar cf "$stage_dist_dir/nmr5-rtu-pyqt-$version-arch-$arch.zip" --format=zip -- "$package_root"
tar --zstd -cf "$stage_dist_dir/nmr5-rtu-pyqt-$version-arch-$arch.pkg.tar.zst" -C "$package_root" .

publish_dist
rm -rf "$build_dir" "$stage_build_dir"
trap - EXIT

echo "Python Arch build finished. Products in: $dist_dir"
