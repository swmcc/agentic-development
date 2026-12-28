#!/bin/sh
# Segments for herdr's tab bar (ui.tab_bar_right). One segment per call:
#   status.sh spotify | wifi | battery | todo | meeting | git
# Printing nothing hides the segment. Icons need a Nerd Font; herdr strips
# colour, so the glyphs are all the styling there is.

case "$1" in
spotify)
  # "is running" checks without launching Spotify. The first run asks macOS
  # for permission to control Spotify; if it's refused this prints nothing.
  out=$(osascript 2>/dev/null <<'EOF'
if application "Spotify" is running then
  tell application "Spotify"
    if player state is playing then
      return "playing|" & (name of current track)
    else if player state is paused then
      return "paused|" & (name of current track)
    end if
  end tell
end if
EOF
)
  track=$(printf '%s' "${out#*|}" | cut -c1-14)
  case "$out" in
    playing\|*) echo "󰝚 󰐊 $track" ;;
    paused\|*) echo "󰝚 󰏤 $track" ;;
  esac
  ;;
wifi)
  # macOS redacts the SSID without Location Services, so show link state.
  # Wi-Fi is en0 on laptops but not on Macs with built-in Ethernet, so look it up.
  dev=$(networksetup -listallhardwareports | awk '/^Hardware Port: Wi-Fi$/ { getline; print $2; exit }')
  [ -n "$dev" ] || exit 0
  if ipconfig getsummary "$dev" 2>/dev/null | grep -q 'LinkStatusActive : TRUE'; then
    ssid=$(ipconfig getsummary "$dev" | awk -F' SSID : ' '/ SSID : /{print $2}')
    case "$ssid" in ''|'<redacted>') echo "󰖩" ;; *) echo "󰖩 $ssid" ;; esac
  else
    echo "󰖪 offline"
  fi
  ;;
battery)
  info=$(pmset -g batt | grep InternalBattery) || exit 0
  pct=$(echo "$info" | grep -oE '[0-9]+%' | tr -d %)
  case "$info" in
    *discharging*)
      case $((pct / 10)) in
        0) icon="󰂎" ;; 1) icon="󰁺" ;; 2) icon="󰁻" ;; 3) icon="󰁼" ;; 4) icon="󰁽" ;;
        5) icon="󰁾" ;; 6) icon="󰁿" ;; 7) icon="󰂀" ;; 8) icon="󰂁" ;; 9) icon="󰂂" ;;
        *) icon="󰁹" ;;
      esac ;;
    *) icon="󰂄" ;;
  esac
  echo "$icon $pct%"
  ;;
todo)
  # Open to-dos from swmcc/todo, with the urgent ones called out.
  "$HOME/Code/herdr-todo/bin/todo-cli" ls --tsv 2>/dev/null |
    awk -F'\t' '{ n++ } $4 ~ /urgent/ { u++ }
      END { if (n) printf "󰝖 %d todo%s\n", n, u ? "  󰈸 " u " urgent" : "" }'
  ;;
meeting)
  # Next meeting today, with a countdown once it's within the hour.
  ICALBUDDY="$(command -v icalBuddy || echo /opt/homebrew/bin/icalBuddy)"
  "$ICALBUDDY" -n -nc -b "" -ea -iep "datetime,title" -po "datetime,title" \
      -ps "|	|" -tf "%H:%M" eventsToday 2>/dev/null |
    awk -F'\t' -v now="$(date +%H:%M)" '
      $2 ~ /^(Lunch|Focus time) *$/ { next }
      {
        sub(/^today at /, "", $1); start = substr($1, 1, 5)
        if (start < now) next
        gsub(/ +$/, "", $2); title = substr($2, 1, 12)
        mins = (substr(start, 1, 2) * 60 + substr(start, 4, 2)) - (substr(now, 1, 2) * 60 + substr(now, 4, 2))
        printf "󰃰 %s %s%s\n", start, title, (mins <= 60 ? " " mins "m" : "")
        exit
      }'
  ;;
git)
  # Branch of the focused pane's repo; herdr runs this in that pane's cwd.
  branch=$(git branch --show-current 2>/dev/null) || exit 0
  [ -n "$branch" ] || branch=$(git rev-parse --short HEAD 2>/dev/null) || exit 0
  [ -n "$(git status --porcelain 2>/dev/null | head -1)" ] && branch="$branch ●"
  echo "󰘬 $branch"
  ;;
esac
