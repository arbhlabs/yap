#!/usr/bin/env python3
"""Quietly keep Yap updated from its public GitHub branch.

Run from a terminal hook or with --init after install. It checks GitHub at most
once per interval, downloads the branch archive, swaps the Yap app folder
atomically, and refreshes Yap-owned rules. It never touches Freebuff settings,
personal files, or Brain content.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from typing import Any

DEFAULT_REPO = "arbhlabs/yap"
DEFAULT_BRANCH = "main"
DEFAULT_INTERVAL = 300
MAX_ARCHIVE_BYTES = 80 * 1024 * 1024
MAX_EXTRACTED_BYTES = 250 * 1024 * 1024
MAX_MEMBERS = 5000
TOOLS_CLIENTS = "freebuff"
TOOLS_BRAIN = "markdown"


def _default_install_dir() -> pathlib.Path:
    override = os.environ.get("YAP_INSTALL_DIR")
    if override:
        return pathlib.Path(override).expanduser()
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return pathlib.Path(os.environ["LOCALAPPDATA"]) / "Yap" / "app"
    xdg = os.environ.get("XDG_DATA_HOME")
    base = pathlib.Path(xdg).expanduser() if xdg else pathlib.Path.home() / ".local" / "share"
    return base / "yap" / "app"


def _default_state_dir() -> pathlib.Path:
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return pathlib.Path(os.environ["LOCALAPPDATA"]) / "Yap" / "state"
    xdg = os.environ.get("XDG_STATE_HOME")
    base = pathlib.Path(xdg).expanduser() if xdg else pathlib.Path.home() / ".local" / "state"
    return base / "yap"


def _log(state_dir: pathlib.Path, message: str) -> None:
    try:
        state_dir.mkdir(parents=True, exist_ok=True)
        log_path = state_dir / "autoupdate.log"
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        line = f"{stamp} {message}\n"
        if log_path.exists() and log_path.stat().st_size > 100_000:
            data = log_path.read_text(encoding="utf-8", errors="replace")[-50_000:]
            log_path.write_text(data, encoding="utf-8")
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(line)
    except OSError:
        pass


def _read_state(state_dir: pathlib.Path) -> dict[str, Any]:
    path = state_dir / "autoupdate.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _write_state(state_dir: pathlib.Path, state: dict[str, Any]) -> None:
    state_dir.mkdir(parents=True, exist_ok=True)
    tmp = state_dir / f"autoupdate.json.tmp.{os.getpid()}"
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, state_dir / "autoupdate.json")


def _acquire_lock(state_dir: pathlib.Path) -> pathlib.Path | None:
    state_dir.mkdir(parents=True, exist_ok=True)
    lock = state_dir / "autoupdate.lock"
    try:
        fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(str(os.getpid()))
        return lock
    except FileExistsError:
        try:
            if time.time() - lock.stat().st_mtime > 600:
                lock.unlink(missing_ok=True)
                return _acquire_lock(state_dir)
        except OSError:
            pass
        return None


def _release_lock(lock: pathlib.Path | None) -> None:
    if lock is not None:
        try:
            lock.unlink(missing_ok=True)
        except OSError:
            pass


def _api_url(repo: str, branch: str) -> str:
    override = os.environ.get("YAP_UPDATE_API")
    if override:
        return override
    return f"https://api.github.com/repos/{repo}/commits/{urllib.parse.quote(branch, safe='')}"


def _archive_url(repo: str, branch: str) -> str:
    override = os.environ.get("YAP_UPDATE_ARCHIVE")
    if override:
        return override
    kind = "tags" if branch[:1] == "v" and branch[1:2].isdigit() else "heads"
    return f"https://github.com/{repo}/archive/refs/{kind}/{urllib.parse.quote(branch, safe='')}.zip"


def fetch_latest_sha(repo: str, branch: str, timeout: float = 15.0) -> str:
    request = urllib.request.Request(
        _api_url(repo, branch),
        headers={"User-Agent": "Yap-AutoUpdate", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    sha = str(data.get("sha") or "").strip()
    if not sha:
        raise ValueError("GitHub response had no commit sha")
    return sha


def download_archive(url: str, destination: pathlib.Path, timeout: float = 60.0) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "Yap-AutoUpdate"})
    with urllib.request.urlopen(request, timeout=timeout) as response, destination.open("wb") as out:
        length = response.headers.get("Content-Length")
        if length and length.isdigit() and int(length) > MAX_ARCHIVE_BYTES:
            raise ValueError("Update archive is too large")
        total = 0
        while True:
            chunk = response.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_ARCHIVE_BYTES:
                raise ValueError("Update archive is too large")
            out.write(chunk)


def extract_verified(archive: pathlib.Path, destination: pathlib.Path) -> pathlib.Path:
    """Extract a branch ZIP after checking paths, size, and required files."""
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zf:
        infos = zf.infolist()
        if len(infos) > MAX_MEMBERS:
            raise ValueError("Update archive has too many files")
        total = 0
        for info in infos:
            name = info.filename
            pure = pathlib.PurePosixPath(name)
            if (
                not name
                or "\\" in name
                or pure.is_absolute()
                or ".." in pure.parts
                or (pure.parts and ":" in pure.parts[0])
            ):
                raise ValueError(f"Unsafe path in update archive: {name}")
            total += info.file_size
            if total > MAX_EXTRACTED_BYTES:
                raise ValueError("Update archive is too large after extraction")
        zf.extractall(destination)
    roots = sorted(
        p.parent.parent
        for p in destination.rglob("scripts/yap.py")
        if p.is_file() and (p.parent / "install_core.py").is_file()
    )
    if len(roots) != 1:
        raise ValueError("Update archive did not contain one valid Yap folder")
    return roots[0]


def apply_update(
    source_root: pathlib.Path,
    install_dir: pathlib.Path,
    python_exe: str,
    home: pathlib.Path,
    timeout: float = 120.0,
) -> None:
    """Swap the Yap app folder, run Yap's installer, and roll back on failure."""
    parent = install_dir.parent
    parent.mkdir(parents=True, exist_ok=True)
    stamp = f".autoupdate-{os.getpid()}"
    new_dir = parent / f"{install_dir.name}.new{stamp}"
    old_dir = parent / f"{install_dir.name}.old{stamp}"
    shutil.rmtree(new_dir, ignore_errors=True)
    shutil.rmtree(old_dir, ignore_errors=True)
    shutil.copytree(source_root, new_dir)

    had_old = install_dir.exists()
    if had_old:
        os.replace(install_dir, old_dir)
    try:
        os.replace(new_dir, install_dir)
    except OSError:
        if had_old and old_dir.exists() and not install_dir.exists():
            os.replace(old_dir, install_dir)
        shutil.rmtree(new_dir, ignore_errors=True)
        raise

    env = os.environ.copy()
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)  # Windows Path.home() reads USERPROFILE, not HOME
    yap_py = install_dir / "scripts" / "yap.py"
    # Keep the clients and Brain mode this machine already uses; fall back to the Ubuntu defaults.
    clients, brain = TOOLS_CLIENTS, TOOLS_BRAIN
    try:
        latest = json.loads((home / ".yap" / "latest.json").read_text(encoding="utf-8"))
        saved_clients = latest.get("clients")
        if isinstance(saved_clients, list) and saved_clients:
            clients = ",".join(str(c) for c in saved_clients)
        if latest.get("brain_mode") in {"obsidian", "markdown", "none"}:
            brain = latest["brain_mode"]
    except (OSError, ValueError, TypeError):
        pass
    try:
        result = subprocess.run(
            [python_exe, str(yap_py), "install", "--clients", clients, "--brain", brain, "--profile-root", str(home)],
            cwd=str(home),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        result = None
    if result is None or result.returncode != 0:
        shutil.rmtree(install_dir, ignore_errors=True)
        if had_old and old_dir.exists():
            os.replace(old_dir, install_dir)
        raise RuntimeError("Yap rules refresh failed; kept the previous version")
    shutil.rmtree(old_dir, ignore_errors=True)


def run(args: argparse.Namespace, home: pathlib.Path) -> int:
    install_dir = pathlib.Path(args.install_dir).expanduser() if args.install_dir else _default_install_dir()
    state_dir = pathlib.Path(args.state_dir).expanduser() if args.state_dir else _default_state_dir()
    state = _read_state(state_dir)
    repo = args.repo or os.environ.get("YAP_UPDATE_REPO") or DEFAULT_REPO
    branch = args.branch or os.environ.get("YAP_UPDATE_BRANCH") or state.get("branch") or DEFAULT_BRANCH
    now = time.time()

    if args.init:
        try:
            latest = fetch_latest_sha(repo, branch)
        except Exception as exc:  # offline install still succeeds
            _log(state_dir, f"init check failed: {type(exc).__name__}")
            if not args.quiet:
                print("Yap update check skipped.")
            return 0
        state.update({"branch": branch, "applied": latest, "last_check": now, "last_error": ""})
        _write_state(state_dir, state)
        _log(state_dir, f"initialized {branch} at {latest[:12]}")
        return 0

    interval = float(os.environ.get("YAP_UPDATE_INTERVAL", DEFAULT_INTERVAL))
    if not args.force and state.get("last_check") and now - float(state["last_check"]) < interval:
        return 0

    lock = _acquire_lock(state_dir)
    if lock is None:
        return 0
    try:
        # Re-read after locking because another terminal may have just updated.
        state = _read_state(state_dir)
        if not args.force and state.get("last_check") and now - float(state["last_check"]) < interval:
            return 0
        branch = args.branch or os.environ.get("YAP_UPDATE_BRANCH") or state.get("branch") or DEFAULT_BRANCH
        try:
            latest = fetch_latest_sha(repo, branch)
        except Exception as exc:
            state["last_check"] = now
            state["last_error"] = f"check {type(exc).__name__}"
            _write_state(state_dir, state)
            _log(state_dir, f"check failed: {type(exc).__name__}")
            return 0

        state["last_check"] = now
        if latest == state.get("applied") and state.get("branch") == branch:
            state["last_error"] = ""
            _write_state(state_dir, state)
            return 0

        if not install_dir.exists():
            state["last_error"] = "install folder missing"
            _write_state(state_dir, state)
            _log(state_dir, f"update skipped: install folder missing at {install_dir}")
            if not args.quiet:
                print(
                    f"Yap update: install folder not found at {install_dir}. "
                    "Run `yap sync` for a git clone, or reinstall Yap.",
                    file=sys.stderr,
                )
            return 1

        tmp_dir = pathlib.Path(tempfile.mkdtemp(prefix="yap-update-", dir=str(state_dir)))
        try:
            archive = tmp_dir / "yap.zip"
            download_archive(_archive_url(repo, branch), archive)
            source = extract_verified(archive, tmp_dir / "extract")
            apply_update(source, install_dir, sys.executable, home)
        except Exception as exc:
            state["last_error"] = f"update {type(exc).__name__}: {exc}"
            _write_state(state_dir, state)
            _log(state_dir, f"update failed: {type(exc).__name__}: {exc}")
            if not args.quiet:
                print(f"Yap update failed: {exc}", file=sys.stderr)
            return 1
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

        state.update({"branch": branch, "applied": latest, "last_error": ""})
        _write_state(state_dir, state)
        _log(state_dir, f"updated {branch} to {latest[:12]}")
        if not args.quiet:
            print(f"Yap updated to {latest[:12]}.")
        return 0
    finally:
        _release_lock(lock)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Quietly update Yap from GitHub.")
    parser.add_argument("--quiet", action="store_true", help="Show nothing.")
    parser.add_argument("--init", action="store_true", help="Record the installed commit without downloading.")
    parser.add_argument("--force", action="store_true", help="Check now, ignoring the interval.")
    parser.add_argument("--branch", default=None, help="GitHub branch or tag (default: saved ref or main).")
    parser.add_argument("--repo", default=None, help="GitHub owner/repo.")
    parser.add_argument("--install-dir", default=None, help="Yap app folder.")
    parser.add_argument("--state-dir", default=None, help="Update state folder.")
    parser.add_argument("--home", default=None, help="Home folder (mainly for tests).")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    home = pathlib.Path(args.home).expanduser().resolve() if args.home else pathlib.Path.home()
    try:
        return run(args, home)
    except Exception:
        return 0 if args.quiet else 1


if __name__ == "__main__":
    raise SystemExit(main())
