#!/usr/bin/env python3
"""Check, commit, rebase and push a Yap workflow checkout without losing local work.

    yap sync                 validate, commit pending edits, pull --rebase, push
    yap sync --dry-run       show what would happen; change nothing
    yap sync --install-hook  push automatically after every commit in this clone
    yap sync --install-task  (Windows) run sync at every sign-in
    yap check                run the validation gate only

The gate runs `scripts/validate_skills.py`, the strict privacy sanitizer, and
the unit tests before anything is committed or pushed. Sensitive filenames
(`.env`, keys, vault notes, checkpoints, private skills) are never staged.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import pathlib
import re
import subprocess
import sys
from typing import Any

SCRIPTS = pathlib.Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS.parent
ACTIVE_ENV = "YAP_SYNC_ACTIVE"
HOOK_START = "# >>> yap auto-sync (managed by yap sync --install-hook) >>>"
HOOK_END = "# <<< yap auto-sync <<<"
TASK_NAME = "YapAutoSync"
SENSITIVE_NAME = re.compile(
    r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx|kdbx)|id_rsa.*|id_ed25519.*|.*credential.*|.*secret.*)$",
    re.IGNORECASE,
)
SENSITIVE_DIRS = {".obsidian", "checkpoints", "private-skills", ".yap-local", ".ssh", ".gnupg"}


class SyncError(Exception):
    pass


def _git_env() -> dict[str, str]:
    env = os.environ.copy()
    env[ACTIVE_ENV] = "1"
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    return env


def git(repo: Any, *args: str, timeout: float = 120.0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=_git_env(),
        timeout=timeout,
        check=False,
    )


def _out(proc: subprocess.CompletedProcess[str]) -> str:
    return (proc.stdout or "") + (proc.stderr or "")


def git_toplevel(path: Any) -> pathlib.Path | None:
    path = pathlib.Path(path).expanduser()
    if not path.exists():
        return None
    start = path if path.is_dir() else path.parent
    proc = git(start, "rev-parse", "--show-toplevel")
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    return pathlib.Path(proc.stdout.strip()).resolve()


def resolve_repo(repo_arg: str | None) -> pathlib.Path:
    if repo_arg:
        top = git_toplevel(pathlib.Path(repo_arg))
        if not top:
            raise SyncError(f"Not a git repository: {repo_arg}")
        return top
    env_repo = os.environ.get("YAP_REPO")
    if env_repo:
        top = git_toplevel(pathlib.Path(env_repo))
        if not top:
            raise SyncError(f"YAP_REPO is not a git repository: {env_repo}")
        return top
    cwd_top = git_toplevel(pathlib.Path.cwd())
    if cwd_top:
        return cwd_top
    if (REPO_ROOT / ".git").exists():
        return REPO_ROOT
    raise SyncError(
        "No git checkout found. Clone arbhlabs/yap, cd into it, then run `yap sync` "
        "(or pass --repo PATH). Installed copies without git are updated by `yap update`."
    )


def _script(repo: Any, name: str) -> Any:
    local = repo / "scripts" / name
    return local if local.exists() else SCRIPTS / name


def is_sensitive(path: str) -> bool:
    clean = path.replace("\\", "/").strip().strip('"')
    if not clean:
        return False
    parts = clean.split("/")
    if any(part in SENSITIVE_DIRS for part in parts[:-1]):
        return True
    if SENSITIVE_NAME.search(clean):
        return True
    return clean.endswith("TRIGGERS.md") and "templates/" not in clean


def pending_files(repo: Any) -> list[str]:
    proc = git(repo, "status", "--porcelain", "--untracked-files=all")
    if proc.returncode != 0:
        raise SyncError(f"git status failed: {_out(proc).strip()}")
    files: list[str] = []
    for line in proc.stdout.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        path = path.strip('"')
        if path:
            files.append(path)
    return files


def run_gate(repo: Any, *, run_tests: bool = True, quiet: bool = False) -> tuple[bool, list[dict[str, Any]]]:
    """Run skill validation, the strict sanitizer and the unit tests."""
    steps: list[tuple[str, list[str], Any]] = [
        ("validate_skills", [sys.executable, str(_script(repo, "validate_skills.py")), "--root", str(repo)], repo),
        (
            "sanitize_report",
            [sys.executable, str(_script(repo, "sanitize_report.py")), "--repo", str(repo), "--strict"],
            repo,
        ),
    ]
    if run_tests:
        tests_dir = repo / "tests"
        if tests_dir.is_dir():
            steps.append(("unit tests", [sys.executable, "-m", "unittest", "discover", "-s", str(tests_dir)], repo))
    reports: list[dict[str, Any]] = []
    ok_all = True
    for name, cmd, cwd in steps:
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(cwd),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=600,
                check=False,
                env=_git_env(),
            )
            ok = proc.returncode == 0
            output = _out(proc)
        except (OSError, subprocess.TimeoutExpired) as exc:
            ok = False
            output = f"{type(exc).__name__}: {exc}"
        reports.append({"step": name, "ok": ok, "output": output})
        if not ok:
            ok_all = False
            tail = "\n".join(output.strip().splitlines()[-12:])
            print(f"FAIL  gate: {name}\n{tail}", file=sys.stderr)
            break
        if not quiet:
            print(f"PASS  gate: {name}")
    return ok_all, reports


def _has_remote(repo: Any, remote: str = "origin") -> bool:
    return git(repo, "remote", "get-url", remote).returncode == 0


def _current_branch(repo: Any) -> str:
    proc = git(repo, "symbolic-ref", "--short", "-q", "HEAD")
    branch = proc.stdout.strip()
    if proc.returncode != 0 or not branch:
        raise SyncError("Detached HEAD: check out a branch before syncing.")
    return branch


def _ahead_behind(repo: Any, remote_ref: str) -> tuple[int, int]:
    left = git(repo, "rev-list", "--count", f"{remote_ref}..HEAD")
    right = git(repo, "rev-list", "--count", f"HEAD..{remote_ref}")
    ahead = int(left.stdout.strip() or 0) if left.returncode == 0 else 0
    behind = int(right.stdout.strip() or 0) if right.returncode == 0 else 0
    return ahead, behind


def sync_repo(
    repo: Any,
    *,
    message: str | None = None,
    pull: bool = True,
    push: bool = True,
    dry_run: bool = False,
    run_tests: bool = True,
    quiet: bool = False,
    remote: str = "origin",
) -> dict[str, Any]:
    branch = _current_branch(repo)
    report: dict[str, Any] = {"branch": branch, "committed": False, "pulled": False, "pushed": False, "files": []}

    dirty = pending_files(repo)
    report["files"] = dirty
    bad = [f for f in dirty if is_sensitive(f)]
    if bad:
        raise SyncError(
            "Refusing to commit sensitive files: " + ", ".join(bad) + ". Move them out or add them to .gitignore."
        )

    ok, _ = run_gate(repo, run_tests=run_tests, quiet=quiet)
    if not ok:
        raise SyncError("Validation gate failed; nothing was committed, pulled or pushed.")

    if dry_run:
        if not quiet:
            if dirty:
                print(f"[dry-run] Would commit {len(dirty)} file(s) on {branch}:")
                for path in dirty[:20]:
                    print(f"  {path}")
                if len(dirty) > 20:
                    print(f"  ... and {len(dirty) - 20} more")
            else:
                print(f"[dry-run] No local edits on {branch}.")
            if pull and _has_remote(repo, remote):
                print(f"[dry-run] Would fetch and rebase onto {remote}/{branch} if upstream is ahead.")
            if push:
                print(f"[dry-run] Would push {branch} to {remote}." if _has_remote(repo, remote) else "[dry-run] No origin remote; nothing would be pushed.")
        report["dry_run"] = True
        return report

    if dirty:
        proc = git(repo, "add", "-A")
        if proc.returncode != 0:
            raise SyncError(f"git add failed: {_out(proc).strip()}")
        msg = message or f"chore(sync): Yap workflow update {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}"
        proc = git(repo, "commit", "-m", msg)
        if proc.returncode != 0:
            raise SyncError(f"git commit failed: {_out(proc).strip()}")
        report["committed"] = True
        if not quiet:
            print(f"Committed {len(dirty)} file(s): {msg}")

    has_remote = _has_remote(repo, remote)
    remote_ref: str | None = None
    if pull and has_remote:
        fetch = git(repo, "fetch", remote, branch, timeout=180.0)
        if fetch.returncode == 0:
            remote_ref = "FETCH_HEAD"
            ahead, behind = _ahead_behind(repo, remote_ref)
            if behind > 0:
                rebase = git(repo, "rebase", "FETCH_HEAD", timeout=180.0)
                if rebase.returncode != 0:
                    git(repo, "rebase", "--abort")
                    raise SyncError(
                        "Could not rebase onto " + f"{remote}/{branch}; local commits are kept. Resolve the conflict, then run `yap sync`."
                    )
                report["pulled"] = True
                report["behind"] = behind
                if not quiet:
                    print(f"Rebased onto {remote}/{branch} ({behind} new upstream commit(s)).")
            elif not dirty and not quiet:
                print(f"Up to date with {remote}/{branch}.")
        elif not quiet:
            print(f"No upstream branch {remote}/{branch} yet; it will be created on push.")

    if push:
        if not has_remote:
            if not quiet:
                print("No origin remote; committed locally only.")
        else:
            ahead = _ahead_behind(repo, remote_ref)[0] if remote_ref else 1
            if ahead == 0:
                if not quiet:
                    print(f"Everything on {branch} is already on {remote}.")
            else:
                proc = git(repo, "push", "-u", remote, f"HEAD:refs/heads/{branch}", timeout=180.0)
                if proc.returncode != 0:
                    raise SyncError(f"git push failed: {_out(proc).strip()}")
                report["pushed"] = True
                if not quiet:
                    print(f"Pushed {branch} to {remote}.")

    if not report["committed"] and not report["pulled"] and not report["pushed"] and not quiet:
        print("Nothing to do: already in sync.")
    return report


def _sh_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def _hooks_dir(repo: Any) -> pathlib.Path:
    proc = git(repo, "rev-parse", "--git-path", "hooks")
    if proc.returncode != 0 or not proc.stdout.strip():
        raise SyncError(f"Could not find the hooks folder: {_out(proc).strip()}")
    hooks = pathlib.Path(proc.stdout.strip())
    return hooks if hooks.is_absolute() else (repo / hooks)


def install_hook(repo: Any, *, uninstall: bool = False) -> dict[str, Any]:
    hooks = _hooks_dir(repo)
    hook = hooks / "post-commit"
    script = repo / "scripts" / "yap_sync.py"
    py = str(pathlib.Path(sys.executable).as_posix())
    block = "\n".join(
        [
            HOOK_START,
            'if [ -z "$YAP_SYNC_ACTIVE" ]; then',
            f"  {_sh_quote(py)} {_sh_quote(script.as_posix())} sync --quiet --repo {_sh_quote(repo.as_posix())} >/dev/null 2>&1 || true",
            "fi",
            HOOK_END,
        ]
    )
    existing = hook.read_text(encoding="utf-8") if hook.exists() else ""
    pattern = re.compile(re.escape(HOOK_START) + r".*?" + re.escape(HOOK_END) + r"\n?", re.DOTALL)
    if uninstall:
        if not hook.exists() or HOOK_START not in existing:
            return {"status": "not_installed", "hook": str(hook)}
        updated = pattern.sub("", existing)
        if updated.strip() in ("", "#!/bin/sh"):
            hook.unlink()
        else:
            hook.write_text(updated.rstrip() + "\n", encoding="utf-8")
        return {"status": "removed", "hook": str(hook)}
    hooks.mkdir(parents=True, exist_ok=True)
    if HOOK_START in existing:
        updated = pattern.sub(block + "\n", existing)
    elif existing.strip():
        updated = existing.rstrip() + "\n\n" + block + "\n"
    else:
        updated = "#!/bin/sh\n" + block + "\n"
    hook.write_text(updated, encoding="utf-8")
    try:
        hook.chmod(hook.stat().st_mode | 0o111)
    except OSError:
        pass
    return {"status": "installed", "hook": str(hook)}


def install_task(repo: Any, *, remove: bool = False) -> dict[str, Any]:
    if os.name != "nt":
        raise SyncError("--install-task is for Windows. On macOS or Linux use `yap sync --install-hook`.")
    if remove:
        proc = subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"], capture_output=True, text=True, check=False)
        return {"status": "removed" if proc.returncode == 0 else "error", "detail": _out(proc).strip()}
    script = repo / "scripts" / "yap_sync.py"
    command = f'"{sys.executable}" "{script}" sync --quiet --repo "{repo}"'
    proc = subprocess.run(
        ["schtasks", "/Create", "/F", "/SC", "ONLOGON", "/TN", TASK_NAME, "/TR", command],
        capture_output=True,
        text=True,
        check=False,
    )
    return {"status": "installed" if proc.returncode == 0 else "error", "detail": _out(proc).strip(), "task": TASK_NAME}


def cmd_sync(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yap sync", description="Validate, commit, rebase and push a Yap workflow clone.")
    parser.add_argument("--repo", default=None, help="Git checkout (default: current folder, then YAP_REPO, then this repo).")
    parser.add_argument("-m", "--message", default=None, help="Commit message for pending edits.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would happen; change nothing.")
    parser.add_argument("--no-pull", action="store_true", help="Skip fetch and rebase.")
    parser.add_argument("--no-push", action="store_true", help="Commit locally, do not push.")
    parser.add_argument("--no-tests", action="store_true", help="Skip the unit tests in the gate.")
    parser.add_argument("--quiet", action="store_true", help="Print only errors.")
    parser.add_argument("--install-hook", action="store_true", help="Install a post-commit hook that syncs after every commit.")
    parser.add_argument("--uninstall-hook", action="store_true", help="Remove the Yap post-commit hook.")
    parser.add_argument("--install-task", action="store_true", help="(Windows) Sync at every sign-in with a scheduled task.")
    parser.add_argument("--uninstall-task", action="store_true", help="(Windows) Remove the sign-in task.")
    args = parser.parse_args(argv)
    try:
        repo = resolve_repo(args.repo)
        result: dict[str, Any] = {}
        if args.install_hook or args.uninstall_hook:
            if args.dry_run:
                if not args.quiet:
                    print(f"[dry-run] Would {'remove' if args.uninstall_hook else 'install'} the post-commit sync hook in {_hooks_dir(repo)}")
            else:
                result["hook"] = install_hook(repo, uninstall=args.uninstall_hook)
                if not args.quiet:
                    print(f"Post-commit sync hook {result['hook']['status']}: {result['hook']['hook']}")
        if args.install_task or args.uninstall_task:
            if args.dry_run:
                if not args.quiet:
                    print(f"[dry-run] Would {'remove' if args.uninstall_task else 'install'} the Windows sign-in task {TASK_NAME}")
            else:
                result["task"] = install_task(repo, remove=args.uninstall_task)
                if not args.quiet:
                    print(f"Sign-in sync task {result['task']['status']}: {result['task'].get('task', TASK_NAME)} {result['task'].get('detail', '')}".rstrip())
                if result["task"].get("status") != "installed" and result["task"].get("status") != "removed":
                    return 1
        result["sync"] = sync_repo(
            repo,
            message=args.message,
            pull=not args.no_pull,
            push=not args.no_push,
            dry_run=args.dry_run,
            run_tests=not args.no_tests,
            quiet=args.quiet,
        )
        return 0
    except SyncError as exc:
        print(f"yap sync: {exc}", file=sys.stderr)
        return 1
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"yap sync: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


def cmd_check(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="yap check", description="Run the Yap validation gate (skills, privacy, tests).")
    parser.add_argument("--repo", default=None, help="Repository to check (default: current folder, then this repo).")
    parser.add_argument("--no-tests", action="store_true", help="Skip the unit tests.")
    parser.add_argument("--quiet", action="store_true", help="Print only pass/fail lines.")
    args = parser.parse_args(argv)
    try:
        repo = resolve_repo(args.repo)
    except SyncError as exc:
        print(f"yap check: {exc}", file=sys.stderr)
        return 1
    ok, reports = run_gate(repo, run_tests=not args.no_tests, quiet=args.quiet)
    if ok and not args.quiet:
        try:
            version = (repo / "VERSION").read_text(encoding="utf-8").strip()
        except OSError:
            version = "?"
        print(f"yap check: PASS ({repo.name} {version})")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "check":
        return cmd_check(argv[1:])
    if argv and argv[0] == "sync":
        argv = argv[1:]
    return cmd_sync(argv)


if __name__ == "__main__":
    raise SystemExit(main())
