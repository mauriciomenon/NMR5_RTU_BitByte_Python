#!/usr/bin/env bash
# Self-extracting launcher header. make_run.sh fills @ID@ and @EXE_REL@ and appends a tar.gz payload.
# The payload carries .nmr5-manifest ("<size> <path>" per file): before reuse the extracted tree must still
# match it, else it is extracted again. Older extractions of the same app are removed unless still running.
set -Eeuo pipefail
id='@ID@'
exe_rel='@EXE_REL@'
cache_root="${XDG_CACHE_HOME:-$HOME/.cache}/nmr5_rtu"
app="$cache_root/$id"
manifest="$app/.nmr5-manifest"

# True when every manifest entry exists with its size. One find pass; files the app created are ignored.
tree_matches() {
  [[ -x "$app/$exe_rel" && -f "$manifest" ]] || return 1
  [[ -z "$(find "$app" -type f ! -name .nmr5-manifest -printf '%s %P\n' | LC_ALL=C sort | LC_ALL=C comm -23 "$manifest" -)" ]]
}

if ! tree_matches; then
  mkdir -p "$cache_root"
  tmp="$(mktemp -d "$cache_root/.$id.XXXXXX")"
  trap 'rm -rf -- "$tmp"' EXIT
  line="$(awk '/^__PAYLOAD_BELOW__$/ {print NR + 1; exit}' "$0")"
  tail -n +"$line" "$0" | tar -xz -C "$tmp"
  rm -rf -- "$app"
  mv -- "$tmp" "$app"
  trap - EXIT
fi

# Other cache dirs of this app: same id up to the first "-<digit>" (the version). In-progress extractions
# start with "." and never match the glob.
prefix="${id%%-[0-9]*}-"
running=""
for old in "$cache_root/$prefix"*; do
  if [[ ! -d "$old" || -L "$old" || "$old" == "$app" ]]; then continue; fi
  if [[ -z "$running" ]]; then running="$(readlink /proc/[0-9]*/exe 2>/dev/null || true)"$'\n'; fi
  # Kept while a process runs from inside it.
  if [[ $'\n'"$running" == *$'\n'"$old/"* ]]; then continue; fi
  rm -rf -- "$old" || true
done

# shellcheck disable=SC2093 # nothing below is script: the marker line starts the binary payload
exec "$app/$exe_rel" "$@"
__PAYLOAD_BELOW__
