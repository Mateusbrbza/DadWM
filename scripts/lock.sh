#!/bin/sh
# Bloqueia a tela com o xsecurelock, no estilo do hyprlock: papel de parede
# desfocado (lock-bg.sh) e so o campo de senha (auth_pill.py).

if ! command -v xsecurelock >/dev/null; then
    notify-send -u critical "Tela NÃO bloqueada" "Instale o xsecurelock: sudo apt install xsecurelock"
    exit 1
fi

dir=$(dirname "$(readlink -f "$0")")
export LOCK_CACHE="${XDG_CACHE_HOME:-$HOME/.cache}/chadwm"
export XSECURELOCK_SAVER="$dir/lock-bg.sh"
export XSECURELOCK_BACKGROUND_COLOR="#111827"
export XSECURELOCK_DISCARD_FIRST_KEYPRESS=0  # a primeira tecla ja conta como senha

# Se o campo proprio nao puder rodar, usa o do xsecurelock, para nunca prender o usuario fora.
if "$dir/auth_pill.py" --check 2>/dev/null; then
    export XSECURELOCK_AUTH="$dir/auth_pill.py"
else
    export XSECURELOCK_PASSWORD_PROMPT=asterisks
    export XSECURELOCK_FONT="JetBrainsMono Nerd Font:size=16"
    export XSECURELOCK_AUTH_BACKGROUND_COLOR="#111827"
    export XSECURELOCK_AUTH_FOREGROUND_COLOR="#A5B4FC"
fi

exec xsecurelock
