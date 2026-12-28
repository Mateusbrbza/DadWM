#!/bin/sh
# Bluetooth devices panel.
exec "$(dirname "$(readlink -f "$0")")/panel.sh" bluetooth "Bluetooth" 84 22
