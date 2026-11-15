#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/python/lib/build_common.sh
source "$root_dir/scripts/python/lib/build_common.sh"

"$root_dir/scripts/python/build_python_nuitka_macos.sh"
arch="$(normalize_arch)"
app_path="$root_dir/dist/macos/$arch/nuitka/$app_display_name Nuitka.app"

if [[ -d "$app_path" ]]; then
    open "$app_path"
else
    "$root_dir/dist/macos/$arch/nuitka/$app_slug-nuitka"
fi
