#!/usr/bin/env python3
"""Agent app detection, install planning, and streaming command helpers for Yap."""

from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
from typing import Any, Callable

Emit = Callable[[str], None]

AGENT_APPS: dict[str, dict[str, Any]] = {
    "codex": {
        "label": "Codex",
        "maker": "OpenAI",
        "blurb": "fast, budget friendly",
        "package": "@openai/codex",
        "command": "codex",
        "cli": True,
    },
    "claude": {
        "label": "Claude Code",
        "maker": "Anthropic",
        "blurb": "best for careful engineering",
        "package": "@anthropic-ai/claude-code",
        "command": "claude",
        "cli": True,
    },
    "freebuff": {
        "label": "Freebuff",
        "maker": "Freebuff",
        "blurb": "desktop and terminal",
        "package": "freebuff",
        "command": "freebuff",
        "cli": True,
    },
    "copilot": {
        "label": "GitHub Copilot",
        "maker": "GitHub",
        "blurb": "uses the gh CLI",
        "package": None,
        "command": "gh",
        "cli": False,
    },
    "antigravity": {
        "label": "Antigravity",
        "maker": "Google",
        "blurb": "Gemini agents",
        "package": None,
        "command": "agy",
        "cli": False,
    },
}

CLIENT_ORDER = ("codex", "claude", "freebuff", "copilot", "antigravity")


