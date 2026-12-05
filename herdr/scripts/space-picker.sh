#!/usr/bin/env bash
# space-picker: fuzzy-find a Space and jump to it. Spaces only, unlike the goto
# picker, which lists every pane. Runs in a popup on prefix+space.
#
# Shows the swmcc.space-icons label (icon and name) when it's there, a pin and
# number on Spaces bookmarked with space-bookmarks, and the agent state. The
# Space you're in is marked with ▸. ctrl-b bookmarks the highlighted Space, or
# un-bookmarks it.
set -u

command -v fzf >/dev/null || { echo "space-picker: needs fzf (brew install fzf)"; sleep 3; exit 1; }

BOOKMARKS="${XDG_STATE_HOME:-$HOME/.local/state}/herdr/space-bookmarks"

# id <TAB> name <TAB> what fzf shows: "▸ PIN1 <icon> <name>  state". Columns are
# padded with spaces, not tabs, so they stay close together.
rows() {
  herdr workspace list | jq -r --rawfile marks <(cat "$BOOKMARKS" 2>/dev/null) '
    ($marks | split("\n") | map(select(length > 0))) as $m |
    .result.workspaces | sort_by(.number)[] |
    (.label as $l | $m | index($l)) as $i |
    [ .workspace_id, .label,
      ((if .focused then "▸" else " " end)
       + (if $i == null then "   " else " 󰐃\($i + 1)" end)
       + " " + (.tokens.label // .label)
       + (if .agent_status == "unknown" then "" else "  · \(.agent_status)" end))
    ] | @tsv'
}

if [ "${1:-}" = --rows ]; then rows; exit 0; fi

pick=$(rows |
  fzf --delimiter='\t' --with-nth=3 --reverse --no-info \
      --prompt='space ❯ ' --pointer='❯' --gutter=' ' \
      --header='enter jump · ctrl-b bookmark · esc close' \
      --bind "ctrl-b:execute-silent(herdr-space-bookmarks toggle {2})+reload($0 --rows)" |
  cut -f1)

[ -n "$pick" ] && herdr workspace focus "$pick" >/dev/null
exit 0
