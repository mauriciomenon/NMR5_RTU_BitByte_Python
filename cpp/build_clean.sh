#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${1:-$ROOT_DIR/build}"
DEPLOY_DIR="$ROOT_DIR/deploy"
PROJECT_LOG="$BUILD_DIR/runtime-check.log"
VISUAL_SMOKE_LOG="$BUILD_DIR/visual-smoke.log"
VISUAL_SMOKE_IMG="$BUILD_DIR/visual-smoke.png"

echo "Cleaning C++ build artifacts in: $ROOT_DIR"
rm -rf "$BUILD_DIR" "$DEPLOY_DIR"
rm -f "$PROJECT_LOG" "$VISUAL_SMOKE_LOG" "$VISUAL_SMOKE_IMG"
mkdir -p "$BUILD_DIR"

if [[ -n "${CPP_CMAKE_CMD:-}" ]]; then
    cmake_cmd="$CPP_CMAKE_CMD"
elif command -v qt-cmake >/dev/null 2>&1; then
    cmake_cmd="qt-cmake"
else
    cmake_cmd="cmake"
fi

echo "Configuring with $cmake_cmd"
"$cmake_cmd" -S "$ROOT_DIR" -B "$BUILD_DIR" -G "${NMR5_CMAKE_GENERATOR:-Ninja}"
"$cmake_cmd" --build "$BUILD_DIR"

echo "Build finished. Binaries in: $BUILD_DIR"
