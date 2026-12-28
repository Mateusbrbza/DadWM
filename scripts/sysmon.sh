#!/bin/sh
# Abre o painel de processos/recursos numa janela flutuante; se ja estiver aberto, fecha.
# A classe "sysmon" tem uma regra (overlay: na frente de tudo, com o foco) no config.def.h.

pkill -u "$(id -u)" -f '^alacritty --class sysmon ' && exit

exec alacritty --class sysmon --title "Monitor do sistema" \
    -o window.dimensions.columns=112 -o window.dimensions.lines=35 \
    -o window.padding.x=4 -o window.padding.y=4 \
    -o 'colors.primary.background="#111827"' \
    -e /usr/bin/python3 "$(dirname "$(readlink -f "$0")")/sysmon.py"
