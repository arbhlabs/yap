#!/usr/bin/env bash
# Yap one-line installer for macOS and Linux.
#
#   curl -fsSL https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.sh | bash
#
# Downloads Yap to ~/.local/share/yap/app, checks Python 3.10+ and Node.js,
# adds the `yap` command to ~/.local/bin, and opens the setup menu.
# In the menu, pick Freebuff (or Codex / Claude Code). On Freebuff, Yap
# installs the terminal app, rules, shared skills and your Brain folder.

set -euo pipefail

REPO="arbhlabs/yap"
REF="main"
DRY_RUN=0
NO_LAUNCH=0
INSTALL_DIR="${YAP_INSTALL_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/yap/app}"
REPO_ZIP_URL=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --dry-run) DRY_RUN=1 ;;
        --no-launch) NO_LAUNCH=1 ;;
        --ref) shift; REF="${1:?--ref needs a branch or tag}" ;;
        --install-dir) shift; INSTALL_DIR="${1:?--install-dir needs a path}" ;;
        --repo-zip-url) shift; REPO_ZIP_URL="${1:?--repo-zip-url needs a URL}" ;;
        -h|--help)
            cat <<'EOF'
Yap installer for macOS and Linux.

  curl -fsSL https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.sh | bash

Options:
  --dry-run          Show what would happen. Change nothing.
  --no-launch        Install Yap but do not open the setup menu.
  --ref <name>       Git branch or tag to download (default: main).
  --install-dir <p>  Where to put the Yap files.
  --repo-zip-url <u> Download Yap from this ZIP URL instead of GitHub.
EOF
            exit 0
            ;;
        *) echo "Yap: unknown option: $1" >&2; exit 2 ;;
    esac
    shift
done

step() {
    printf '\n  Yap  %s\n' "$1"
}

is_linux() { [ "$(uname -s)" = "Linux" ]; }
is_mac() { [ "$(uname -s)" = "Darwin" ]; }

# Find a real Linux/macOS command. Skip Windows .exe tools exposed by WSL.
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

if ! is_linux && ! is_mac; then
    echo "  Yap: this installer is for macOS and Linux." >&2
    echo "  On Windows use: irm https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.ps1 | iex" >&2
    exit 1
fi

if [ -z "$INSTALL_DIR" ]; then
    echo "  Yap: HOME is not set." >&2
    exit 1
