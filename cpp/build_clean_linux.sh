#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${1:-$ROOT_DIR/build}"

DEPLOY_DIR="$ROOT_DIR/deploy"
PROJECT_LOG="$BUILD_DIR/runtime-check.log"
VISUAL_SMOKE_LOG="$BUILD_DIR/visual-smoke.log"
VISUAL_SMOKE_IMG="$BUILD_DIR/visual-smoke.png"

echo "Cleaning Debian C++ build artifacts in: $ROOT_DIR"
rm -rf "$BUILD_DIR" "$DEPLOY_DIR"
rm -f "$PROJECT_LOG" "$VISUAL_SMOKE_LOG" "$VISUAL_SMOKE_IMG"
mkdir -p "$BUILD_DIR"

CMAKE_BIN="${CPP_CMAKE_CMD:-cmake}"
if [[ -n "${CPP_CMAKE_CMD:-}" ]]; then
    CMAKE_BIN="$CPP_CMAKE_CMD"
elif [[ -n "${NMR5_CMAKE_CMD:-}" ]]; then
    CMAKE_BIN="$NMR5_CMAKE_CMD"
fi

GENERATOR="${NMR5_CMAKE_GENERATOR:-Ninja}"

echo "Configuring with $CMAKE_BIN and generator $GENERATOR"
"$CMAKE_BIN" -S "$ROOT_DIR" -B "$BUILD_DIR" -G "$GENERATOR"
"$CMAKE_BIN" --build "$BUILD_DIR"

echo "Build finished. Binaries in: $BUILD_DIR"
