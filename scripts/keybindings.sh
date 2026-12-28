#!/bin/sh

keybindings="
 APPS
  Super + Return          → Terminal (alacritty)
  Super + Space           → Rofi (app launcher)
  Super + E               → Hide window
  Super + Shift + E       → Restore hidden window

 WINDOWS
  Super + Q               → Close window
  Super + J               → Focus next window
  Super + K               → Focus previous window
  Super + Shift + J       → Move window down the stack
  Super + Shift + K       → Move window up the stack
  Super + Shift + Return  → Promote window to master
  Super + Shift + Space   → Toggle floating
  Super + F               → Toggle fullscreen
  Super + Tab             → Switch between the last two tags

 SIZE AND LAYOUT
  Super + H               → Shrink master area
  Super + L               → Grow master area
  Super + Shift + H       → Increase relative size (cfact)
  Super + Shift + L       → Decrease relative size (cfact)
  Super + I               → Increase number of masters
  Super + D               → Decrease number of masters
  Super + Shift + T       → Tile layout (default)
  Super + Shift + F       → Monocle layout
  Super + Ctrl + Space    → Switch between tile and monocle

 GAPS
  Super + Ctrl + T        → Toggle gaps
  Super + Ctrl + I        → Increase all gaps
  Super + Ctrl + D        → Decrease all gaps
  Super + Ctrl + Shift + D → Reset gaps

 TAGS (WORKSPACES)
  Super + 1..6            → Go to tag 1-6
  Super + 0               → View all tags
  Super + Left            → Previous tag
  Super + Right           → Next tag
  Super + Shift + 1..6    → Move window to tag 1-6
  Super + Ctrl + 1..6     → Toggle tag view

 BORDER
  Super + Shift + -       → Decrease border
  Super + Shift + P       → Increase border
  Super + Shift + W       → Reset border

 BAR
  Super + B               → Toggle bar
  Super + Ctrl + W        → Toggle tab mode

 SCREENSHOTS
  Super + U               → Capture an area (clipboard)
  Super + Ctrl + U        → Capture the whole screen (clipboard)

 SYSTEM
  Super + Shift + R       → Restart chadwm
  Super + Shift + Q       → Quit chadwm
  Super + S               → This shortcut list
  Super, Super (2 taps)   → Open/close the menu of the first bar button
  Super + T               → System monitor: j/k move, h/l sort, Tab switch tab, / search, q close
  Super + Shift + B       → Bluetooth: j/k move, Enter connect, Tab switch tab, x forget, p on/off, q close
  Super + Backspace       → Power menu (lock/shut down/reboot/suspend/log out)
"

echo "$keybindings" | sed 1d | rofi -dmenu \
    -p "chadwm shortcuts" \
    -i \
    -no-custom \
    -theme-str 'window {width: 860px;} listview {lines: 22; columns: 1; spacing: 0px;} element {padding: 2px 10px;}'
