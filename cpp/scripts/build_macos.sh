#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
version="0.1.0"
build_dir="$root_dir/build"
stage_build_dir="$root_dir/build.stage.$$"
arch="$(uname -m)"
case "$arch" in
    arm64|aarch64) arch="arm64" ;;
    x86_64|amd64) arch="amd64" ;;
esac
dist_dir="$root_dir/dist/macos/$arch"
stage_dist_parent="$root_dir/dist/.stage"
stage_dist_dir="$stage_dist_parent/macos-$arch-$$"
old_dist_dir="$dist_dir.previous.$$"

cleanup_failed_build() {
    rm -rf "$stage_build_dir" "$stage_dist_dir"
    rmdir "$stage_dist_parent" 2>/dev/null || true
}

publish_dist() {
    rm -rf "$old_dist_dir"
    if [[ -e "$dist_dir" ]]; then
        mv "$dist_dir" "$old_dist_dir"
    fi
    mkdir -p "$(dirname "$dist_dir")"
    mv "$stage_dist_dir" "$dist_dir"
    rm -rf "$old_dist_dir"
    rmdir "$stage_dist_parent" 2>/dev/null || true
}

trap cleanup_failed_build EXIT
rm -rf "$stage_build_dir" "$stage_dist_dir"
mkdir -p "$stage_build_dir" "$stage_dist_dir"

if [[ -n "${CPP_CMAKE_CMD:-}" ]]; then
    cmake_cmd="$CPP_CMAKE_CMD"
elif command -v qt-cmake >/dev/null 2>&1; then
    cmake_cmd="qt-cmake"
else
    cmake_cmd="cmake"
fi

"$cmake_cmd" -S "$root_dir" -B "$stage_build_dir" -G "${NMR5_CMAKE_GENERATOR:-Ninja}"
"$cmake_cmd" --build "$stage_build_dir"
ctest --test-dir "$stage_build_dir" --output-on-failure

cp "$stage_build_dir/nmr5_qml" "$stage_dist_dir/nmr5_qml"
chmod +x "$stage_dist_dir/nmr5_qml"
"$root_dir/scripts/package_macos.sh" "$stage_build_dir/nmr5_qml" "$stage_dist_dir" "$version"

publish_dist
rm -rf "$build_dir" "$stage_build_dir"
trap - EXIT

echo "Build finished. Products in: $dist_dir"
