#!/bin/sh
# Opens a .py panel from this folder in an alacritty window; closes it if already open.
# Usage: panel.sh NAME TITLE COLUMNS LINES
#
# They all use the "sysmon" class, which has the overlay rule in config.def.h.
# Only the instance differs between them.

class="sysmon,$1"
pkill -u "$(id -u)" -f "^alacritty --class $class " && exit

# The "Mono" font variant shrinks icons to one cell; this one keeps them at full size.
font="JetBrainsMono Nerd Font"

exec alacritty --class "$class" --title "$2" \
    -o window.dimensions.columns="$3" -o window.dimensions.lines="$4" \
    -o window.resize_increments=false \
    -o window.padding.x=4 -o window.padding.y=4 \
    -o "font.normal.family='$font'" -o "font.bold.family='$font'" \
    -o 'colors.primary.background="#111827"' \
    -e /usr/bin/python3 "$(dirname "$(readlink -f "$0")")/$1.py"
