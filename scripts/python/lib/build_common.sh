#!/usr/bin/env bash
# shellcheck disable=SC2154

: "${root_dir:?root_dir must be set before sourcing build_common.sh}"

normalize_arch() {
    local raw_arch="${1:-$(uname -m)}"
    case "$raw_arch" in
        arm64|aarch64) printf '%s\n' "arm64" ;;
        x86_64|amd64) printf '%s\n' "amd64" ;;
        *) printf '%s\n' "$raw_arch" ;;
    esac
}

project_version() {
    UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/hitachi-nmr5-uv-cache}" \
        uv run python - <<'PY'
from pathlib import Path
import tomllib

data = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
print(data["project"]["version"])
PY
}

cleanup_failed_build() {
    rm -rf "$stage_build_dir" "$stage_dist_dir"
    rmdir "$stage_dist_parent" 2>/dev/null || true
}

prepare_stage() {
    rm -rf "$stage_build_dir" "$stage_dist_dir"
    mkdir -p "$stage_build_dir" "$stage_dist_dir"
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

run_pyinstaller() {
    local product_name="$1"
    local dist_path="$2"
    shift 2

    UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/hitachi-nmr5-uv-cache}" \
        PYINSTALLER_CONFIG_DIR="$stage_build_dir/pyinstaller-config" \
        uv run pyinstaller \
            --noconfirm \
            --clean \
            --name "$product_name" \
            --distpath "$dist_path" \
            --workpath "$stage_build_dir/work-$product_name" \
            --specpath "$stage_build_dir/spec-$product_name" \
            --add-data "$root_dir/style.qss:." \
            "$@" \
            "$root_dir/SCADA_NMR5_tool.py"
}

run_nuitka() {
    local output_dir="$1"
    local output_filename="$2"
    shift 2

    UV_CACHE_DIR="${UV_CACHE_DIR:-/tmp/hitachi-nmr5-uv-cache}" \
        PYTHONPYCACHEPREFIX="$stage_build_dir/pycache" \
        uv run python -m nuitka \
            --assume-yes-for-downloads \
            --standalone \
            --disable-cache=all \
            --enable-plugin=pyqt6 \
            --output-dir="$output_dir" \
            --output-filename="$output_filename" \
            --include-data-files="$root_dir/style.qss=style.qss" \
            "$@" \
            "$root_dir/SCADA_NMR5_tool.py"
}
