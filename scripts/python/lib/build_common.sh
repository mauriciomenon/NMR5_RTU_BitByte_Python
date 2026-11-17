#!/usr/bin/env bash
# shellcheck disable=SC2154

: "${root_dir:?root_dir must be set before sourcing build_common.sh}"

# Every Linux build script sources this file. WSL on the Windows checkout (/mnt/c, also through a symlink)
# would mix .venv/.tools/dist with the Windows build, and DrvFs shows every file as 777, which dpkg-deb
# rejects. Linux builds need a clone on the Linux disk.
if [[ "$(uname -s)" == "Linux" ]]; then
    case "$(stat -f -c %T "$root_dir")" in
        v9fs | 9p | drvfs)
            echo "$(cd "$root_dir" && pwd -P) is on a Windows drive. Build from a clone on the Linux disk:" >&2
            echo "  git clone <repo-url> ~/<dir> && cd ~/<dir> && ./build_debian_amd64.sh" >&2
            exit 2
            ;;
    esac
fi

# Release shortcuts build only committed sources, so the printed commit names exactly what was packaged.
require_clean_tree() {
    git -C "$root_dir" rev-parse --git-dir >/dev/null 2>&1 || return 0
    if [[ -n "$(git -C "$root_dir" status --porcelain --untracked-files=no)" ]]; then
        echo "Uncommitted changes; commit or stash them before building release products:" >&2
        git -C "$root_dir" status --short --untracked-files=no >&2
        exit 2
    fi
    echo "Source: $(git -C "$root_dir" describe --tags --always) ($(git -C "$root_dir" rev-parse HEAD))"
}

# uv and the version lookup resolve the project from the cwd.
cd "$root_dir" || exit 1
# No __pycache__ in the source tree.
export PYTHONDONTWRITEBYTECODE=1

# Names pinned by tests/test_version.py (same slug as pyproject.toml, same display name as the app).
# shellcheck disable=SC2034
app_slug="nmr5-rtu-bitbyte-python"
# shellcheck disable=SC2034
app_display_name="NMR5 RTU BitByte (Python)"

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
        uv run python -c "import pathlib, tomllib; print(tomllib.loads(pathlib.Path('pyproject.toml').read_text(encoding='utf-8'))['project']['version'])"
}

# Writes a bash launcher that execs exec_target. Inside exec_target the literal
# text $app_dir expands at run time to the directory that holds the launcher.
write_launcher() {
    local launcher_path="$1"
    local exec_target="$2"

    # shellcheck disable=SC2016
    printf '%s\n' \
        '#!/usr/bin/env bash' \
        'set -euo pipefail' \
        '' \
        'app_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"' \
        "exec \"$exec_target\" \"\$@\"" \
        >"$launcher_path"
    chmod +x "$launcher_path"
}

# Debian packages for the system libraries the bundled Qt (PyQt6 wheel) loads.
# Measured on Debian 13: DT_NEEDED of the shipped Qt libs and the xcb/wayland
# platform plugins (objdump -p), plus ldd over the PyInstaller dist, mapped
# with dpkg -S. libEGL/libGL/libwayland/libxcb are never bundled; the rest is
# bundled only when the build host has it, so it is listed too.
# The bundle is linked against the build host glibc, hence the libc6 floor.
deb_qt_depends() {
    local glibc_version
    glibc_version="$(dpkg-query -W -f='${source:Upstream-Version}' libc6)"
    printf '%s' "libc6 (>= $glibc_version), libdbus-1-3, libegl1, libfontconfig1," \
        " libfreetype6, libgl1, libglib2.0-0t64 | libglib2.0-0, libwayland-client0," \
        " libwayland-cursor0, libwayland-egl1, libx11-6, libx11-xcb1, libxcb1," \
        " libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0," \
        " libxcb-render0, libxcb-render-util0, libxcb-shape0, libxcb-shm0, libxcb-sync1," \
        " libxcb-util1, libxcb-xfixes0, libxcb-xkb1, libxkbcommon0, libxkbcommon-x11-0"
}

