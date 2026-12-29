#!/bin/bash
# Installs dadwm and everything it uses, on Ubuntu/Debian.
# Usage: ./install.sh [-y]     -y does not ask anything
#
# It can be run again: what is already installed is skipped, and settings that
# would be replaced are backed up first.

set -euo pipefail

EWW_COMMIT=fddb4a09b107237819e661151e007b99b5cab36d # 0.6.0; the v0.6.0 tag is older
FONT_URL=https://github.com/ryanoasis/nerd-fonts/releases/latest/download/JetBrainsMono.tar.xz

PACKAGES=(
  # build
  build-essential libx11-dev libxft-dev libxi-dev libxinerama-dev libxrender-dev
  libfontconfig-dev libimlib2-dev
  # X server and session
  xserver-xorg xinit dbus-x11 x11-xserver-utils x11-xkb-utils x11-utils
  # runtime
  dash alacritty rofi picom feh flameshot bluez lm-sensors python3-psutil
  pulseaudio-utils sound-theme-freedesktop libnotify-bin libglib2.0-bin psmisc procps curl xsecurelock imagemagick
  python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-3.0
  # GTK theme
  papirus-icon-theme bibata-cursor-theme xdg-desktop-portal-gtk dbus-bin dconf-gsettings-backend
  gsettings-desktop-schemas
  # used by this script
  git ca-certificates fontconfig xz-utils
)
EWW_PACKAGES=(libgtk-3-dev libdbusmenu-gtk3-dev)

repo=$(dirname "$(readlink -f "$0")")
config="$HOME/.config"
yes=false

step() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
info() { printf '    %s\n' "$*"; }
die() { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }

confirm() { # the default answer is yes
  $yes && return
  local answer
  read -rp "    $1 [Y/n] " answer || die "no answer; use -y to run without questions"
  [[ ! $answer =~ ^[Nn] ]]
}

# copy_config SOURCE DESTINATION: asks before replacing, and keeps a backup
copy_config() {
  local src=$1 dst=$2 backup
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    if diff -rq "$src" "$dst" >/dev/null 2>&1; then
      info "$dst is up to date"
      return
    fi
    if ! confirm "$dst already exists and is different. Replace it (keeping a backup)?"; then
      info "kept $dst"
      return
    fi
    backup="$dst.bak-$(date +%Y%m%d-%H%M%S)"
    mv "$dst" "$backup"
    info "backup: $backup"
  fi
  mkdir -p "$(dirname "$dst")"
  cp -r "$src" "$dst"
  info "installed $dst"
}

install_packages() {
  step "Packages (apt)"
  sudo apt-get update
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y "${PACKAGES[@]}"
}

# The scripts and shortcuts look for everything in ~/.config/dadwm.
link_repo() {
  step "Repository folder"
  local target="$config/dadwm"
  if [ "$(readlink -f "$target")" = "$repo" ]; then
    info "$target"
  elif [ -e "$target" ] || [ -L "$target" ]; then
    die "$target already exists and is not this folder ($repo). Move it away and run again."
  else
    mkdir -p "$config"
    ln -s "$repo" "$target"
    info "$target -> $repo"
  fi
}

install_fonts() {
  step "Fonts"
  local dir="$HOME/.local/share/fonts"
  mkdir -p "$dir"
  cp "$repo/fonts/dadwm-icons.ttf" "$dir/"
  if [ -n "$(fc-list 'JetBrainsMono Nerd Font Propo')" ]; then
    info "JetBrainsMono Nerd Font is already installed"
  else
    info "downloading JetBrainsMono Nerd Font"
    curl -fL --retry 3 --progress-bar -o "$tmp/font.tar.xz" "$FONT_URL"
    mkdir -p "$dir/JetBrainsMonoNerdFont"
    tar -xJf "$tmp/font.tar.xz" -C "$dir/JetBrainsMonoNerdFont"
  fi
  fc-cache -f "$dir"
}

