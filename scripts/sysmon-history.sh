#!/bin/dash
# Records CPU, memory and network in the background, so that the system monitor
# opens with its graphs already filled in. Started by run.sh and by sysmon.sh.
#
# Each line: uptime (1/100 s), CPU and memory (1/10 %), download and upload (bytes/s).
# The file is in RAM and never goes much beyond KEEP lines * 2.
# The calculations are the same as in sysmon.py (psutil).

KEEP=300 # HISTORY in sysmon.py
file="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}/chadwm-sysmon"

exec 9>"$file.lock" || exit
flock -n 9 || exit 0 # already recording

sample() {
  read -r up _ </proc/uptime
  now=${up%.*}${up#*.}

  read -r _ user nice sys idle iowait irq soft steal _ </proc/stat
  total=$((user + nice + sys + idle + iowait + irq + soft + steal))
  busy=$((total - idle - iowait))

  while read -r key value _; do
    case $key in
    MemTotal:) mem_total=$value ;;
    MemAvailable:) mem=$(((mem_total - value) * 1000 / mem_total)); break ;;
    esac
  done </proc/meminfo

  rx=0 tx=0
  while IFS=' :' read -r name r _ _ _ _ _ _ _ t _; do
    case $name in Inter-* | face) continue ;; esac
    rx=$((rx + r)) tx=$((tx + t))
  done </proc/net/dev
}

lines=$KEEP # trims what an earlier run left on the first turn
sample
while sleep 1.5 9>&-; do
  now0=$now total0=$total busy0=$busy rx0=$rx tx0=$tx
  sample
  dt=$((now - now0)) ticks=$((total - total0))
  [ "$dt" -gt 0 ] && [ "$ticks" -gt 0 ] || continue
  cpu=$(((busy - busy0) * 1000 / ticks))
  down=$(((rx - rx0) * 100 / dt)) upload=$(((tx - tx0) * 100 / dt))
  # an interface that goes away takes its counters with it
  [ "$cpu" -ge 0 ] || cpu=0
  [ "$down" -ge 0 ] || down=0
  [ "$upload" -ge 0 ] || upload=0

  # the folder is gone after logging out
  echo "$now $cpu $mem $down $upload" 2>/dev/null >>"$file" || exit
  lines=$((lines + 1))
  if [ "$lines" -ge $((KEEP * 2)) ]; then
    tail -n "$KEEP" "$file" >"$file.new" && mv "$file.new" "$file"
    lines=$KEEP
  fi
done
