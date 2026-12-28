#!/bin/sh
# Fundo da tela de bloqueio, chamado pelo xsecurelock para cada monitor: papel de
# parede atual desfocado, com o campo de senha vazio no centro.
# Se algo falhar aqui, a tela continua bloqueada, com fundo liso.

dir=$(dirname "$(readlink -f "$0")")
size=$(xwininfo -id "$XSCREENSAVER_WINDOW" | awk '/Width:/ {w=$2} /Height:/ {print w "x" $2}')
half="$((${size%x*} / 2))x$((${size#*x} / 2))"
blur="$LOCK_CACHE/lock-$size.png"       # so o fundo; o auth_pill.py tambem usa
idle="$LOCK_CACHE/lock-$size-idle.png"  # fundo com o campo vazio

# O ~/.fehbg guarda o ultimo papel de parede aplicado pelo feh.
wall=$(sed -n "s/.*'\(.*\)'[^']*$/\1/p" ~/.fehbg 2>/dev/null | tail -1)
# As imagens sao refeitas quando o papel de parede ou os scripts mudam.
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
