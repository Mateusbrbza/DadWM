#!/bin/sh

rofi -show powermenu \
  -kb-row-down "j,Down,Control+n" -kb-row-up "k,Up,Control+p" \
  -modi "powermenu:/home/mateusbrbza/.config/chadwm/scripts/rofi-power-menu" \
  -theme-str 'window {width: 300px;}' \
  -theme-str 'listview {lines: 4; columns: 1;} inputbar {children: [prompt];}'
