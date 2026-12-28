#!/bin/sh

xrdb merge ~/.Xresources
export QT_FONT_DPI=96
feh --bg-fill ~/.config/dadwm/wallpaper/degirled.png &
xset r rate 200 50 &
setxkbmap -layout us,br &
picom --config ~/.config/dadwm/picom/picom.conf &
~/.config/dadwm/scripts/notifications.sh &
flameshot &

eww -c ~/.config/eww open eww &
dash ~/.config/dadwm/scripts/bar.sh &
~/.config/dadwm/scripts/sysmon-history.sh &
while type dadwm >/dev/null; do dadwm && continue || break; done
