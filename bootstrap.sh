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

find_python() {
    for name in python3 python; do
        if command -v "$name" >/dev/null 2>&1; then
            if "$name" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
                command -v "$name"
                return 0
            fi
        fi
    done
    return 1
}

install_python() {
    step "Python 3.10+ is missing. Installing it..."
    if command -v brew >/dev/null 2>&1; then
        brew install python@3.12
    elif command -v apt-get >/dev/null 2>&1; then
        $SUDO env DEBIAN_FRONTEND=noninteractive apt-get update -y
        $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y python3 ca-certificates curl
    elif command -v dnf >/dev/null 2>&1; then
        $SUDO dnf install -y python3 ca-certificates curl
    elif command -v pacman >/dev/null 2>&1; then
        $SUDO pacman -Sy --noconfirm python ca-certificates curl
    elif command -v zypper >/dev/null 2>&1; then
        $SUDO zypper install -y python3 ca-certificates curl
    else
        echo "  Yap: install Python 3.10 or newer from https://www.python.org/downloads/ and run this command again." >&2
        return 1
    fi
    if ! find_python >/dev/null 2>&1; then
        echo "  Yap: Python 3.10 or newer is still missing. Install it and run this command again." >&2
        return 1
    fi
}

ensure_node() {
    if command -v node >/dev/null 2>&1 && command -v npm >/dev/null 2>&1; then
        return 0
    fi
    step "Node.js is missing. Installing Node.js 22 LTS..."
    if [ "$DRY_RUN" = 1 ]; then
        echo "  [dry-run] Would install Node.js with the system package manager."
        return 0
    fi
    if command -v brew >/dev/null 2>&1; then
        brew install node
    elif command -v apt-get >/dev/null 2>&1 && command -v curl >/dev/null 2>&1; then
        nodesource_ok=0
        if [ -n "$SUDO" ]; then
            curl -fsSL https://deb.nodesource.com/setup_22.x | $SUDO -E bash - && nodesource_ok=1 || nodesource_ok=0
        else
            curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && nodesource_ok=1 || nodesource_ok=0
        fi
        if [ "$nodesource_ok" = 1 ]; then
            $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y nodejs
        else
            $SUDO env DEBIAN_FRONTEND=noninteractive apt-get update -y || true
            $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y nodejs npm || true
        fi
    elif command -v dnf >/dev/null 2>&1; then
        $SUDO dnf install -y nodejs npm
    elif command -v pacman >/dev/null 2>&1; then
        $SUDO pacman -Sy --noconfirm nodejs npm
    elif command -v zypper >/dev/null 2>&1; then
        $SUDO zypper install -y nodejs npm
    fi
    if ! command -v node >/dev/null 2>&1 || ! command -v npm >/dev/null 2>&1; then
        echo "  Yap: Node.js did not install. Install Node.js 20 or newer from https://nodejs.org and run this command again." >&2
        return 1
    fi
    return 0
}

configure_npm_prefix() {
    # Let a normal user install Freebuff / Codex / Claude Code without sudo.
    if ! command -v npm >/dev/null 2>&1; then
        return 0
    fi
    if [ "$DRY_RUN" = 1 ]; then
        echo "  [dry-run] Would keep npm global installs in $HOME/.local when the system prefix is not writable."
        return 0
    fi
    local prefix
    prefix="$(npm prefix -g 2>/dev/null || true)"
    if [ -n "$prefix" ] && [ ! -w "$prefix/lib/node_modules" ] && [ ! -w "$prefix/lib" ]; then
        mkdir -p "$HOME/.local"
        npm config set prefix "$HOME/.local" >/dev/null 2>&1 || true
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
    for rc in "$HOME/.bashrc" "$HOME/.zshrc" "$HOME/.profile"; do
        if [ -f "$rc" ]; then
            if ! grep -qF "$marker" "$rc" 2>/dev/null; then
                printf '\n%s\nexport PATH="%s:$PATH"\n' "$marker" "$BIN_DIR" >> "$rc"
            fi
        fi
    done
    if [ ! -f "$HOME/.bashrc" ] && [ ! -f "$HOME/.zshrc" ] && [ ! -f "$HOME/.profile" ]; then
        printf '%s\nexport PATH="%s:$PATH"\n' "$marker" "$BIN_DIR" > "$HOME/.profile"
    fi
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
    local tmp zip src
    tmp="$(mktemp -d "${TMPDIR:-/tmp}/yap-download.XXXXXX")"
    zip="$tmp/yap.zip"
    step "Downloading Yap..."
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$url" -o "$zip"
    elif command -v wget >/dev/null 2>&1; then
        wget -q "$url" -O "$zip"
    else
        echo "  Yap: curl or wget is required to download Yap." >&2
        rm -rf "$tmp"
        exit 1
    fi
    "$PYTHON" -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$zip" "$tmp"
    src="$(find "$tmp" -type f -path '*/scripts/yap_tui.py' -print -quit | sed 's#/scripts/yap_tui.py$##')"
    if [ -z "$src" ] || [ ! -d "$src" ]; then
        echo "  Yap: the download did not contain scripts/yap_tui.py." >&2
        rm -rf "$tmp"
        exit 1
    fi
    rm -rf "$INSTALL_DIR"
    mkdir -p "$(dirname "$INSTALL_DIR")"
    cp -R "$src" "$INSTALL_DIR"
    rm -rf "$tmp"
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
    if ! command -v git >/dev/null 2>&1; then
        step "Installing git..."
        if command -v brew >/dev/null 2>&1; then
            brew install git || true
        elif command -v apt-get >/dev/null 2>&1; then
            $SUDO env DEBIAN_FRONTEND=noninteractive apt-get update -y >/dev/null 2>&1 || true
            $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y git || true
        fi
    fi
fi

ensure_node
configure_npm_prefix
install_files
ensure_path
register_command

if [ "$DRY_RUN" = 1 ]; then
    step "[dry-run] Done. No files were changed."
    exit 0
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
