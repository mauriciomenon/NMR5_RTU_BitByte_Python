#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/python/lib/build_common.sh
source "$root_dir/scripts/python/lib/build_common.sh"

"$root_dir/scripts/python/build_python_nuitka_debian.sh"
arch="$(normalize_arch)"
"$root_dir/dist/debian/$arch/nuitka/nmr5_pyqt_nuitka"
