#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
"$root_dir/scripts/build_macos.sh"

arch="$(uname -m)"
case "$arch" in
    arm64|aarch64) arch="arm64" ;;
    x86_64|amd64) arch="amd64" ;;
esac

app_path="$root_dir/dist/macos/$arch/NMR5.app"
if [[ -d "$app_path" ]]; then
    open "$app_path"
else
    "$root_dir/dist/macos/$arch/nmr5_qml"
fi
