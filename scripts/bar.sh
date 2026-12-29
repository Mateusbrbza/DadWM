#!/bin/dash

# ^c$var^ = fg color
# ^b$var^ = bg color

# load colors
. ~/.config/dadwm/scripts/bar_themes/tundra

# section COLOR ICON TEXT: no background, only the color
section() {
  printf "^c$1^^b$black^ $2 $3 "
}

# number of stored notifications, written by notifications.py; ^a^ marks the end of the clickable area
notifications() {
  read -r n 2>/dev/null <"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/dadwm-notifications" || n=0

  case "$n" in
  0) section "$white" 󰂜 "No notifications" ;;
  1) section "$blue" 󰂚 "1 notification" ;;
  *) section "$blue" 󰂚 "$n notifications" ;;
  esac
  printf "^a^"
}

cpu() {
  read -r load _ </proc/loadavg
  section "$green"  "$load"
}

mem() {
  section "$red"  "$(free -h | awk '/^Mem/ { sub("i", "", $3); print $3 }')"
}

# goes to the end of the bar, like in macOS
clock() {
  printf "^c$black^^b$darkblue^ 󱑆 ^b$blue^ $(LC_ALL=C date '+%a %b %-d, %I:%M %P') "
}

# the systray goes before the text; to move it, put ^s^ where it should be
while true; do
  sleep 1 && xsetroot -name "$(notifications)$(cpu)$(mem) $(clock)"
done
