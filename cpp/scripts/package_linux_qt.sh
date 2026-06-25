#!/usr/bin/env bash
set -Eeuo pipefail

exe_path="${1:?missing executable path}"
out_dir="${2:?missing output directory}"
version="${3:?missing version}"

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

appdir="$out_dir/NMR5QtQML.AppDir"
appimage_output="$out_dir/nmr5-qml-$version-linux-with-qt.AppImage"
qml_dir="$script_dir/../qml"
stage_parent="$out_dir/.stage"
stage_dir="$stage_parent/package-$$"
stage_appdir="$stage_dir/NMR5QtQML.AppDir"
stage_appimage_output="$stage_dir/$(basename "$appimage_output")"

cleanup_stage() {
    rm -rf "$stage_dir"
    rmdir "$stage_parent" 2>/dev/null || true
}

publish_outputs() {
    mkdir -p "$out_dir"
    rm -rf "$appdir" "$appimage_output"
    mv "$stage_appdir" "$appdir"
    mv "$stage_appimage_output" "$appimage_output"
}

if [[ ! -x "$exe_path" ]]; then
    echo "Executable not found or not executable: $exe_path" >&2
    exit 2
fi

linuxdeployqt_path="${LINUXDEPLOYQT:-}"
if [[ -z "$linuxdeployqt_path" ]]; then
    linuxdeployqt_path="$(command -v linuxdeployqt || true)"
fi
if [[ -z "$linuxdeployqt_path" || ! -x "$linuxdeployqt_path" ]]; then
    echo "linuxdeployqt not found. Install linuxdeployqt or set LINUXDEPLOYQT." >&2
    exit 2
fi

trap cleanup_stage EXIT
rm -rf "$stage_dir"
mkdir -p "$stage_appdir/usr/bin" "$stage_appdir/usr/share/applications"
cp "$exe_path" "$stage_appdir/usr/bin/nmr5_qml"
chmod +x "$stage_appdir/usr/bin/nmr5_qml"

cat >"$stage_appdir/usr/share/applications/nmr5-qml.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=NMR5 Qt/QML
Exec=nmr5_qml
Categories=Utility;
DESKTOP

(
    cd "$stage_dir"
    "$linuxdeployqt_path" "NMR5QtQML.AppDir/usr/share/applications/nmr5-qml.desktop" \
        -qmldir="$qml_dir" \
        -appimage
)

appimage_file="$(find "$stage_dir" -maxdepth 1 -type f -name "*.AppImage" -print | tail -n 1 || true)"
if [[ -n "$appimage_file" ]]; then
    mv "$appimage_file" "$stage_appimage_output"
fi

if [[ ! -f "$stage_appimage_output" ]]; then
    echo "linuxdeployqt did not create a .AppImage file. Check logs." >&2
    exit 1
fi

publish_outputs
echo "Created Linux package in $out_dir for version $version"
echo "Created AppImage $appimage_output"
