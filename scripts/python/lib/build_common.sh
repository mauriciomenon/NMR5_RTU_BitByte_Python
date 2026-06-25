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

remove_macos_metadata() {
    local target_path="$1"

    [[ -e "$target_path" ]] || return 0
    if [[ -d "$target_path" ]]; then
        find "$target_path" -name .DS_Store -type f -delete
    fi
    if command -v xattr >/dev/null 2>&1; then
        xattr -cr "$target_path" 2>/dev/null || true
    fi
}

plist_set_or_add() {
    local plist_path="$1"
    local key="$2"
    local type="$3"
    local value="$4"

    if ! /usr/libexec/PlistBuddy -c "Set :$key $value" "$plist_path" >/dev/null 2>&1; then
        /usr/libexec/PlistBuddy -c "Add :$key $type $value" "$plist_path"
    fi
}

finalize_macos_app() {
    local app_path="$1"
    local display_name="$2"
    local bundle_identifier="$3"
    local version="$4"
    local plist_path="$app_path/Contents/Info.plist"

    [[ -f "$plist_path" ]] || {
        echo "Info.plist not found in app bundle: $app_path" >&2
        exit 1
    }
    if command -v /usr/libexec/PlistBuddy >/dev/null 2>&1; then
        plist_set_or_add "$plist_path" "CFBundleIdentifier" "string" "$bundle_identifier"
        plist_set_or_add "$plist_path" "CFBundleName" "string" "$display_name"
        plist_set_or_add "$plist_path" "CFBundleDisplayName" "string" "$display_name"
        plist_set_or_add "$plist_path" "CFBundleShortVersionString" "string" "$version"
        plist_set_or_add "$plist_path" "CFBundleVersion" "string" "$version"
    fi
    remove_macos_metadata "$app_path"
    if command -v codesign >/dev/null 2>&1; then
        codesign --force --deep --sign - "$app_path"
    fi
}

publish_dist() {
    rm -rf "$old_dist_dir"
    if [[ -e "$dist_dir" ]]; then
        mv "$dist_dir" "$old_dist_dir"
    fi
    mkdir -p "$(dirname "$dist_dir")"
    mv "$stage_dist_dir" "$dist_dir"
    remove_macos_metadata "$(dirname "$dist_dir")"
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
