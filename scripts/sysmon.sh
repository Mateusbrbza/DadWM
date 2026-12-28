#!/bin/sh
# Process and resource monitor.
exec "$(dirname "$(readlink -f "$0")")/panel.sh" sysmon "System monitor" 112 35
