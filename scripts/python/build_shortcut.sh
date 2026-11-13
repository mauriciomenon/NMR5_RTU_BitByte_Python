#!/usr/bin/env bash
# Backend of the root shortcuts build_<os>_<arch>.sh:
# host check, clean, tests, PyInstaller build, product list.
set -Eeuo pipefail

target_os="${1:?usage: build_shortcut.sh <debian|arch|macos> <amd64|arm64>}"
target_arch="${2:?usage: build_shortcut.sh <debian|arch|macos> <amd64|arm64>}"

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/python/lib/build_common.sh
source "$root_dir/scripts/python/lib/build_common.sh"

host_os="unknown"
case "$(uname -s)" in
    Darwin) host_os="macos" ;;
    Linux)
        if [[ -r /etc/os-release ]]; then
            # shellcheck disable=SC1091
            os_ids=" $(. /etc/os-release && printf '%s %s' "${ID:-}" "${ID_LIKE:-}") "
            case "$os_ids" in
                *" debian "*|*" ubuntu "*) host_os="debian" ;;
                *" arch "*|*" artix "*) host_os="arch" ;;
            esac
        fi
        ;;
esac
host_arch="$(normalize_arch)"
if [[ "$host_os" != "$target_os" || "$host_arch" != "$target_arch" ]]; then
    echo "This shortcut builds $target_os/$target_arch only; this host is $host_os/$host_arch. Cross builds are not supported." >&2
    exit 2
fi

build_script="$root_dir/scripts/python/build_python_$target_os.sh"
dist_dir="$root_dir/dist/$target_os/$target_arch"

# Clean intermediates and old products. dist/<os>/<arch>/nuitka is kept:
# this shortcut does not rebuild the optional Nuitka products.
rm -rf "$root_dir/build" "$root_dir"/build.stage.* "$root_dir/dist/.stage" \
    "$root_dir/.pytest_cache" "$root_dir/.ruff_cache"
if [[ -d "$dist_dir" ]]; then
    find "$dist_dir" -mindepth 1 -maxdepth 1 ! -name nuitka -exec rm -rf {} +
fi

export UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/hitachi-nmr5-uv-cache}"
uv sync --frozen --dev
QT_QPA_PLATFORM=offscreen uv run pytest tests -q

"$build_script"

echo "Products in $dist_dir:"
(cd "$dist_dir" && du -sh -- *)
