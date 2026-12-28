#!/bin/sh
# Painel de dispositivos Bluetooth.
exec "$(dirname "$(readlink -f "$0")")/panel.sh" bluetooth "Bluetooth" 84 22
