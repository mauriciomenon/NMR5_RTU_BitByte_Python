#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=cpp/scripts/lib/build_common.sh
source "$root_dir/scripts/lib/build_common.sh"

version="$(project_version)"
build_dir="$root_dir/build"
stage_build_dir="$root_dir/build.stage.$$"
arch="$(normalize_arch)"
dist_dir="$root_dir/dist/arch/$arch"
stage_dist_parent="$root_dir/dist/.stage"
stage_dist_dir="$stage_dist_parent/arch-$arch-$$"
# shellcheck disable=SC2034
old_dist_dir="$dist_dir.previous.$$"
install_dir="$stage_dist_dir/install"

trap cleanup_failed_build EXIT
prepare_stage
cmake_cmd="$(select_cmake)"
configure_build_and_test "$cmake_cmd"
"$cmake_cmd" --install "$stage_build_dir" --prefix "$install_dir"

cp "$stage_build_dir/nmr5_qml" "$stage_dist_dir/nmr5_qml"
chmod +x "$stage_dist_dir/nmr5_qml"
"$cmake_cmd" -E tar cf "$stage_dist_dir/nmr5-qml-$version-arch-$arch.zip" --format=zip -- "$install_dir"
tar --zstd -cf "$stage_dist_dir/nmr5-qml-$version-arch-$arch.pkg.tar.zst" -C "$install_dir" .

publish_dist
rm -rf "$build_dir" "$stage_build_dir"
trap - EXIT

echo "Build finished. Products in: $dist_dir"
