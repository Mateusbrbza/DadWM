#!/bin/sh

xrdb merge ~/.Xresources
export QT_FONT_DPI=96
feh --bg-fill ~/.config/chadwm/wallpaper/degirled.png &
xset r rate 200 50 &
setxkbmap -layout us,br &
picom --config ~/.config/chadwm/picom/picom.conf &
~/.config/chadwm/scripts/notifications.sh &
flameshot &

eww -c ~/.config/eww open eww &
dash ~/.config/chadwm/scripts/bar.sh &
~/.config/chadwm/scripts/sysmon-history.sh &
while type chadwm >/dev/null; do chadwm && continue || break; done
