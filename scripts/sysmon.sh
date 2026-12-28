#!/bin/sh
# Monitor de processos e recursos.
exec "$(dirname "$(readlink -f "$0")")/panel.sh" sysmon "System monitor" 112 35
