#!/bin/sh
# Recompila, instala e reinicia o chadwm sem encerrar a sessao.
# Uso: recompile-wm (alias) ou ./scripts/recompile.sh

set -e
cd "$(dirname "$(readlink -f "$0")")/../chadwm"

# Compila sem sudo; "clean" tambem apaga o config.h, recriado a partir do config.def.h.
# Se a compilacao falhar, nada e instalado nem reiniciado.
make clean
make
sudo make install

for pid in $(pgrep -u "$(id -u)" -x chadwm); do
    # Um chadwm que nao trata SIGHUP morreria com o sinal, derrubando a sessao
    # (bit 0 de SigCgt = SIGHUP).
    case $(awk '/^SigCgt:/ {print $2}' "/proc/$pid/status") in
        *[13579bdf])
            kill -HUP "$pid"
            # o chadwm so percebe o sinal no proximo evento do X
            xsetroot -name "" 2>/dev/null || true
            echo "chadwm reiniciado."
            ;;
        *)
            echo "Instalado. Este chadwm e antigo demais para reiniciar sozinho:"
            echo "pressione Super+Shift+R desta vez."
            ;;
    esac
done
