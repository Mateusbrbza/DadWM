#!/bin/sh
# Lock screen background, called by xsecurelock for each monitor: the current
# wallpaper, blurred, with the empty password field in the center.
# If anything fails here, the screen stays locked, with a plain background.

dir=$(dirname "$(readlink -f "$0")")
size=$(xwininfo -id "$XSCREENSAVER_WINDOW" | awk '/Width:/ {w=$2} /Height:/ {print w "x" $2}')
half="$((${size%x*} / 2))x$((${size#*x} / 2))"
blur="$LOCK_CACHE/lock-$size.png"       # background only; auth_pill.py uses it too
idle="$LOCK_CACHE/lock-$size-idle.png"  # background with the empty field

# ~/.fehbg has the last wallpaper set by feh.
wall=$(sed -n "s/.*'\(.*\)'[^']*$/\1/p" ~/.fehbg 2>/dev/null | tail -1)
# The images are rebuilt when the wallpaper or the scripts change.
key="$wall $(stat -c %Y "$wall" "$0" "$dir/auth_pill.py" 2>/dev/null | tr '\n' ' ')"

if [ -f "$wall" ] && [ "$(cat "$idle.key" 2>/dev/null)" != "$key" ]; then
    mkdir -p "$LOCK_CACHE"
    convert "$wall" -resize "$half^" -gravity center -extent "$half" -blur 0x9 -resize "$size!" \
        -fill '#111827' -colorize 30 "PNG24:$blur.tmp" && mv "$blur.tmp" "$blur" &&
        "$dir/auth_pill.py" --idle "$blur" "$idle.tmp" && mv "$idle.tmp" "$idle" &&
        echo "$key" > "$idle.key"
fi

[ -f "$idle" ] || exec sleep infinity
exec feh --window-id "$XSCREENSAVER_WINDOW" --no-fehbg --no-menus --hide-pointer "$idle"
