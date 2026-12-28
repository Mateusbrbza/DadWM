#!/bin/sh
# Notificacoes. Sem argumento, inicia o servico; "toggle" abre ou fecha a lista;
# "silence" e "unsilence" seguram ou liberam os popups (o arquivo some ao sair da sessao).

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

# se nao puder rodar (falta uma dependencia, por exemplo), usa o dunst
"$(dirname "$(readlink -f "$0")")/notifications.py" || exec dunst
