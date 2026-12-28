#!/bin/sh
# Abre um painel .py desta pasta numa janela do alacritty; se ja estiver aberto, fecha.
# Uso: panel.sh NOME TITULO COLUNAS LINHAS
#
# Todos usam a classe "sysmon", que tem a regra de overlay no config.def.h e os
# cantos arredondados no picom.conf. O que muda entre eles e a instancia.

class="sysmon,$1"
pkill -u "$(id -u)" -f "^alacritty --class $class " && exit

exec alacritty --class "$class" --title "$2" \
    -o window.dimensions.columns="$3" -o window.dimensions.lines="$4" \
    -o window.padding.x=4 -o window.padding.y=4 \
    -o 'colors.primary.background="#111827"' \
    -e /usr/bin/python3 "$(dirname "$(readlink -f "$0")")/$1.py"
