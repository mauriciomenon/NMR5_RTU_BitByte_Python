#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${1:-$ROOT_DIR/build}"
OLD_BUILD_DIR="$BUILD_DIR.previous.$$"

DEPLOY_DIR="$ROOT_DIR/deploy"
PROJECT_LOG="$BUILD_DIR/runtime-check.log"
VISUAL_SMOKE_LOG="$BUILD_DIR/visual-smoke.log"
VISUAL_SMOKE_IMG="$BUILD_DIR/visual-smoke.png"
build_succeeded=0

echo "Cleaning Debian C++ build artifacts in: $ROOT_DIR"
cleanup() {
    if [[ "$build_succeeded" -eq 0 ]]; then
        rm -rf "$BUILD_DIR"
        if [[ -e "$OLD_BUILD_DIR" ]]; then
            mv "$OLD_BUILD_DIR" "$BUILD_DIR"
        fi
    fi
}
trap cleanup EXIT

rm -rf "$OLD_BUILD_DIR"
if [[ -e "$BUILD_DIR" ]]; then
    mv "$BUILD_DIR" "$OLD_BUILD_DIR"
fi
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

build_succeeded=1
rm -rf "$DEPLOY_DIR" "$OLD_BUILD_DIR"
rm -f "$PROJECT_LOG" "$VISUAL_SMOKE_LOG" "$VISUAL_SMOKE_IMG"
trap - EXIT

echo "Build finished. Binaries in: $BUILD_DIR"
