#!/usr/bin/env bash
set -Eeuo pipefail

exe_path="${1:?missing executable path}"
out_dir="${2:?missing output directory}"
version="${3:?missing version}"

build_dir="$(cd "$(dirname "$exe_path")" && pwd)"
out_parent="$(dirname "$out_dir")"
stage_parent="$out_parent/.stage"
stage_dir="$stage_parent/package-$$"
install_dir="$stage_dir/install"
old_out_dir="$out_dir.previous.$$"

cleanup_stage() {
    rm -rf "$stage_dir"
    rmdir "$stage_parent" 2>/dev/null || true
}

if [[ ! -x "$exe_path" ]]; then
    echo "Executable not found or not executable: $exe_path" >&2
    exit 2
fi

trap cleanup_stage EXIT
rm -rf "$stage_dir"
mkdir -p "$stage_dir"

cmake --install "$build_dir" --prefix "$install_dir"
cp "$exe_path" "$stage_dir/nmr5_qml"
chmod +x "$stage_dir/nmr5_qml"
cmake -E tar cf "$stage_dir/nmr5-qml-$version-debian.zip" --format=zip -- "$install_dir"
cpack --config "$build_dir/CPackConfig.cmake" -G DEB -B "$stage_dir"

rm -rf "$old_out_dir"
if [[ -e "$out_dir" ]]; then
    mv "$out_dir" "$old_out_dir"
fi
mkdir -p "$(dirname "$out_dir")"
mv "$stage_dir" "$out_dir"
rm -rf "$old_out_dir"
cleanup_stage
trap - EXIT

echo "Created Debian package in $out_dir"
