#!/usr/bin/env bash
# Clean + test + build all PyInstaller distributables into dist/macos/amd64/.
set -Eeuo pipefail

root_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$root_dir/scripts/python/build_shortcut.sh" macos amd64
