#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=cpp/scripts/lib/build_common.sh
source "$root_dir/scripts/lib/build_common.sh"

version="$(project_version)"
build_dir="$root_dir/build"
stage_build_dir="$root_dir/build.stage.$$"
arch="$(normalize_arch)"
dist_dir="$root_dir/dist/macos/$arch"
stage_dist_parent="$root_dir/dist/.stage"
stage_dist_dir="$stage_dist_parent/macos-$arch-$$"
# shellcheck disable=SC2034
old_dist_dir="$dist_dir.previous.$$"

trap cleanup_failed_build EXIT
prepare_stage
cmake_cmd="$(select_cmake prefer-qt)"
configure_build_and_test "$cmake_cmd"

cp "$stage_build_dir/nmr5_rtu" "$stage_dist_dir/nmr5_rtu"
chmod +x "$stage_dist_dir/nmr5_rtu"
"$root_dir/scripts/package_macos.sh" "$stage_build_dir/nmr5_rtu" "$stage_dist_dir" "$version"

publish_dist
remove_macos_metadata "$root_dir/dist"
rm -rf "$build_dir" "$stage_build_dir"
remove_macos_metadata "$root_dir/dist"
trap - EXIT

echo "Build finished. Products in: $dist_dir"
