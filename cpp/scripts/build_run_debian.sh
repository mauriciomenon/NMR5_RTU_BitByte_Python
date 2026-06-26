#!/usr/bin/env bash
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# shellcheck source=cpp/scripts/lib/build_common.sh
source "$root_dir/scripts/lib/build_common.sh"

"$root_dir/scripts/build_debian.sh"
arch="$(normalize_arch)"

"$root_dir/dist/debian/$arch/nmr5_rtu"