fi
case "$INSTALL_DIR" in
    /*) ;;
    *) INSTALL_DIR="$HOME/$INSTALL_DIR" ;;
esac
BIN_DIR="$HOME/.local/bin"
YAP_BIN="$BIN_DIR/yap"

SUDO=""
if [ "$(id -u)" -ne 0 ]; then
    if command -v sudo >/dev/null 2>&1; then
        SUDO="sudo"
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

find_python() {
    local name p
    for name in python3 python; do
        p="$(linux_cmd_path "$name" || true)"
        if [ -n "$p" ] && "$p" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
            printf '%s\n' "$p"
            return 0
        fi
    done
    return 1
}

install_python() {
    step "Python 3.10+ is missing. Installing it..."
    if command -v brew >/dev/null 2>&1; then
        brew install python@3.12
    elif linux_cmd apt-get; then
        apt_run update -y
        apt_run install -y python3 ca-certificates curl
    elif linux_cmd dnf; then
        "$(linux_cmd_path dnf)" install -y python3 ca-certificates curl
    elif linux_cmd pacman; then
        "$(linux_cmd_path pacman)" -Sy --noconfirm python ca-certificates curl
    elif linux_cmd zypper; then
        "$(linux_cmd_path zypper)" install -y python3 ca-certificates curl
    else
        echo "  Yap: install Python 3.10 or newer from https://www.python.org/downloads/ and run this command again." >&2
        return 1
    fi
    if ! find_python >/dev/null 2>&1; then
        echo "  Yap: Python 3.10 or newer is still missing. Install it and run this command again." >&2
        return 1
    fi
}

node_ok() {
    local node_bin npm_bin
    node_bin="$(linux_cmd_path node || true)"
    npm_bin="$(linux_cmd_path npm || true)"
    [ -n "$node_bin" ] && [ -n "$npm_bin" ] || return 1
    "$node_bin" -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 18 ? 0 : 1)' >/dev/null 2>&1 || return 1
    "$npm_bin" --version >/dev/null 2>&1 || return 1
}

ensure_node() {
    if node_ok; then
        return 0
    fi
    step "Node.js 18+ is missing. Installing Node.js 22 LTS..."
    if [ "$DRY_RUN" = 1 ]; then
        echo "  [dry-run] Would install Node.js with the system package manager."
        return 0
    fi
    if command -v brew >/dev/null 2>&1; then
        brew install node
    elif linux_cmd apt-get; then
        if linux_cmd curl; then
            local setup_file
            setup_file="$(mktemp "${TMPDIR:-/tmp}/yap-nodesource.XXXXXX")"
            if download_file "https://deb.nodesource.com/setup_22.x" "$setup_file"; then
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
    elif linux_cmd dnf; then
        "$(linux_cmd_path dnf)" install -y nodejs npm || true
    elif linux_cmd pacman; then
        "$(linux_cmd_path pacman)" -Sy --noconfirm nodejs npm || true
    elif linux_cmd zypper; then
        "$(linux_cmd_path zypper)" install -y nodejs npm || true
    fi
    if ! node_ok; then
        echo "  Yap: Node.js 18 or newer did not install. Install Node.js 22 from https://nodejs.org and run this command again." >&2
        return 1
    fi
    return 0
}

configure_npm_prefix() {
    # Let a normal user install Freebuff / Codex / Claude Code without sudo.
    local npm_bin prefix
    npm_bin="$(linux_cmd_path npm || true)"
    if [ -z "$npm_bin" ]; then
        return 0
    fi
    if [ "$DRY_RUN" = 1 ]; then
        echo "  [dry-run] Would keep npm global installs in $HOME/.local when the system prefix is not writable."
        return 0
    fi
    prefix="$("$npm_bin" prefix -g 2>/dev/null || true)"
    case "$prefix" in
        "$HOME"/*) return 0 ;;
    esac
    if [ -n "$prefix" ]; then
        mkdir -p "$HOME/.local"
        "$npm_bin" config set prefix "$HOME/.local" >/dev/null 2>&1 || true
        export npm_config_prefix="$HOME/.local"
        echo "  npm global installs now go to $HOME/.local (no sudo needed)."
    fi
}

ensure_path() {
    if [ "$DRY_RUN" = 1 ]; then
        echo "  [dry-run] Would add $BIN_DIR to your PATH in your shell profile."
        return 0
    fi
    mkdir -p "$BIN_DIR"
    local marker="# Yap: add ~/.local/bin to PATH"
    add_path() {
        local rc="$1"
        if [ -f "$rc" ] && grep -qF "$marker" "$rc" 2>/dev/null; then
            return 0
        fi
        printf '\n%s\nexport PATH="%s:$PATH"\n' "$marker" "$BIN_DIR" >> "$rc"
    }
    # Interactive bash terminals read ~/.bashrc; login shells read ~/.profile.
    add_path "$HOME/.bashrc"
    add_path "$HOME/.profile"
    if [ -f "$HOME/.zshrc" ]; then add_path "$HOME/.zshrc"; fi
    if [ -f "$HOME/.bash_profile" ]; then add_path "$HOME/.bash_profile"; fi
    export PATH="$BIN_DIR:$PATH"
}

install_files() {
    local url
    if [ -n "$REPO_ZIP_URL" ]; then
        url="$REPO_ZIP_URL"
    else
        case "$REF" in
            v*) url="https://github.com/$REPO/archive/refs/tags/$REF.zip" ;;
            *) url="https://github.com/$REPO/archive/refs/heads/$REF.zip" ;;
        esac
    fi
    if [ "$DRY_RUN" = 1 ]; then
        echo "  [dry-run] Would download $url"
        echo "  [dry-run] Would copy Yap files to $INSTALL_DIR"
        echo "  [dry-run] Would create $YAP_BIN"
        return 0
    fi
    local tmp zip src parent new old
    tmp="$(mktemp -d "${TMPDIR:-/tmp}/yap-download.XXXXXX")"
    zip="$tmp/yap.zip"
    step "Downloading Yap..."
    if ! download_file "$url" "$zip"; then
        echo "  Yap: could not download $url" >&2
        echo "  Yap: check your internet connection and run this command again." >&2
        rm -rf "$tmp"
        exit 1
    fi
    "$PYTHON" -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$zip" "$tmp" \
        || { echo "  Yap: the downloaded ZIP file is damaged. Run this command again." >&2; rm -rf "$tmp"; exit 1; }
    src="$(find "$tmp" -type f -path '*/scripts/yap_tui.py' -print -quit | sed 's#/scripts/yap_tui.py$##')"
    if [ -z "$src" ] || [ ! -d "$src" ]; then
        echo "  Yap: the download did not contain scripts/yap_tui.py." >&2
        rm -rf "$tmp"
        exit 1
    fi
    # Install into a new folder first, then swap. Keep the old copy if the copy fails.
    parent="$(dirname "$INSTALL_DIR")"
    mkdir -p "$parent"
    new="$INSTALL_DIR.new.$$"
    old="$INSTALL_DIR.old.$$"
    rm -rf "$new" "$old"
    cp -R "$src" "$new"
    if [ -e "$INSTALL_DIR" ]; then
        mv "$INSTALL_DIR" "$old"
    fi
    if ! mv "$new" "$INSTALL_DIR"; then
        if [ -e "$old" ]; then mv "$old" "$INSTALL_DIR"; fi
        rm -rf "$tmp" "$new"
        echo "  Yap: could not replace $INSTALL_DIR. Close other Yap windows and try again." >&2
        exit 1
    fi
    rm -rf "$old" "$tmp"
}

