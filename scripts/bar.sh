#!/bin/dash

# ^c$var^ = fg color
# ^b$var^ = bg color

# load colors
. ~/.config/chadwm/scripts/bar_themes/tundra

cpu() {
  cpu_val=$(grep -o "^[^ ]*" /proc/loadavg)

  printf "^c$black^ ^b$green^ CPU"
  printf "^c$white^ ^b$grey^ $cpu_val ^b$black^"
}

# number of stored notifications, written by notifications.py; ^a^ marks the end of the clickable area
notifications() {
  read -r n 2>/dev/null <"${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/chadwm-notifications" || n=0

  case "$n" in
  0) printf "  ^c$white^  󰂜 No notifications ^a^" ;;
  1) printf "  ^c$blue^  󰂚 1 notification ^a^" ;;
  *) printf "  ^c$blue^  󰂚 $n notifications ^a^" ;;
  esac
}

mem() {
  printf "^c$red^^b$black^  "
  printf "^c$red^ $(free -h | awk '/^Mem/ { print $3 }' | sed s/i//g)"
}

clock() {
	printf "^c$black^ ^b$darkblue^ 󱑆 "
	printf "^c$black^^b$blue^ $(date '+%H:%M') "
}

while true; do

  sleep 1 && xsetroot -name "$(notifications) $(cpu) $(mem) $(clock)"
done
