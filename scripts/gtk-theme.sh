#!/bin/bash
# Applies the tundra theme to GTK apps: colors, icons, cursor and dark mode.
# Usage: ./scripts/gtk-theme.sh    (install.sh also runs it)
#
# What it replaces is saved in ~/.local/share/dadwm/gtk-backup-DATE, with a
# restore.sh that puts everything back.

set -euo pipefail

ADW_URL=https://github.com/lassekongo83/adw-gtk3/releases/download/v5.3/adw-gtk3v5.3.tar.xz # newer ones need a newer GTK4 than Ubuntu 24.04 has
ADW_SHA256=2e6e87935bef30936e40d07c7af4fd20754e77917be224f61c4346867196bef0
FOLDER_COLOR=indigo # any color of the Papirus folders

src="$(dirname "$(readlink -f "$0")")/../gtk"
config="${XDG_CONFIG_HOME:-$HOME/.config}"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
schema=org.gnome.desktop.interface

files=(
  "gtk.css $config/gtk-4.0/gtk.css"
  "settings.ini $config/gtk-4.0/settings.ini"
  "gtk.css $config/gtk-3.0/gtk.css"
  "settings.ini $config/gtk-3.0/settings.ini"
  "dadwm-portals.conf $config/xdg-desktop-portal/dadwm-portals.conf"
)
settings=(
  "color-scheme prefer-dark"
  "gtk-theme adw-gtk3-dark"
  "icon-theme Tundra"
  "cursor-theme Bibata-Modern-Ice"
  "cursor-size 24"
)

# adw-gtk3: a GTK3 theme that takes its colors from gtk.css, like libadwaita does
install_adw() {
  [ -d "$data/themes/adw-gtk3-dark" ] && return
  local tmp
  tmp=$(mktemp -d)
  # shellcheck disable=SC2064
  trap "rm -rf '$tmp'" EXIT
  curl -fsSL --retry 3 -o "$tmp/adw.tar.xz" "$ADW_URL"
  echo "$ADW_SHA256  $tmp/adw.tar.xz" | sha256sum --check --quiet
  mkdir -p "$data/themes"
  tar -xJf "$tmp/adw.tar.xz" -C "$data/themes"
}

# Tundra icons: Papirus-Dark with the folders in another color. They are links,
# in the home folder, so the system's Papirus is not changed.
make_icons() {
  local papirus=/usr/share/icons/Papirus-Dark dir="$data/icons/Tundra" size dirs="" current f name target
  if [ ! -d $papirus ]; then
    echo "Papirus icons not found: sudo apt install papirus-icon-theme" >&2
    return 1
  fi
  rm -rf "$dir"
  for size in 16 22 24 32 48 64; do
    mkdir -p "$dir/${size}x$size/places"
    dirs+="${size}x$size/places,"
    current=$(basename "$(readlink -f $papirus/${size}x$size/places/folder.svg)" .svg)
    current=${current#folder-}
    # folder.svg, user-home.svg, inode-directory.svg... are links to a color
    for f in "$papirus/${size}x$size"/places/*.svg; do
      [ -L "$f" ] || continue
      name=$(basename "$f")
      target=$(readlink -f "$f")
      case "$name" in *-"$current"*) continue ;; esac
      case "$(basename "$target")" in folder-"$current"* | user-"$current"*) ;; *) continue ;; esac
      target="$(dirname "$target")/$(basename "$target" | sed "s/-$current/-$FOLDER_COLOR/")"
      [ ! -f "$target" ] || ln -s "$target" "$dir/${size}x$size/places/$name"
    done
  done
  {
    printf '[Icon Theme]\nName=Tundra\nInherits=Papirus-Dark\nDirectories=%s\n' "${dirs%,}"
    for size in 16 22 24 32 48; do
      printf '\n[%sx%s/places]\nSize=%s\nContext=Places\nType=Fixed\n' $size $size $size
    done
    printf '\n[64x64/places]\nSize=64\nMinSize=64\nMaxSize=256\nContext=Places\nType=Scalable\n'
  } >"$dir/index.theme"
}

backup() {
  local dir entry dst key n=0
  dir="$data/dadwm/gtk-backup-$(date +%Y%m%d-%H%M%S)"
  mkdir -p "$dir"
  echo '#!/bin/sh' >"$dir/restore.sh"
  for entry in "${files[@]}"; do
    dst=${entry#* } n=$((n + 1))
    if [ -e "$dst" ]; then
      cp -L "$dst" "$dir/$n"
      echo "cp '$dir/$n' '$dst'" >>"$dir/restore.sh"
    else
      echo "rm -f '$dst'" >>"$dir/restore.sh"
    fi
  done
  for entry in "${settings[@]}"; do
    key=${entry%% *}
    echo "gsettings set $schema $key \"$(gsettings get $schema "$key")\"" >>"$dir/restore.sh"
  done
  chmod +x "$dir/restore.sh"
  echo "backup: $dir (restore.sh undoes everything)"
}

applied() {
  local entry
  for entry in "${files[@]}"; do cmp -s "$src/${entry%% *}" "${entry#* }" || return 1; done
  for entry in "${settings[@]}"; do
    [ "$(gsettings get $schema "${entry%% *}" | tr -d "'")" = "${entry#* }" ] || return 1
  done
}

install_adw
make_icons
if applied; then
  echo "the tundra theme is already applied"
  exit
fi
backup
for entry in "${files[@]}"; do
  mkdir -p "$(dirname "${entry#* }")"
  cp "$src/${entry%% *}" "${entry#* }"
done
for entry in "${settings[@]}"; do gsettings set $schema "${entry%% *}" "${entry#* }"; done

[ -d /usr/share/icons/Bibata-Modern-Ice ] || [ -d "$data/icons/Bibata-Modern-Ice" ] ||
  echo "the cursor is missing: sudo apt install bibata-cursor-theme"
echo "tundra theme applied; log out and back in to see it everywhere"