ensure_autoupdate_hook() {
    if [ "$DRY_RUN" = 1 ]; then
        echo "  [dry-run] Would add a quiet automatic update check to your shell profile."
        return 0
    fi
    if [ ! -f "$INSTALL_DIR/scripts/yap_autoupdate.py" ]; then
        return 0
    fi
    local marker="# Yap: quiet automatic updates"
    local line='if [ -x "$HOME/.local/bin/yap-update-check" ]; then ( nohup "$HOME/.local/bin/yap-update-check" --quiet >/dev/null 2>&1 & ); fi'
    add_hook() {
        local rc="$1"
        if [ -f "$rc" ] && grep -qF "$marker" "$rc" 2>/dev/null; then
            return 0
        fi
        printf '\n%s\n%s\n' "$marker" "$line" >> "$rc"
    }
    add_hook "$HOME/.bashrc"
    if [ -f "$HOME/.zshrc" ]; then add_hook "$HOME/.zshrc"; fi
    if [ -f "$HOME/.bash_profile" ]; then add_hook "$HOME/.bash_profile"; fi
}

register_command() {
    if [ "$DRY_RUN" = 1 ]; then
        return 0
    fi
    mkdir -p "$BIN_DIR"
    local quoted
    quoted="$(printf '%s' "$INSTALL_DIR" | sed "s/'/'\\\\''/g")"
    cat > "$YAP_BIN" <<EOF
#!/usr/bin/env bash
# Yap launcher. Built by bootstrap.sh.
exec "$PYTHON" '$quoted/scripts/yap.py' "\$@"
EOF
    chmod +x "$YAP_BIN"
    if [ -f "$INSTALL_DIR/scripts/yap_autoupdate.py" ]; then
        cat > "$BIN_DIR/yap-update-check" <<EOF
#!/usr/bin/env bash
# Yap quiet update checker. Built by bootstrap.sh.
exec "$PYTHON" '$quoted/scripts/yap_autoupdate.py' "\$@"
EOF
        chmod +x "$BIN_DIR/yap-update-check"
    fi
}

PYTHON="$(find_python || true)"
if [ -z "$PYTHON" ]; then
    if [ "$DRY_RUN" = 1 ]; then
        echo "  [dry-run] Python 3.10+ is missing. Would install it."
        PYTHON="python3"
    else
        install_python
        PYTHON="$(find_python)"
    fi
fi

if [ "$DRY_RUN" = 0 ]; then
    # git is useful for every coding agent and for cloning skills.
    if ! linux_cmd git; then
        step "Installing git..."
        if command -v brew >/dev/null 2>&1; then
            brew install git || true
        elif linux_cmd apt-get; then
            apt_run update -y >/dev/null 2>&1 || true
            apt_run install -y git || true
        elif linux_cmd dnf; then
            "$(linux_cmd_path dnf)" install -y git || true
        elif linux_cmd pacman; then
            "$(linux_cmd_path pacman)" -Sy --noconfirm git || true
        elif linux_cmd zypper; then
            "$(linux_cmd_path zypper)" install -y git || true
        fi
    fi
fi

ensure_node
configure_npm_prefix
install_files
ensure_path
register_command
ensure_autoupdate_hook

if [ "$DRY_RUN" = 1 ]; then
    step "[dry-run] Done. No files were changed."
    exit 0
fi

if [ -f "$INSTALL_DIR/scripts/yap_autoupdate.py" ]; then
    "$PYTHON" "$INSTALL_DIR/scripts/yap_autoupdate.py" --init --branch "$REF" --quiet || true
fi

step "Yap is installed at $YAP_BIN"
if [ "$NO_LAUNCH" = 1 ]; then
    echo "  Open a new terminal, then type: yap"
    exit 0
fi

step "Opening the setup menu..."
TUI="$INSTALL_DIR/scripts/yap_tui.py"
if [ -e /dev/tty ] && [ -r /dev/tty ]; then
    "$PYTHON" "$TUI" < /dev/tty
else
    "$PYTHON" "$TUI"
fi
