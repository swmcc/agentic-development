#!/usr/bin/env bash
# space-bookmarks: up to nine bookmarked Spaces, Harpoon-style. Bookmark one from
# the Space picker (prefix+space, then ctrl-b), then prefix+a and a number jumps
# straight to it.
#
#   space-bookmarks              the popup: 1-9 jumps, x then 1-9 removes, esc closes
#   space-bookmarks toggle NAME  bookmark the Space called NAME, or un-bookmark it
#   space-bookmarks number NAME  print NAME's bookmark number, if it has one
#
# Bookmarks are Space names, one per line, so they survive a herdr restart.
set -u

FILE="${XDG_STATE_HOME:-$HOME/.local/state}/herdr/space-bookmarks"
mkdir -p "$(dirname "$FILE")"
touch "$FILE"

# Space name <TAB> id <TAB> label shown in the sidebar (icon and name).
spaces() {
  herdr workspace list | jq -r '.result.workspaces[] | [.label, .workspace_id, (.tokens.label // .label)] | @tsv'
}

case "${1:-}" in
toggle)
  name="${2:?space name}"
  if grep -qxF "$name" "$FILE"; then
    grep -vxF "$name" "$FILE" > "$FILE.new"; mv "$FILE.new" "$FILE"
  elif [ "$(grep -c . "$FILE")" -lt 9 ]; then
    echo "$name" >> "$FILE"
  fi
  exit 0
  ;;
number)
  grep -nxF "${2:?space name}" "$FILE" | cut -d: -f1
  exit 0
  ;;
esac

all=$(spaces)
while true; do
  clear
  printf '\n  \033[1mbookmarks\033[0m\n\n'
  n=0
  while IFS= read -r name; do
    n=$((n + 1))
    shown=$(awk -F'\t' -v n="$name" '$1 == n { print $3; exit }' <<<"$all")
    printf '  \033[1m%d\033[0m  %s\n' "$n" "${shown:-$name  (closed)}"
  done < "$FILE"
  [ "$n" -gt 0 ] || printf '  none yet: prefix+space, then ctrl-b on a Space\n'
  printf '\n  \033[2m1-9 jump · x remove · esc close\033[0m'

  IFS= read -rsn1 key
  case "$key" in
  [1-9])
    name=$(sed -n "${key}p" "$FILE")
    id=$(awk -F'\t' -v n="$name" '$1 == n { print $2; exit }' <<<"$all")
    [ -n "$id" ] && herdr workspace focus "$id" >/dev/null && exit 0
    ;;
  x)
    printf '\n  remove which? '
    IFS= read -rsn1 key
    case "$key" in [1-9]) sed -i '' "${key}d" "$FILE" 2>/dev/null || sed -i "${key}d" "$FILE" ;; esac
    ;;
  $'\e' | q | '') exit 0 ;;
  esac
done
