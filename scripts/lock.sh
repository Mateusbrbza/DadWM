#!/bin/sh
# Locks the screen with xsecurelock, in the style of hyprlock: blurred wallpaper
# (lock-bg.sh) and nothing but the password field (auth_pill.py).

if ! command -v xsecurelock >/dev/null; then
    notify-send -u critical "Screen NOT locked" "Install xsecurelock: sudo apt install xsecurelock"
    exit 1
fi

dir=$(dirname "$(readlink -f "$0")")
export LOCK_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/chadwm"
export XSECURELOCK_SAVER="$dir/lock-bg.sh"
export XSECURELOCK_BACKGROUND_COLOR="#111827"
export XSECURELOCK_DISCARD_FIRST_KEYPRESS=0  # the first key already counts as password

# If the custom field cannot run, use xsecurelock's own, so the user is never locked out.
if "$dir/auth_pill.py" --check 2>/dev/null; then
    export XSECURELOCK_AUTH="$dir/auth_pill.py"
else
    export XSECURELOCK_PASSWORD_PROMPT=asterisks
    export XSECURELOCK_FONT="JetBrainsMono Nerd Font:size=16"
    export XSECURELOCK_AUTH_BACKGROUND_COLOR="#111827"
    export XSECURELOCK_AUTH_FOREGROUND_COLOR="#A5B4FC"
fi

exec xsecurelock
