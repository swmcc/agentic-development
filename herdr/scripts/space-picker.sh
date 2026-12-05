#!/bin/sh
# space-picker: fuzzy-find a Space and jump to it. Spaces only, unlike the goto
# picker, which lists every pane. Runs in a popup on prefix+space.
#
# Shows the swmcc.space-icons label (icon and name) when it's there, and the
# Space's agent state; the Space you're in is marked with ▸.
set -u

command -v fzf >/dev/null || { echo "space-picker: needs fzf (brew install fzf)"; sleep 3; exit 1; }

# id <TAB> marker <TAB> label <TAB> state; fzf shows all but the id.
pick=$(herdr workspace list | jq -r '
  .result.workspaces | sort_by(.number)[] |
  [ .workspace_id,
    (if .focused then "▸" else " " end),
    (.tokens.label // .label),
    (if .agent_status == "unknown" then "" else .agent_status end)
  ] | @tsv' |
  fzf --delimiter='\t' --with-nth=2.. --nth=2 --reverse --no-info \
      --prompt='space ❯ ' --pointer='▌' --header='enter to jump · esc to close' |
  cut -f1)

[ -n "$pick" ] && herdr workspace focus "$pick" >/dev/null
exit 0
