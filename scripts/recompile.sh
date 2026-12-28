#!/bin/sh
# Rebuilds, installs and restarts chadwm without ending the session.
# Usage: recompile-wm (alias) or ./scripts/recompile.sh

set -e
cd "$(dirname "$(readlink -f "$0")")/../chadwm"

# Build without sudo; "clean" also deletes config.h, recreated from config.def.h.
# If the build fails, nothing is installed or restarted.
make clean
make
sudo make install

for pid in $(pgrep -u "$(id -u)" -x chadwm); do
    # A chadwm that does not handle SIGHUP would die from it, ending the session
    # (bit 0 de SigCgt = SIGHUP).
    case $(awk '/^SigCgt:/ {print $2}' "/proc/$pid/status") in
        *[13579bdf])
            kill -HUP "$pid"
            # chadwm only notices the signal on the next X event
            xsetroot -name "" 2>/dev/null || true
            echo "chadwm restarted."
            ;;
        *)
            echo "Installed. This chadwm is too old to restart by itself:"
            echo "press Super+Shift+R this time."
            ;;
    esac
done