write_deb_control() {
    local control_path="$1"
    local package="$2"
    local version="$3"
    local arch="$4"
    local description="$5"
    # Package name before the rename: apt removes it when this one is installed.
    local old_package="$6"
    local depends
    depends="$(deb_qt_depends)"

    printf '%s\n' \
        "Package: $package" \
        "Version: $version" \
        "Section: utils" \
        "Priority: optional" \
        "Architecture: $arch" \
        "Depends: $depends" \
        "Conflicts: $old_package" \
        "Replaces: $old_package" \
        "Provides: $old_package" \
        "Maintainer: Mauricio Menon <54405514+mauriciomenon@users.noreply.github.com>" \
        "Description: $description" \
        >"$control_path"
}

# Root tree of the .deb and of the Arch tarball: /opt/<slug>/ (the app folder), the /usr/bin/<slug> command,
# the menu entry and its icon.
stage_linux_root() {
    local package_root="$1"
    local app_dir="$2"
    local icon_dir="$package_root/usr/share/icons/hicolor/256x256/apps"

    mkdir -p "$package_root/opt" "$package_root/usr/bin" "$package_root/usr/share/applications" "$icon_dir"
    cp -R "$app_dir" "$package_root/opt/$app_slug"
    write_launcher "$package_root/usr/bin/$app_slug" "/opt/$app_slug/$app_slug"
    install -m 644 "$root_dir/assets/process-icon1.png" "$icon_dir/$app_slug.png"
    printf '%s\n' \
        "[Desktop Entry]" \
        "Type=Application" \
        "Name=$app_display_name" \
        "Comment=Conversao BITBYT/PNTNO, calculo analogico e tabelas de UTRs e cabos (SCADA NMR5)" \
        "Exec=$app_slug" \
        "Icon=$app_slug" \
        "Terminal=false" \
        "Categories=Utility;" \
        >"$package_root/usr/share/applications/$app_slug.desktop"
}

# Zip entries relative to src_dir so the archive holds no build/stage path prefix.
zip_from_dir() {
    local zip_path="$1"
    local src_dir="$2"
    shift 2
    (cd "$src_dir" && cmake -E tar cf "$zip_path" --format=zip -- "$@")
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
    # Nuitka products live in dist/<os>/<arch>/nuitka; a PyInstaller publish must not drop them.
    if [[ -d "$old_dist_dir/nuitka" && ! -e "$dist_dir/nuitka" ]]; then
        mv "$old_dist_dir/nuitka" "$dist_dir/nuitka"
    fi
    remove_macos_metadata "$(dirname "$dist_dir")"
    rm -rf "$old_dist_dir"
    rmdir "$stage_dist_parent" 2>/dev/null || true
}

# Build number (commit count) and UTC date shown in Ajuda > Sobre; the app reads build_info.json beside it.
write_build_info() {
    local count
    count="$(git -C "$root_dir" rev-list --count HEAD)"
    printf '{"build": %s, "date": "%s"}\n' "$count" "$(date -u +%F)" > "$stage_build_dir/build_info.json"
}

run_pyinstaller() {
    local product_name="$1"
    local dist_path="$2"
    shift 2

    write_build_info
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
            --add-data "$stage_build_dir/build_info.json:." \
            "$@" \
            "$root_dir/SCADA_NMR5_tool.py"
    # GPL text inside the app folder: it goes into the zip, the .run, the .deb and the Arch package.
    install -m 644 "$root_dir/LICENSE" "$dist_path/$product_name/LICENSE"
}

# Debian copyright file of the package (the full GPL text is also in /opt/<slug>/LICENSE).
write_deb_copyright() {
    local package_root="$1"
    local doc_dir="$package_root/usr/share/doc/$app_slug"

    mkdir -p "$doc_dir"
    printf '%s\n' \
        "Format: https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/" \
        "Upstream-Name: $app_slug" \
        "Source: https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python" \
        "" \
        "Files: *" \
        "Copyright: 2026 Mauricio Menon" \
        "License: GPL-2.0-or-later" \
        " On Debian systems, the full text of the GNU General Public License version 2 is in" \
        " /usr/share/common-licenses/GPL-2 and in /opt/$app_slug/LICENSE." \
        >"$doc_dir/copyright"
    chmod 644 "$doc_dir/copyright"
}

run_nuitka() {
    local output_dir="$1"
    local output_filename="$2"
    shift 2

    write_build_info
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
            --include-data-files="$stage_build_dir/build_info.json=build_info.json" \
            "$@" \
            "$root_dir/SCADA_NMR5_tool.py"
}
