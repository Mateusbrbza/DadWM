#!/bin/sh
# Notifications. With no argument, starts the service; "toggle" opens or closes the list;
# "silence" and "unsilence" hold or release the popups (the file is gone after logging out).

silenced="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/chadwm-silenced"
case "$1" in
silence) exec touch "$silenced" ;;
unsilence) exec rm -f "$silenced" ;;
esac

if [ "$1" = toggle ]; then
    exec gdbus call --session --timeout 2 --dest org.freedesktop.Notifications \
        --object-path /org/freedesktop/Notifications \
        --method org.chadwm.Notifications.Toggle >/dev/null
fi

# if it cannot run (a missing dependency, for example), use dunst
"$(dirname "$(readlink -f "$0")")/notifications.py" || exec dunst
