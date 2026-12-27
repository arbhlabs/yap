#!/usr/bin/env bash
# Yap one-command installer for Ubuntu. No accounts, secrets or room codes.
set -euo pipefail

BRANCH="${YAP_UBUNTU_REF:-ubuntu}"
BASE="${YAP_RAW_BASE:-https://raw.githubusercontent.com/arbhlabs/yap/$BRANCH}"

say() { printf '%s\n' "$*"; }
die() { printf '\nYap: %s\n' "$*" >&2; exit 1; }

# Find a real Linux command. Skip Windows .exe tools exposed by WSL.
linux_cmd_path() {
  local name="$1" dir p oldifs
  oldifs="$IFS"; IFS=:
  for dir in $PATH; do
    [ -n "$dir" ] || dir="."
    p="$dir/$name"
    if [ -f "$p" ] && [ -x "$p" ]; then
      case "$p" in
        /mnt/[a-zA-Z]/*|*.exe|*.EXE|*.cmd|*.CMD|*.bat|*.BAT) continue ;;
      esac
      IFS="$oldifs"; printf '%s\n' "$p"; return 0
    fi
  done
  IFS="$oldifs"; return 1
}
linux_cmd() { linux_cmd_path "$1" >/dev/null 2>&1; }

export PATH="$HOME/.local/bin:$PATH"

SUDO=""
if [ "$(id -u)" -ne 0 ]; then
  if command -v sudo >/dev/null 2>&1; then
    SUDO="sudo"
  else
    die "This installer needs sudo to install missing Ubuntu packages."
  fi
fi

apt_run() {
  if [ -n "$SUDO" ]; then
    "$SUDO" env DEBIAN_FRONTEND=noninteractive apt-get "$@"
  else
    env DEBIAN_FRONTEND=noninteractive apt-get "$@"
  fi
}

download_file() {
  local url="$1" out="$2" curl_bin wget_bin i
  curl_bin="$(linux_cmd_path curl || true)"
  wget_bin="$(linux_cmd_path wget || true)"
  for i in 1 2 3; do
    rm -f "$out"
    if [ -n "$curl_bin" ]; then
      if "$curl_bin" -fL --retry 4 --retry-delay 2 --connect-timeout 15 --max-time 300 -sS "$url" -o "$out" && [ -s "$out" ]; then
        return 0
      fi
    elif [ -n "$wget_bin" ]; then
      if "$wget_bin" -q --tries=4 --timeout=30 -O "$out" "$url" && [ -s "$out" ]; then
        return 0
      fi
    else
      return 1
    fi
    sleep 2
  done
  return 1
}

# 1. Missing system tools: install them with apt-get. Never use sudo npm.
missing=()
linux_cmd python3 || linux_cmd python || missing+=(python3)
linux_cmd curl || missing+=(curl)
linux_cmd git || missing+=(git)
if ! linux_cmd node || ! linux_cmd npm; then
  if linux_cmd node && ! linux_cmd npm; then
    missing+=(npm)
  else
    missing+=(nodejs npm)
  fi
fi
if (( ${#missing[@]} )); then
  missing+=(ca-certificates)
  say "Installing missing Ubuntu tools: ${missing[*]}"
  if [ -n "$SUDO" ]; then
    say "Ubuntu may ask for your password. It is used only for these packages."
  fi
  apt_run -o Acquire::Retries=3 update -y || die "Could not update Ubuntu packages. Check your internet connection and run the command again."
  apt_run install -y "${missing[@]}" || die "Could not install: ${missing[*]}. Run the command again, or install these packages in Ubuntu Software."
fi

python_bin="$(linux_cmd_path python3 || linux_cmd_path python || true)"
[ -n "$python_bin" ] || die "Python 3 is missing. Install python3 and run the command again."
"$python_bin" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
  || die "Yap needs Python 3.10 or newer. This Ubuntu has an older Python. Use Ubuntu 22.04 or newer."

node_ok() {
  local node_bin npm_bin
  node_bin="$(linux_cmd_path node || true)"
  npm_bin="$(linux_cmd_path npm || true)"
  [ -n "$node_bin" ] && [ -n "$npm_bin" ] || return 1
  "$node_bin" -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 18 ? 0 : 1)' >/dev/null 2>&1 || return 1
  "$npm_bin" --version >/dev/null 2>&1 || return 1
}

ensure_node() {
  node_ok && return 0
  say "Installing Node.js 18 or newer..."
  if linux_cmd apt-get; then
    if linux_cmd curl; then
      local setup_file
      setup_file="$(mktemp "${TMPDIR:-/tmp}/yap-nodesource.XXXXXX")"
      if download_file "https://deb.nodesource.com/setup_22.x" "$setup_file"; then
        sed -i 's/\r$//' "$setup_file"
        if [ -n "$SUDO" ]; then
          "$SUDO" -E bash "$setup_file" >/dev/null 2>&1 || true
        else
          bash "$setup_file" >/dev/null 2>&1 || true
        fi
        apt_run install -y nodejs >/dev/null 2>&1 || true
      fi
      rm -f "$setup_file"
    fi
    node_ok || apt_run install -y nodejs npm || true
  fi
  node_ok || die "Could not install Node.js 18 or newer. Install Node.js 22 from https://nodejs.org and run the command again."
}
ensure_node

# 2. Keep npm global installs in the user's home. Never use sudo npm.
npm_bin="$(linux_cmd_path npm)"
npm_prefix="$("$npm_bin" prefix -g 2>/dev/null || true)"
case "$npm_prefix" in
  "$HOME"/*) ;;
  *)
    mkdir -p "$HOME/.local"
    "$npm_bin" config set prefix "$HOME/.local" >/dev/null 2>&1 || true
    npm_prefix="$HOME/.local"
    ;;
esac
export npm_config_prefix="$npm_prefix"
case ":$PATH:" in
  *":$npm_prefix/bin:"*) ;;
  *) export PATH="$npm_prefix/bin:$PATH" ;;
esac
export PATH="$HOME/.local/bin:$PATH"

# 3. Download the complete bootstrap script, then run it. Strip CR from Windows checkouts.
tmp="$(mktemp -d "${TMPDIR:-/tmp}/yap-install.XXXXXX")"
trap 'rm -rf "$tmp"' EXIT
say "Downloading Yap..."
download_file "$BASE/bootstrap.sh" "$tmp/bootstrap.sh" \
  || die "Could not download Yap from GitHub. Check your internet connection and run the command again."
sed -i 's/\r$//' "$tmp/bootstrap.sh"
bash -n "$tmp/bootstrap.sh" || die "The downloaded Yap installer is damaged. Run the command again."
bootstrap_args=(--ref "$BRANCH" --no-launch)
if [ -n "${YAP_REPO_ZIP_URL:-}" ]; then
  bootstrap_args+=(--repo-zip-url "$YAP_REPO_ZIP_URL")
fi
bash "$tmp/bootstrap.sh" "${bootstrap_args[@]}" \
  || die "Yap setup failed. Scroll up for the error, then run the command again."

# 4. Install Freebuff for this user. Keep an existing working installation.
freebuff_ok() {
  linux_cmd freebuff || return 1
  freebuff --version >/dev/null 2>&1
}
if ! freebuff_ok; then
  say "Installing Freebuff for your user..."
  installed=0
  for attempt in 1 2 3; do
    if "$npm_bin" install -g freebuff@0.2.39 --no-fund --no-audit; then
      installed=1
      break
    fi
    say "Freebuff download failed (attempt $attempt of 3). Retrying..."
    sleep 3
  done
  [ "$installed" = 1 ] || die "Freebuff did not install. Check your internet connection and run the command again."
fi
freebuff_out() {
  freebuff --version 2>/dev/null | tr '\r' '\n' | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | tail -n 1 || true
}
freebuff_version=""
for attempt in 1 2 3; do
  freebuff_version="$(freebuff_out)"
  [ -n "$freebuff_version" ] && break
  sleep 2
done
if [ -z "$freebuff_version" ]; then
  say "Freebuff installed but did not start. Reinstalling it once..."
  "$npm_bin" install -g freebuff@0.2.39 --no-fund --no-audit || true
  freebuff_version="$(freebuff_out)"
  [ -n "$freebuff_version" ] || die "Freebuff did not start. Open a terminal and run 'freebuff --version' to see the error."
fi
say "Freebuff $freebuff_version is ready."

# 5. Yap rules, skills and a simple Brain folder.
yap_bin="$HOME/.local/bin/yap"
[ -x "$yap_bin" ] || die "The yap command was not installed at $yap_bin."
"$yap_bin" install --clients freebuff --brain markdown \
  || die "Yap could not prepare its rules and Brain folder. Run the command again."

# 6. A first project folder. Never replace an existing folder.
mkdir -p "$HOME/Projects/first-project"

say ""
say "Yap and Freebuff are installed."
say "Open a new terminal any time and type: yap"
say "Updates install automatically when you open a terminal."
say "Your first project folder: $HOME/Projects/first-project"

if [ -r /dev/tty ] && [ -t 1 ]; then
  printf 'Open VibeLobby in your browser too? [y/N] '
  choice=""
  read -r choice </dev/tty || choice=n
  if [[ "$choice" =~ ^[Yy]$ ]]; then
    "$yap_bin" lobby </dev/tty || say "VibeLobby did not open. You can run 'yap lobby' later."
  fi
  say "Starting Freebuff in $HOME/Projects/first-project"
  say "Follow the Freebuff sign-in prompt. That is the only account step."
  cd "$HOME/Projects/first-project"
  exec freebuff </dev/tty
fi

say "To start Freebuff later, open a terminal and type:"
say "  cd ~/Projects/first-project && freebuff"
say "Optional VibeLobby with a friend: yap lobby"
