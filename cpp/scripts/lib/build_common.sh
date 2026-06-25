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
    local version_file="$root_dir/scripts/VERSION"
    tr -d '[:space:]' <"$version_file"
}

select_cmake() {
    local mode="${1:-default}"
    if [[ -n "${CPP_CMAKE_CMD:-}" ]]; then
        printf '%s\n' "$CPP_CMAKE_CMD"
    elif [[ "$mode" == "prefer-qt" ]] && command -v qt-cmake >/dev/null 2>&1; then
        printf '%s\n' "qt-cmake"
    else
        printf '%s\n' "cmake"
    fi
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

configure_build_and_test() {
    local cmake_cmd="$1"
    "$cmake_cmd" -S "$root_dir" -B "$stage_build_dir" -G "${NMR5_CMAKE_GENERATOR:-Ninja}"
    "$cmake_cmd" --build "$stage_build_dir"
    ctest --test-dir "$stage_build_dir" --output-on-failure
}
