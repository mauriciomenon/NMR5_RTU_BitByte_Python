#!/usr/bin/env bash
# Build a self-extracting .run: run_header.sh (id and exe path filled in) + tar.gz of <src_parent>/<src_name>
# and of .nmr5-manifest (the "<size> <path>" list run_header.sh checks before it reuses an extraction).
# Usage: make_run.sh <id> <exe_rel> <src_parent> <src_name> <out.run>
set -Eeuo pipefail

if [[ $# -ne 5 ]]; then
  echo "Usage: $0 <id> <exe_rel> <src_parent> <src_name> <out.run>" >&2
  exit 2
fi
id="$1" exe_rel="$2" src_parent="$3" src_name="$4" out="$5"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ ! "$id" =~ ^[A-Za-z0-9._-]+$ ]]; then echo "Unsupported id: $id" >&2; exit 2; fi
if [[ ! "$exe_rel" =~ ^[A-Za-z0-9._/-]+$ || "$exe_rel" == /* || "$exe_rel" == *..* ]]; then
  echo "exe_rel must be a relative path inside the payload: $exe_rel" >&2
  exit 2
fi
if [[ ! -x "$src_parent/$exe_rel" ]]; then echo "Executable not found: $src_parent/$exe_rel" >&2; exit 1; fi

# The manifest is built in a temp dir and added as a second tar member, so the source tree is not touched.
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
payload="$work/payload.tar.gz"
(cd "$src_parent" && find "$src_name" -type f ! -name .nmr5-manifest -printf '%s %p\n') | LC_ALL=C sort > "$work/.nmr5-manifest"
tar --owner=0 --group=0 --numeric-owner -czf "$payload" -C "$src_parent" "$src_name" -C "$work" .nmr5-manifest
# Content hash in the cache dir name: a rebuilt payload never reuses a stale extraction.
sha="$(sha256sum "$payload" | cut -c1-12)"
sed -e "s|@ID@|${id}-${sha}|" -e "s|@EXE_REL@|${exe_rel}|" "$here/run_header.sh" > "$out"
cat "$payload" >> "$out"
chmod +x "$out"
echo "RUN created: $out"
