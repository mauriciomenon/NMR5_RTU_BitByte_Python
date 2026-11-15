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

run_pyinstaller "$app_slug" "$binary_dist_dir"
cp -R "$binary_dist_dir/$app_slug" "$stage_dist_dir/${app_slug}_runtime"
write_launcher "$stage_dist_dir/$app_slug" "\$app_dir/${app_slug}_runtime/$app_slug"

# Single file for "copy and run" use: self-extracting .run of the same app folder (tools/sfx).
"$root_dir/tools/sfx/make_run.sh" "$app_slug-$version" "$app_slug/$app_slug" "$binary_dist_dir" "$app_slug" \
    "$stage_dist_dir/$app_slug-$version-arch-$arch.run"

stage_linux_root "$package_root" "$binary_dist_dir/$app_slug"
zip_from_dir "$stage_dist_dir/$app_slug-$version-arch-$arch.zip" "$stage_dist_dir" "$app_slug" "${app_slug}_runtime"
tar --owner=0 --group=0 --numeric-owner --zstd -cf "$stage_dist_dir/$app_slug-$version-arch-$arch.tar.zst" -C "$package_root" .

publish_dist
rm -rf "$build_dir" "$stage_build_dir"
trap - EXIT

echo "Python Arch build finished. Products in: $dist_dir"
