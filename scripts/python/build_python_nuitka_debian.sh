#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/python/lib/build_common.sh
source "$root_dir/scripts/python/lib/build_common.sh"

version="$(project_version)"
build_dir="$root_dir/build"
stage_build_dir="$root_dir/build.stage.$$"
arch="$(normalize_arch)"
dist_dir="$root_dir/dist/debian/$arch/nuitka"
stage_dist_parent="$root_dir/dist/.stage"
stage_dist_dir="$stage_dist_parent/python-nuitka-debian-$arch-$$"
# shellcheck disable=SC2034
old_dist_dir="$dist_dir.previous.$$"
nuitka_output_dir="$stage_build_dir/nuitka-output"
package_root="$stage_build_dir/debroot"
product_name="nmr5_rtu_nuitka"
package_name="nmr5-rtu-nuitka"

trap cleanup_failed_build EXIT
prepare_stage

run_nuitka "$nuitka_output_dir" "$product_name"
runtime_dir="$nuitka_output_dir/SCADA_NMR5_tool.dist"
if [[ ! -x "$runtime_dir/$product_name" ]]; then
    echo "Nuitka executable not found: $runtime_dir/$product_name" >&2
    exit 2
fi

cp -R "$runtime_dir" "$stage_dist_dir/${product_name}_runtime"
cat >"$stage_dist_dir/$product_name" <<SH
#!/usr/bin/env bash
set -euo pipefail

app_dir="\$(cd "\$(dirname "\${BASH_SOURCE[0]}")" && pwd)"
exec "\$app_dir/${product_name}_runtime/$product_name" "\$@"
SH
chmod +x "$stage_dist_dir/$product_name"

mkdir -p "$package_root/DEBIAN" "$package_root/usr/local/bin" "$package_root/opt"
cp "$stage_dist_dir/$product_name" "$package_root/usr/local/bin/$product_name"
cp -R "$stage_dist_dir/${product_name}_runtime" "$package_root/opt/$product_name"
sed -i "s#${product_name}_runtime/$product_name#/opt/$product_name/$product_name#" "$package_root/usr/local/bin/$product_name"
cat >"$package_root/DEBIAN/control" <<CONTROL
Package: $package_name
Version: $version
Section: utils
Priority: optional
Architecture: $arch
Maintainer: Mauricio Menon
Description: NMR5 RTU SCADA conversion utility built with Nuitka
CONTROL

cmake -E tar cf "$stage_dist_dir/nmr5-rtu-nuitka-$version-debian-$arch.zip" --format=zip -- "$package_root"
dpkg-deb --build "$package_root" "$stage_dist_dir/nmr5-rtu-nuitka-$version-debian-$arch.deb"

publish_dist
rm -rf "$build_dir" "$stage_build_dir"
trap - EXIT

echo "Python Nuitka Debian build finished. Products in: $dist_dir"
