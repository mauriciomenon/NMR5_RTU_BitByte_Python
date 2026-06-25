#!/usr/bin/env bash
set -Eeuo pipefail

exe_path="${1:?missing executable path}"
out_dir="${2:?missing output directory}"
version="${3:?missing version}"

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

appdir="$out_dir/NMR5QtQML.AppDir"
appimage_output="$out_dir/nmr5-qml-$version-linux-with-qt.AppImage"
qml_dir="$script_dir/../qml"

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

rm -rf "$out_dir"
mkdir -p "$appdir/usr/bin" "$appdir/usr/share/applications"
cp "$exe_path" "$appdir/usr/bin/nmr5_qml"
chmod +x "$appdir/usr/bin/nmr5_qml"

cat >"$appdir/usr/share/applications/nmr5-qml.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=NMR5 Qt/QML
Exec=nmr5_qml
Categories=Utility;
DESKTOP

(
    cd "$out_dir"
    "$linuxdeployqt_path" "NMR5QtQML.AppDir/usr/share/applications/nmr5-qml.desktop" \
        -qmldir="$qml_dir" \
        -appimage
)

appimage_file="$(find "$out_dir" -maxdepth 1 -type f -name "*.AppImage" -print | tail -n 1 || true)"
if [[ -n "$appimage_file" ]]; then
    mv "$appimage_file" "$appimage_output"
fi

echo "Created Linux package in $out_dir for version $version"
if [[ -f "$appimage_output" ]]; then
    echo "Created AppImage $appimage_output"
else
    echo "linuxdeployqt did not create a .AppImage file. Check logs." >&2
fi
