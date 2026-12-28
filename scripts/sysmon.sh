#!/bin/sh
# Process and resource monitor.
dir=$(dirname "$(readlink -f "$0")")

# normally started by run.sh; does nothing if it is already recording
setsid -f "$dir/sysmon-history.sh" >/dev/null 2>&1

exec "$dir/panel.sh" sysmon "System monitor" 112 35
