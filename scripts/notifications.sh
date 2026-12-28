#!/bin/sh
# Notificacoes. Sem argumento, inicia o servico; "toggle" abre ou fecha a lista.

if [ "$1" = toggle ]; then
    exec gdbus call --session --timeout 2 --dest org.freedesktop.Notifications \
        --object-path /org/freedesktop/Notifications \
        --method org.chadwm.Notifications.Toggle >/dev/null
fi

# se nao puder rodar (falta uma dependencia, por exemplo), usa o dunst
"$(dirname "$(readlink -f "$0")")/notifications.py" || exec dunst
