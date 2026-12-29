# dadwm

A complete X11 desktop built around a window manager: bar, side menu, notifications, system monitor, Bluetooth and lock screen, all sharing the same look and usable from the keyboard.

![Desktop with the bar and the wallpaper](screenshots/desktop.png)

This is my fork of [chadwm](https://github.com/siduck/chadwm), which is itself a patched [dwm](https://dwm.suckless.org/) 6.5. I built it for my own daily use, on my own machine (Ubuntu 24.04, AMD CPU and GPU, us/br keyboard), and to show off to my friends.

![Demo: terminals side by side, tabs, workspaces, launcher, side menu, notifications, system monitor, shortcut list and power menu](screenshots/demo.gif)

The same demo as a [sharper video](screenshots/demo.mp4) (MP4, 49 seconds).

**On this page:** [Features](#features) · [What it uses](#what-it-uses) · [Installation](#installation) · [Shortcuts](#shortcuts) · [Customization](#customization) · [Credits](#credits)

## Features

### Windows and bar

- Six workspaces, each with the icon and color of what it is for: browser, terminal, Docker, code, Discord and Obsidian.
- Two layouts: side by side (tile) and one window at a time with tabs (monocle). The icon in the bar switches between them.
- Rounded corners on every window and a blue border on the focused one.
- The bar shows the current window, the icons of apps running in the background, CPU load, memory, the date and the time. Hovering over the time shows how many notifications are stored.
- Panels open in front of everything, on any workspace, and close when you click outside.

### Side menu

<img src="screenshots/menu.png" alt="Side menu with weather, volume, Pomodoro and system usage" width="300" align="right">

Opens and closes by tapping `Super` on its own, or opens with the first button in the bar.

- **Weather** for the chosen city: temperature, conditions, chance of rain, wind, and the day's low and high.
- **Volume** for sound and microphone.
- **Pomodoro** from 1 to 60 minutes, which keeps counting with the menu closed and holds notifications while it runs.
- **System usage:** disk, CPU, memory, temperature and uptime.
- **Buttons**, in order: silence notifications, system monitor, Bluetooth and power menu.

<br clear="right">

### Notification center

![Notification list open next to the desktop](screenshots/notifications.png)

A custom service that replaces dunst. Popups go away on their own but stay in the list, which opens by clicking the date and time in the bar. Clicking a notification takes you to the app's window, even on another workspace.

While the Pomodoro is running, or when notifications are silenced with the bell in the menu, nothing shows up on screen: they go straight to the list, and a message at the end says how many arrived. The list keeps up to 100 and is lost when you log out.

<details>
<summary>Notification controls</summary>

| Action | What it does |
|---|---|
| Left click, on the popup or in the list | Go to the app's window |
| Right click, on the popup or in the list | Delete the notification |
| `Clear all` | Delete all of them |
| `q`, `Esc`, click outside or on the bar again | Close the list |

</details>

### System monitor

![System monitor on the Resources tab](screenshots/system-monitor.png)

Opens with `Super + T`. One tab lists the processes, with search and sorting, and the other has CPU, memory and network graphs, plus disk usage. The graphs are recorded in the background, so they open already filled in. Navigation is vim-style, and the End process button closes the selected process right away, without asking. A process that ignores the request is killed after 2 seconds.

<details>
<summary>System monitor keys</summary>

| Key | Action |
|---|---|
| `j` / `k` | Move in the list |
| `h` / `l` | Change the sort column |
| `Tab` | Switch between Processes and Resources |
| `g` / `G` | Top / bottom |
| `Ctrl + D` / `Ctrl + U` | Half a page down / up |
| `/` | Search by name or PID |
| `x` or the End process button | End the selected process |
| `q` or `Esc` | Close (clicking outside also closes it) |

</details>

### Bluetooth

![Bluetooth panel with a paired headset](screenshots/bluetooth.png)

Opens with `Super + Shift + B`. The Devices tab shows paired devices, with the battery level when the device reports it; Nearby looks for new ones.

<details>
<summary>Bluetooth keys</summary>

| Key | Action |
|---|---|
| `j` / `k` | Move in the list |
| `Enter` | Connect / disconnect; on the Nearby tab, pair |
| `Tab` | Switch between Devices and Nearby |
| `x` | Forget the device (asks for confirmation) |
| `p` | Turn Bluetooth on / off |
| `q` or `Esc` | Close |

</details>

### App launcher and power menu

| `Super + Space` | `Super + Backspace` |
|:---:|:---:|
| <img src="screenshots/launcher.png" alt="App launcher" width="480"> | <img src="screenshots/power-menu.png" alt="Power menu" width="280"> |

### Lock screen

![Blurred wallpaper with a password field in the center](screenshots/lock-screen.png)

The current wallpaper, blurred, and nothing but a password field, in the style of hyprlock. The locking itself is done by xsecurelock. It is in the power menu, under *Lock screen*.

### Recompile without logging out

`recompile-wm` builds, installs and restarts the window manager with your windows still open. If the build fails, nothing is installed.

## What it uses

| Part | Made with |
|---|---|
| Window manager and bar | C, Xlib and Xft, on top of [dwm](https://dwm.suckless.org/) 6.5 / [chadwm](https://github.com/siduck/chadwm); Imlib2 for window icons |
| Bar text | shell (`scripts/bar.sh`) |
| Side menu | [eww](https://github.com/elkowar/eww) |
| Notifications | Python with GTK 3 and D-Bus |
| System monitor | Python with curses and psutil, in an [Alacritty](https://alacritty.org) window |
| Bluetooth | Python with curses and [BlueZ](https://github.com/bluez/bluez), over D-Bus |
| Launcher, power menu and shortcut list | [rofi](https://github.com/davatorium/rofi) |
| Lock screen | [xsecurelock](https://github.com/google/xsecurelock), with the password field in Python and the background made by ImageMagick |
| Compositing and rounded corners | [picom](https://github.com/yshui/picom) |
| Weather | [Open-Meteo](https://open-meteo.com), no account or key needed |
| Screenshots and wallpaper | [flameshot](https://flameshot.org) and [feh](https://feh.finalrewind.org) |
| Theme and font | tundra and [JetBrainsMono Nerd Font](https://www.nerdfonts.com) |

## Installation

On Ubuntu/Debian, as your normal user (the script asks for the `sudo` password):

```sh
sudo apt install git
git clone https://github.com/Mateusbrbza/dadwm.git ~/.config/dadwm
~/.config/dadwm/install.sh
```

Then log out and pick `dadwm` on the login screen (on Ubuntu, the gear icon). On a system without a graphical login, the script offers to start it right away.

The script installs the packages, the fonts and [eww](https://elkowar.github.io/eww/) (compiled, which takes a few minutes), copies the eww and rofi settings, applies the tundra theme to GTK apps, builds dadwm and creates the login screen entry. It asks before replacing your eww, rofi or GTK settings, and keeps a backup. It can be run again at any time, and `-y` skips the questions.

Optional: `dunst` (takes over notifications if the custom service cannot run).

<details>
<summary>Manual installation, or other distributions</summary>

1. Install the packages listed at the top of [`install.sh`](install.sh), or their equivalents.
2. Install [eww](https://elkowar.github.io/eww/) 0.6.0 (it must be in your `PATH`) and the [JetBrainsMono Nerd Font](https://www.nerdfonts.com/font-downloads).
3. Clone the repository. The folder, or a link to it, must be `~/.config/dadwm`.
4. Copy the settings and the font with the Obsidian icon. If you already have those folders, back them up first.

   ```sh
   cd ~/.config/dadwm
   cp -r eww ~/.config/eww
   mkdir -p ~/.config/rofi && cp rofi/config.rasi ~/.config/rofi/
   mkdir -p ~/.local/share/fonts && cp fonts/dadwm-icons.ttf ~/.local/share/fonts/ && fc-cache
   ```

5. Build and install: `make -C dadwm && sudo make -C dadwm install`
6. Create the command that rebuilds dadwm:

   ```sh
   mkdir -p ~/.local/bin && ln -s ~/.config/dadwm/scripts/recompile.sh ~/.local/bin/recompile-wm
   ```

7. Optional: apply the tundra theme to GTK apps with `./scripts/gtk-theme.sh`
8. Create `/usr/share/xsessions/dadwm.desktop`, replacing `USER` with your user name:

   ```ini
   [Desktop Entry]
   Name=dadwm
   Comment=dwm made beautiful
   Exec=/home/USER/.config/dadwm/scripts/run.sh
   Type=Application
   ```

</details>

**From a terminal:** `startx ~/.config/dadwm/scripts/run.sh`

`run.sh` also starts the wallpaper, picom, notifications, flameshot, the bar, the system monitor's history and eww.

## Shortcuts

`Super` is the Windows/Command key. **`Super + S` shows the full list** at any time. The main ones:

| Shortcut | Action |
|---|---|
| `Super` | Open/close the side menu |
| `Super + Space` | Launch apps (rofi) |
| `Super + Return` | Terminal (alacritty) |
| `Super + T` | System monitor |
| `Super + Shift + B` | Bluetooth |
| `Super + Backspace` | Power menu: lock, shut down, reboot, suspend, log out |
| `Super + Shift + Backspace` | Switch between us/br keyboard |
| `Super + U` / `Super + Ctrl + U` | Capture an area / the whole screen |
| `Super + Q` | Close window |
| `Super + J` / `K` | Focus next / previous |
| `Super + Shift + J` / `K` | Move the window in the stack |
| `Super + H` / `L` | Shrink / grow the main area |
| `Super + F` | Fullscreen |
| `Super + Shift + Space` | Floating window |
| `Super + E` / `Super + Shift + E` | Hide / restore window |
| `Super + 1..6` | Go to workspace |
| `Super + Shift + 1..6` | Move the window to a workspace |
| `Super + Shift + T` / `Super + Shift + F` | Tile / monocle layout |
| `Super + Ctrl + Space` or click the layout icon | Switch between the two |
| `Super + Shift + R` | Restart dadwm |
| `Super + Shift + Q` | Quit |

## GTK apps

`scripts/gtk-theme.sh` gives apps such as Files and the GNOME system monitor the same look as the rest: dark mode, tundra colors, [Papirus](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme) icons with indigo folders and the [Bibata](https://github.com/ful1e5/Bibata_Cursor) cursor. GTK3 apps use [adw-gtk3](https://github.com/lassekongo83/adw-gtk3), downloaded by the script. It also applies to other desktops you use, such as Ubuntu's.

To undo it, run `restore.sh`, from the backup in `~/.local/share/dadwm`. Snap and Flatpak apps may only follow the dark mode.

## Customization

Shortcuts, window rules, workspaces and appearance are in `dadwm/config.def.h`. After editing it, run:

```sh
recompile-wm
```

Always edit `config.def.h`: `config.h` is generated from it and deleted on every build.

| What | Where |
|---|---|
| How long `Super` can be held to count as a tap | `tapms` in `dadwm/config.def.h` (`0` disables it) |
| Startup programs, wallpaper | `scripts/run.sh` |
| Bar | `scripts/bar.sh` |
| Lock screen | `scripts/auth_pill.py` (password field) and `scripts/lock-bg.sh` (background) |
| Notifications: size, time on screen, colors | constants and `CSS` in `scripts/notifications.py` |
| Rounded corners | `corner-radius` in `picom/picom.conf` |
| GTK apps: colors, fonts, icons and cursor | `gtk/` and `scripts/gtk-theme.sh`, then run the script again (the cursor is also in `scripts/run.sh`) |
| Side menu | `~/.config/eww` |
| Weather city | `CITY`, `LATITUDE` and `LONGITUDE` in `~/.config/eww/scripts/weather` |

To change the theme, create yours based on tundra and change the name in:

- `dadwm/config.def.h`: `#include "themes/tundra.h"`
- `scripts/bar.sh`: `bar_themes/tundra`
- `~/.config/eww/eww.scss`: `scss/themes/tundra.scss`
- `scripts/panel.py`: the colors in `PALETTE` (system monitor and Bluetooth)
- `rofi/themes/tundra.rasi`: the colors at the top of the file
- `gtk/gtk.css`: the colors of GTK apps

## What is specific to my machine

- **Temperature in the menu:** reads the `k10temp-pci-00c3` sensor, found on AMD CPUs. Change it in `var.yuck`.
- **Updates:** the side menu counts packages with `checkupdates`, from Arch, so it shows 0 on Ubuntu.
- **Keyboard:** `run.sh` sets the `us,br` layouts.
- **picom:** uses the `glx` backend. If you have video issues, remove the `backend` line from `picom.conf`.

## Credits

- [siduck/chadwm](https://github.com/siduck/chadwm), the original project, and [eProTaLT83](https://www.reddit.com/user/eProTaLT83), author of several of the patches
- [dwm](https://dwm.suckless.org/), by suckless
- [eww](https://github.com/elkowar/eww), by elkowar
- [rofi-power-menu](https://github.com/jluttine/rofi-power-menu), used in the power menu
- [Open-Meteo](https://open-meteo.com), the source of the weather forecast
- [Simple Icons](https://simpleicons.org) (CC0), the source of the Obsidian logo outline
- [fet.sh](https://github.com/6gk/fet.sh), used in the eww fetch script

MIT/X Consortium license, the same as dwm. See [LICENSE](LICENSE).
