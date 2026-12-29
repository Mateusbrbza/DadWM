#!/bin/dash

# ^c$var^ = fg color
# ^b$var^ = bg color

# load colors
. ~/.config/dadwm/scripts/bar_themes/tundra

# section COLOR ICON TEXT: no background, only the color
section() {
  printf "^c$1^^b$black^ $2 $3 "
}

# tooltip of the date and time: number of stored notifications, written by notifications.py
notifications() {
  read -r n 2>/dev/null <"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/dadwm-notifications" || n=0

  case "$n" in
  0) printf "󰂜 No notifications" ;;
  1) printf "󰂚 1 notification" ;;
  *) printf "󰂚 $n notifications" ;;
  esac
}

cpu() {
  read -r load _ </proc/loadavg
  section "$green"  "$load"
}

mem() {
  section "$red"  "$(free -h | awk '/^Mem/ { sub("i", "", $3); print $3 }')"
}

# goes to the end of the bar, like in macOS; ^a^ marks the start of the part that shows the
# ^t...^ tooltip and opens the notification list when clicked
clock() {
  printf "^t$(notifications)^^a^^c$black^^b$darkblue^ 󱑆 ^b$blue^ $(LC_ALL=C date '+%a %b %-d, %I:%M %P') "
}

# the systray goes before the text; to move it, put ^s^ where it should be
while true; do
  sleep 1 && xsetroot -name "$(cpu)$(mem) $(clock)"
done
