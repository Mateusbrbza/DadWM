#!/bin/sh

xrdb merge ~/.Xresources
export QT_FONT_DPI=96
export XCURSOR_THEME=Bibata-Modern-Ice XCURSOR_SIZE=24

# apps ask the portal whether to use the dark theme, and it picks its settings by desktop
# name (gtk/dadwm-portals.conf). It may be left over from another session, hence the restart.
export XDG_CURRENT_DESKTOP=dadwm
dbus-update-activation-environment --systemd DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP XCURSOR_THEME XCURSOR_SIZE
# Its GTK part fails when the previous session ends and has to be up first: otherwise the
# portal hangs waiting for it, and so do the apps that ask.
{
    systemctl --user reset-failed xdg-desktop-portal-gtk
    systemctl --user restart xdg-desktop-portal-gtk && systemctl --user restart xdg-desktop-portal
} 2>/dev/null &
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