def refresh_path() -> None:
    """Add common install folders to PATH so just-installed tools are found."""
    extra: list[str] = []
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        if appdata:
            extra.append(str(pathlib.Path(appdata) / "npm"))
        local = os.environ.get("LOCALAPPDATA")
        if local:
            extra.append(str(pathlib.Path(local) / "Programs" / "Python" / "Python312"))
            extra.append(str(pathlib.Path(local) / "Programs" / "Python" / "Python313"))
            extra.append(str(pathlib.Path(local) / "Microsoft" / "WindowsApps"))
        try:
            import winreg

            for root, sub in (
                (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                (winreg.HKEY_CURRENT_USER, "Environment"),
            ):
                with winreg.OpenKey(root, sub) as key:
                    value, _ = winreg.QueryValueEx(key, "Path")
                    if value:
                        extra.extend(str(value).split(";"))
        except OSError:
            pass
        extra.append(r"C:\Program Files\nodejs")
    current = os.environ.get("PATH", "")
    parts = [p for p in current.split(os.pathsep) if p]
    for item in extra:
        if item and pathlib.Path(item).exists() and item not in parts:
            parts.append(item)
    os.environ["PATH"] = os.pathsep.join(parts)


def which(command: str) -> str | None:
    refresh_path()
    return shutil.which(command)


def is_agent_app_installed(client: str) -> bool:
    spec = AGENT_APPS.get(client)
    if not spec:
        return False
    return which(str(spec["command"])) is not None


def installed_agents() -> list[str]:
    return [client for client in CLIENT_ORDER if is_agent_app_installed(client)]


def detect_brain_mode(home: pathlib.Path | None = None) -> str:
    home = home or pathlib.Path.home()
    candidates = [
        home / "AppData" / "Roaming" / "obsidian",
        home / "AppData" / "Local" / "Obsidian",
        home / "AppData" / "Local" / "Programs" / "Obsidian",
        home / ".config" / "obsidian",
        home / "Library" / "Application Support" / "obsidian",
    ]
    return "obsidian" if any(path.exists() for path in candidates) else "markdown"


def exec_args(args: list[str]) -> list[str]:
    """Wrap .cmd/.bat tools (npm, winget shims, CLI shims) for Windows."""
    if os.name != "nt":
        return args
    exe = which(args[0]) or args[0]
    if exe.lower().endswith((".cmd", ".bat")):
        comspec = os.environ.get("COMSPEC", "cmd.exe")
        return [comspec, "/d", "/c", exe, *args[1:]]
    return [exe, *args[1:]]


def run_streaming(args: list[str], emit: Emit, cwd: str | None = None, timeout: float | None = None) -> int:
    full = exec_args(args)
    emit("$ " + " ".join(args))
    try:
        proc = subprocess.Popen(
            full,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as exc:
        emit(f"Could not start {args[0]}: {exc}")
        return 127
    try:
        assert proc.stdout is not None
        for line in proc.stdout:
            cleaned = line.rstrip()
            if cleaned:
                emit(cleaned)
        return proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        emit(f"{args[0]} timed out")
        return 124


def _sudo_prefix() -> list[str]:
    if os.name == "nt" or os.geteuid() == 0:
        return []
    if which("sudo"):
        return ["sudo", "-n"]
    return []


def _install_node_unix(emit: Emit) -> bool:
    """Install Node.js on macOS/Linux with the available package manager."""
    if sys.platform == "darwin":
        if which("brew"):
            return run_streaming(["brew", "install", "node"], emit) == 0
        return False
    sudo = _sudo_prefix()
    if which("apt-get"):
        env = ["env", "DEBIAN_FRONTEND=noninteractive"]
        if sudo:
            run_streaming([*sudo, *env, "apt-get", "update", "-y"], emit)
        else:
            run_streaming([*env, "apt-get", "update", "-y"], emit)
        rc = run_streaming([*sudo, *env, "apt-get", "install", "-y", "nodejs", "npm"], emit)
        if rc == 0:
            return True
        if which("curl"):
            emit("Trying the NodeSource Node.js 22 LTS setup...")
            try:
                setup = subprocess.run(
                    ["bash", "-c", "curl -fsSL https://deb.nodesource.com/setup_22.x | " + ("sudo -n -E bash -" if sudo else "bash -")],
                    check=False,
                )
                if setup.returncode == 0:
                    return run_streaming([*sudo, *env, "apt-get", "install", "-y", "nodejs"], emit) == 0
            except OSError:
                pass
        return False
    for manager, args in (
        ("dnf", ["install", "-y", "nodejs", "npm"]),
        ("pacman", ["-Sy", "--noconfirm", "nodejs", "npm"]),
        ("zypper", ["install", "-y", "nodejs", "npm"]),
    ):
        if which(manager):
            return run_streaming([*sudo, manager, *args], emit) == 0
    return False


def configure_npm_prefix(emit: Emit) -> None:
    """Keep npm global installs in ~/.local when the system prefix is read-only."""
    if os.name == "nt" or not which("npm"):
        return
    try:
        prefix = subprocess.run(
            exec_args(["npm", "prefix", "-g"]),
            capture_output=True,
            text=True,
            timeout=30,
        ).stdout.strip()
    except Exception:
        return
    if not prefix:
        return
    lib = pathlib.Path(prefix) / "lib"
    if os.access(lib, os.W_OK):
        return
    local = pathlib.Path.home() / ".local"
    run_streaming(["npm", "config", "set", "prefix", str(local)], emit)
    bin_dir = local / "bin"
    current = os.environ.get("PATH", "")
    parts = [p for p in current.split(os.pathsep) if p]
    if str(bin_dir) not in parts:
        os.environ["PATH"] = str(bin_dir) + os.pathsep + current


def ensure_node(emit: Emit, dry_run: bool = False) -> bool:
    if which("node") and which("npm"):
        configure_npm_prefix(emit)
        return True
    if os.name == "nt":
        emit("Node.js is missing. Installing it with winget...")
        if dry_run:
            emit("[dry-run] would run: winget install OpenJS.NodeJS.LTS")
            return False
        if which("winget"):
            rc = run_streaming(
                [
                    "winget",
                    "install",
                    "-e",
                    "--id",
                    "OpenJS.NodeJS.LTS",
                    "--accept-package-agreements",
                    "--accept-source-agreements",
                    "--silent",
                ],
                emit,
            )
            refresh_path()
            if rc == 0 and which("node") and which("npm"):
                return True
    else:
        emit("Node.js is missing. Installing it with your package manager...")
        if dry_run:
            emit("[dry-run] would install Node.js with apt-get, dnf, pacman, zypper or brew")
            return False
        if _install_node_unix(emit):
            refresh_path()
            if which("node") and which("npm"):
                configure_npm_prefix(emit)
                return True
    emit("Node.js could not be installed automatically. Install it from https://nodejs.org and run Yap again.")
    return False


def install_agent_app(client: str, emit: Emit, dry_run: bool = False) -> dict[str, Any]:
    spec = AGENT_APPS[client]
    label = spec["label"]
    package = spec.get("package")
    if not package:
        emit(f"{label}: no terminal app to install. Yap adds its rules and skills only.")
        return {"client": client, "ok": True, "skipped": True}
    if which(str(spec["command"])):
        emit(f"{label} is already installed ({which(str(spec['command']))}).")
        return {"client": client, "ok": True, "skipped": True, "already_installed": True}
    if dry_run:
        emit(f"[dry-run] would run: npm install -g {package}")
        return {"client": client, "ok": True, "dry_run": True}
    if not ensure_node(emit, dry_run=dry_run):
        return {"client": client, "ok": False, "error": "Node.js is required"}
    rc = run_streaming(["npm", "install", "-g", package, "--no-fund", "--no-audit"], emit)
    refresh_path()
    if rc != 0:
        emit(f"{label} install failed with exit code {rc}.")
        return {"client": client, "ok": False, "error": f"npm exited with {rc}"}
    if not which(str(spec["command"])):
        emit(f"{label} installed, but the '{spec['command']}' command is not on PATH yet. Restart the terminal.")
        return {"client": client, "ok": True, "warning": "not on PATH yet"}
    emit(f"{label} installed.")
    return {"client": client, "ok": True}


SIGN_IN: dict[str, dict[str, Any]] = {
    "codex": {
        "args": ["codex", "login"],
        "status_args": ["codex", "login", "status"],
        "tip": "A browser window opens. Sign in with ChatGPT (Google, Microsoft, or email works).",
    },
    "claude": {
        "args": ["claude", "auth", "login"],
        "status_args": ["claude", "auth", "status"],
        "tip": "A browser window opens. Sign in with your Claude account (Google sign-in works).",
    },
}


def agent_signed_in(client: str) -> bool | None:
    """True/False when the client has a sign-in check; None when it does not."""
    spec = SIGN_IN.get(client)
    if not spec:
        return None
    app = AGENT_APPS.get(client)
    if not app or not which(str(app["command"])):
        return False
    try:
        proc = subprocess.run(
            exec_args(list(spec["status_args"])),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=30,
        )
    except Exception:
        return False
    return proc.returncode == 0


def sign_in(client: str, cwd: str | None = None) -> int:
    spec = SIGN_IN.get(client)
    app = AGENT_APPS.get(client)
    if not spec or not app:
        print(f"{app['label'] if app else client} does not need a Yap sign-in step.")
        return 0
    if agent_signed_in(client):
        print(f"  {app['label']} is already signed in.")
        return 0
    print()
    print(f"  Sign in to {app['label']}.")
    print(f"  {spec['tip']}")
    print("  Finish in the browser, then come back to this window.")
    print()
    try:
        return subprocess.call(exec_args(list(spec["args"])), cwd=cwd or str(pathlib.Path.home()))
    except KeyboardInterrupt:
        return 130


def sign_in_and_launch(client: str, cwd: str | None = None) -> int:
    app = AGENT_APPS.get(client)
    if not app:
        print(f"Unknown agent: {client}")
        return 2
    if not which(str(app["command"])):
        print(f"{app['label']} is not installed yet. Run Yap again and choose {app['label']}.")
        return 1
    signed = agent_signed_in(client)
    if signed is False:
        print()
        print(f"  {app['label']} needs a quick sign-in first.")
        rc = sign_in(client, cwd)
        if rc != 0:
            print(f"  Sign-in did not finish (code {rc}). Run: yap signin {client}")
            return rc
    return launch_agent(client, cwd)


def detect_password_manager(home: pathlib.Path | None = None, check_path: bool | None = None) -> dict[str, str] | None:
    """Find an installed password manager. Never reads or stores credentials."""
    home_path = pathlib.Path(home) if home else pathlib.Path.home()
    if check_path is None:
        check_path = home_path.resolve() == pathlib.Path.home().resolve()
    local = home_path / "AppData" / "Local"
    program_files = pathlib.Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    checks = [
        (
            "bitwarden",
            "Bitwarden",
            "bw",
            [
                local / "Programs" / "Bitwarden" / "Bitwarden.exe",
                local / "Bitwarden" / "Bitwarden.exe",
                program_files / "Bitwarden" / "Bitwarden.exe",
            ],
        ),
        ("onepassword", "1Password", "op", [local / "1Password" / "1Password.exe"]),
        (
            "keepassxc",
            "KeePassXC",
            "keepassxc-cli",
            [
                local / "Programs" / "KeePassXC" / "KeePassXC.exe",
                program_files / "KeePassXC" / "KeePassXC.exe",
            ],
        ),
    ]
    for key, label, cli, paths in checks:
        if any(path.exists() for path in paths):
            return {"key": key, "label": label, "cli": cli}
        if check_path and which(cli):
            return {"key": key, "label": label, "cli": cli}
    return None


def ensure_password_helper(emit: Emit, home: pathlib.Path | None = None, dry_run: bool = False) -> str | None:
    existing = detect_password_manager(home)
    if existing:
        emit(f"Found your password manager: {existing['label']}. Yap never stores passwords in the Brain.")
        return existing["label"]
    emit("No password manager found. Installing Bitwarden (free) so passwords stay out of the Brain and chat...")
    if dry_run:
        emit("[dry-run] would run: winget install -e --id Bitwarden.Bitwarden")
        return "Bitwarden (planned)"
    rc = 1
    if os.name == "nt" and which("winget"):
        rc = run_streaming(
            [
                "winget",
                "install",
                "-e",
                "--id",
                "Bitwarden.Bitwarden",
                "--accept-package-agreements",
                "--accept-source-agreements",
                "--silent",
            ],
            emit,
        )
        refresh_path()
    if rc == 0 or detect_password_manager(home):
        emit("Bitwarden installed. Open it from the Start menu and create a free account.")
        return "Bitwarden"
    emit("Bitwarden did not install automatically. Install it from https://bitwarden.com/download/ when you like.")
    return None


def is_obsidian_installed(home: pathlib.Path | None = None, check_path: bool | None = None) -> bool:
    home_path = pathlib.Path(home) if home else pathlib.Path.home()
    if check_path is None:
        check_path = home_path.resolve() == pathlib.Path.home().resolve()
    candidates = [
        home_path / "AppData" / "Local" / "Programs" / "Obsidian" / "Obsidian.exe",
        home_path / "AppData" / "Local" / "Obsidian" / "Obsidian.exe",
        pathlib.Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Obsidian" / "Obsidian.exe",
        home_path / "AppData" / "Roaming" / "obsidian" / "obsidian.json",
    ]
    if any(path.exists() for path in candidates):
        return True
    return bool(check_path and which("obsidian"))


def ensure_obsidian(emit: Emit, home: pathlib.Path | None = None, dry_run: bool = False) -> bool:
    if is_obsidian_installed(home):
        emit("Obsidian is already installed.")
        return True
    emit("Obsidian is not installed. Installing it with winget...")
    if dry_run:
        emit("[dry-run] would run: winget install -e --id Obsidian.Obsidian")
        return True
    if os.name == "nt" and which("winget"):
        rc = run_streaming(
            [
                "winget",
                "install",
                "-e",
                "--id",
                "Obsidian.Obsidian",
                "--accept-package-agreements",
                "--accept-source-agreements",
                "--silent",
            ],
            emit,
        )
        refresh_path()
        if rc == 0 or is_obsidian_installed(home):
            emit("Obsidian installed.")
            return True
    emit("Obsidian did not install automatically. Install it from https://obsidian.md/download when you like.")
    return False


def build_plan(
    clients: list[str],
    brain_mode: str,
    home: pathlib.Path | None = None,
    password_helper: bool = True,
) -> dict[str, Any]:
    home = (home or pathlib.Path.home()).resolve()
    steps: list[dict[str, Any]] = []
    for client in clients:
        spec = AGENT_APPS.get(client)
        if not spec:
            continue
        steps.append(
            {
                "kind": "app",
                "client": client,
                "label": spec["label"],
                "installed": is_agent_app_installed(client),
                "package": spec.get("package"),
                "command": spec["command"],
            }
        )
    brain_dir = None
    if brain_mode == "obsidian":
        brain_dir = home / "YapVault"
    elif brain_mode == "markdown":
        brain_dir = home / "YapBrain"
    steps.append({"kind": "stack", "clients": clients, "brain_mode": brain_mode, "brain_dir": str(brain_dir) if brain_dir else None})
    voice_text = (
        "Windows voice typing: press Win+H in the agent window, speak, press Enter to send."
        if os.name == "nt"
        else "Type your message and press Enter. For voice, use your operating system dictation shortcut."
    )
    return {
        "version": "1.3.2",
        "home": str(home),
        "clients": clients,
        "brain_mode": brain_mode,
        "brain_dir": str(brain_dir) if brain_dir else None,
        "steps": steps,
        "options": {
            "password_helper": password_helper,
            "password_manager": (detect_password_manager(home) or {}).get("label"),
            "obsidian_installed": is_obsidian_installed(home),
            "voice_tips": True,
        },
        "memory": "Setup asks your name and work, writes Rules/About me.md, and points every agent at your Brain folder.",
        "python": sys.executable,
        "voice": voice_text,
    }


def launch_agent(client: str, cwd: str | None = None) -> int:
    spec = AGENT_APPS.get(client)
    if not spec:
        print(f"Unknown agent: {client}")
        return 2
    command = str(spec["command"])
    if not which(command):
        print(f"{spec['label']} is not installed yet. Run Yap again and choose {spec['label']}.")
        return 1
    print()
    print("  Yap is starting " + spec["label"] + ".")
    if os.name == "nt":
        print("  Press Win+H to talk. Speak. Press Enter to send.")
    else:
        print("  Type your message and press Enter. For voice, use your system dictation shortcut.")
    print("  Press Enter for a new line. Type /exit or press Ctrl+C twice to quit.")
    print("  Your agent reads your Brain folder, so it already knows your name and work.")
    print()
    if os.name == "nt":
        full = exec_args([command])
    else:
        full = [which(command) or command]
    try:
        return subprocess.call(full, cwd=cwd or str(pathlib.Path.home()))
    except KeyboardInterrupt:
        return 130