# eww is not in apt and has no ready-made binary, so it has to be compiled.
install_eww() {
  step "eww (side menu)"
  if command -v eww >/dev/null; then
    info "already installed: $(eww --version)"
    return
  fi
  info "compiling eww; this takes a few minutes"
  local packages=("${EWW_PACKAGES[@]}")
  command -v rustup >/dev/null || packages+=(rustup)
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y "${packages[@]}"
  git init --quiet "$tmp/eww"
  git -C "$tmp/eww" fetch --quiet --depth 1 https://github.com/elkowar/eww "$EWW_COMMIT"
  git -C "$tmp/eww" -c advice.detachedHead=false checkout --quiet FETCH_HEAD
  # The Rust toolchain goes to the temporary folder, and is deleted with it.
  (
    cd "$tmp/eww"
    export RUSTUP_HOME="$tmp/rustup" CARGO_HOME="$tmp/cargo" CARGO_TARGET_DIR="$tmp/target"
    toolchain=$(sed -n 's/^channel *= *"\(.*\)"/\1/p' rust-toolchain.toml)
    rustup toolchain install "$toolchain" --profile minimal --no-self-update
    # RUSTUP_TOOLCHAIN skips the extra components listed in rust-toolchain.toml
    RUSTUP_TOOLCHAIN=$toolchain cargo build --release --locked --no-default-features --features x11
  )
  sudo install -m 755 "$tmp/target/release/eww" /usr/local/bin/eww
}

install_configs() {
  step "eww and rofi settings"
  copy_config "$repo/eww" "$config/eww"
  copy_config "$repo/rofi/config.rasi" "$config/rofi/config.rasi"
}

install_theme() {
  step "Tundra theme for GTK apps"
  if confirm "Use the tundra colors, icons and cursor in GTK apps (keeping a backup)?"; then
    # without a session bus, as over SSH, gsettings needs a temporary one
    if [ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
      "$repo/scripts/gtk-theme.sh"
    else
      dbus-run-session "$repo/scripts/gtk-theme.sh"
    fi
  fi
}

install_dadwm() {
  step "dadwm"
  # "clean" also deletes config.h, recreated from config.def.h
  make -C "$repo/dadwm" clean
  make -C "$repo/dadwm"
  sudo make -C "$repo/dadwm" install

  mkdir -p "$HOME/.local/bin"
  ln -sfn "$config/dadwm/scripts/recompile.sh" "$HOME/.local/bin/recompile-wm"
}

install_session() {
  step "Login screen entry"
  sudo mkdir -p /usr/share/xsessions
  sudo tee /usr/share/xsessions/dadwm.desktop >/dev/null <<DESKTOP
[Desktop Entry]
Name=dadwm
Comment=dwm made beautiful
Exec=$config/dadwm/scripts/run.sh
Type=Application
DESKTOP
  info "/usr/share/xsessions/dadwm.desktop"
}

finish() {
  step "Done"
  if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && [[ $(tty) == /dev/tty* ]]; then
    if ! $yes && confirm "Start dadwm now?"; then
      rm -rf "$tmp" # exec skips the trap
      exec startx "$config/dadwm/scripts/run.sh"
    fi
    info "To start it: startx ~/.config/dadwm/scripts/run.sh"
  else
    info "Log out and pick \"dadwm\" on the login screen (on Ubuntu, the gear icon)."
  fi
  info "Inside it, Super + S shows all the shortcuts."
}

case "${1:-}" in
  "") ;;
  -y | --yes) yes=true ;;
  -h | --help) sed -n '2,6s/^# \{0,1\}//p' "$0"; exit ;;
  *) die "unknown option: $1 (see --help)" ;;
esac

[ "$(id -u)" -ne 0 ] || die "run it as your normal user, without sudo; it asks for the password when needed"
command -v apt-get >/dev/null || die "this script is for Ubuntu/Debian. On another system, follow the manual steps in README.md."
command -v sudo >/dev/null || die "sudo is needed"

# not /tmp, which can be a small RAM disk
mkdir -p "$HOME/.cache"
tmp=$(mktemp -d "$HOME/.cache/dadwm-install.XXXXXX")
trap 'rm -rf "$tmp"' EXIT

link_repo
install_packages
install_fonts
install_eww
install_configs
install_theme
install_dadwm
install_session
finish
