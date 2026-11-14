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
# WSL on the Windows checkout (/mnt/c, also through a symlink) would mix .venv/.tools/dist with the Windows
# build, and DrvFs shows every file as 777, which dpkg-deb rejects. Linux builds need a Linux-disk clone.
if [[ "$(uname -s)" == "Linux" ]]; then
    case "$(stat -f -c %T "$root_dir")" in
        v9fs | 9p | drvfs)
            echo "$(cd "$root_dir" && pwd -P) is on a Windows drive. Build from a clone on the Linux disk:" >&2
            echo "  git clone <repo-url> ~/<dir> && cd ~/<dir> && ./build_${target_os}_${target_arch}.sh" >&2
            exit 2
            ;;
    esac
fi

build_script="$root_dir/scripts/python/build_python_$target_os.sh"
dist_dir="$root_dir/dist/$target_os/$target_arch"

# Bootstrap: pinned tools from tools/versions.env. Only this process is changed
# (PATH and UV_* below); nothing is installed globally. Exit 3 = tool missing.
# shellcheck source=tools/versions.env
source "$root_dir/tools/versions.env"
uv_dir="$root_dir/.tools/uv-$UV_VERSION"
uv_bin="$uv_dir/uv"
if [[ ! -x "$uv_bin" ]]; then
    # Repo-local uv: official release asset for this host, checked against the manifest SHA-256.
    case "$target_os" in macos) uv_key="MACOS" ;; *) uv_key="LINUX" ;; esac
    uv_key="${uv_key}_$(printf '%s' "$target_arch" | tr '[:lower:]' '[:upper:]')"
    uv_url_var="UV_URL_$uv_key"
    uv_sha_var="UV_SHA256_$uv_key"
    uv_url="${!uv_url_var}"
    uv_archive="$uv_dir.download"
    mkdir -p "$root_dir/.tools"
    if curl -fsSL --retry 2 -o "$uv_archive" "$uv_url"; then
        uv_sha="$( (sha256sum "$uv_archive" 2>/dev/null || shasum -a 256 "$uv_archive") | awk '{print $1}')"
        if [[ "$uv_sha" != "${!uv_sha_var}" ]]; then
            rm -f "$uv_archive"
            echo "SHA-256 mismatch for $uv_url: got ${uv_sha:-none}, expected ${!uv_sha_var}. Download deleted." >&2
            exit 3
        fi
        rm -rf "$uv_dir.partial"
        mkdir -p "$uv_dir.partial"
        tar -xzf "$uv_archive" -C "$uv_dir.partial" --strip-components=1
        rm -f "$uv_archive"
        mv "$uv_dir.partial" "$uv_dir"
        echo "Tool: uv downloaded from $uv_url (sha256 $uv_sha verified)"
    else
        rm -f "$uv_archive"
        # No download (offline or no curl): a system uv is accepted only at the exact pinned version.
        uv_bin="$(command -v uv || true)"
        if [[ -z "$uv_bin" || "$("$uv_bin" --version | awk '{print $2}')" != "$UV_VERSION" ]]; then
            echo "Could not download $uv_url (curl and network access are needed) and no uv $UV_VERSION on PATH. Run:" >&2
            echo "  curl -LsSf https://astral.sh/uv/$UV_VERSION/install.sh | sh" >&2
            exit 3
        fi
    fi
fi
uv_found="$("$uv_bin" --version | awk '{print $2}')"
if [[ "$uv_found" != "$UV_VERSION" ]]; then
    echo "$uv_bin reports uv $uv_found, expected $UV_VERSION. Delete $uv_dir and run again." >&2
    exit 3
fi
case "$target_os" in
    debian) system_tools="cmake dpkg-deb dpkg-query"; install_hint="sudo apt install cmake dpkg" ;;
    arch) system_tools="cmake tar zstd"; install_hint="sudo pacman -S --needed cmake tar zstd" ;;
    *) system_tools=""; install_hint="" ;; # macOS packs with ditto/hdiutil/codesign from the OS
esac
# System packaging tools come from the distro: presence is required, the version is logged.
for tool in $system_tools; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        echo "$tool not found. Run:" >&2
        echo "  $install_hint" >&2
        exit 3
    fi
    echo "Tool: $tool at $(command -v "$tool"): $("$tool" --version | sed -n 1p)"
done
PATH="$(dirname "$uv_bin"):$PATH"
# uv downloads this exact CPython into .tools/ so every OS builds with the same interpreter.
export UV_PYTHON="$PYTHON_BUILD_VERSION" UV_PYTHON_PREFERENCE=only-managed \
    UV_PYTHON_INSTALL_DIR="$root_dir/.tools/python" UV_PYTHON_INSTALL_BIN=0
echo "Tool: uv $uv_found at $uv_bin"

# Clean intermediates and old products. dist/<os>/<arch>/nuitka is kept:
# this shortcut does not rebuild the optional Nuitka products.
rm -rf "$root_dir/build" "$root_dir"/build.stage.* "$root_dir/dist/.stage" \
    "$root_dir/.pytest_cache" "$root_dir/.ruff_cache"
if [[ -d "$dist_dir" ]]; then
    find "$dist_dir" -mindepth 1 -maxdepth 1 ! -name nuitka -exec rm -rf {} +
fi

export UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/hitachi-nmr5-uv-cache}"
uv sync --frozen --dev
uv run --frozen python -c "import sys; from importlib.metadata import version as v; print('Tool: python', sys.version.split()[0], 'at', sys.base_prefix); print('Tool: PyQt6', v('PyQt6'), '+ PyInstaller', v('pyinstaller'), '(uv.lock)')"
QT_QPA_PLATFORM=offscreen uv run pytest tests -q

"$build_script"

echo "Products in $dist_dir:"
(cd "$dist_dir" && du -sh -- *)
