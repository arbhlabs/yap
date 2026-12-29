import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import yap_sync  # noqa: E402

HAS_GIT = shutil.which("git") is not None


def git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed: {proc.stdout}{proc.stderr}")
    return proc.stdout.strip()


def write_minimal_yap_repo(repo: Path) -> None:
    """A tiny valid Yap tree: VERSION, manifest, packs, one skill, and the scripts sync calls."""
    (repo / "skills" / "demo").mkdir(parents=True)
    (repo / "packs").mkdir()
    (repo / "scripts").mkdir()
    (repo / "VERSION").write_text("1.3.0\n", encoding="utf-8")
    (repo / "skills" / "demo" / "SKILL.md").write_text(
        "---\nname: demo\ndescription: Demo skill for sync tests.\nversion: 1.0.0\n---\n\n# Demo\n", encoding="utf-8"
    )
    (repo / "skills-manifest.json").write_text(
        json.dumps(
            {
                "schema": 1,
                "name": "yap-skills",
                "version": "1.3.0",
                "packsFile": "packs/skill-packs.json",
                "skills": [{"name": "demo", "path": "skills/demo", "version": "1.0.0", "pack": "core"}],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (repo / "packs" / "skill-packs.json").write_text(
        json.dumps({"schema": 1, "packs": {"core": {"description": "Core", "skills": ["demo"]}}}, indent=2) + "\n",
        encoding="utf-8",
    )
    for name in ("validate_skills.py", "sanitize_report.py", "yap_sync.py"):
        shutil.copy2(ROOT / "scripts" / name, repo / "scripts" / name)
    (repo / ".gitignore").write_text("*.log\n.env\n", encoding="utf-8")


@unittest.skipUnless(HAS_GIT, "git is required")
class SyncTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.origin = self.root / "origin.git"
        self.repo = self.root / "work"
        subprocess.run(["git", "init", "--bare", "-q", str(self.origin)], check=True)
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        git(self.repo, "config", "user.name", "Yap Test")
        git(self.repo, "config", "user.email", "yap-test@example.invalid")
        git(self.repo, "config", "commit.gpgsign", "false")
        git(self.repo, "checkout", "-q", "-b", "main")
        write_minimal_yap_repo(self.repo)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "initial")
        git(self.repo, "remote", "add", "origin", str(self.origin))
        git(self.repo, "push", "-q", "-u", "origin", "main")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def origin_head(self) -> str:
        return git(self.origin, "rev-parse", "refs/heads/main")

    def test_sync_commits_and_pushes_local_edits(self) -> None:
        git(self.repo, "config", "core.hooksPath", str(self.root / "no-hooks"))
        (self.repo / "notes.md").write_text("workflow edit\n", encoding="utf-8")
        report = yap_sync.sync_repo(self.repo, run_tests=False, quiet=True)
        self.assertTrue(report["committed"])
        self.assertTrue(report["pushed"])
        self.assertIn("notes.md", report["files"])
        self.assertEqual(self.origin_head(), git(self.repo, "rev-parse", "HEAD"))
        self.assertIn("notes.md", git(self.repo, "ls-tree", "-r", "--name-only", "HEAD"))

    def test_gate_failure_blocks_commit_and_push(self) -> None:
        before_local = git(self.repo, "rev-parse", "HEAD")
        before_origin = self.origin_head()
        (self.repo / "skills" / "demo" / "SKILL.md").write_text("no frontmatter\n", encoding="utf-8")
        with self.assertRaises(yap_sync.SyncError):
            yap_sync.sync_repo(self.repo, run_tests=False, quiet=True)
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before_local)
        self.assertEqual(self.origin_head(), before_origin)

    def test_sensitive_files_are_never_committed(self) -> None:
        before = git(self.repo, "rev-parse", "HEAD")
        (self.repo / "personal.key").write_text("not a real key\n", encoding="utf-8")
        with self.assertRaises(yap_sync.SyncError) as ctx:
            yap_sync.sync_repo(self.repo, run_tests=False, quiet=True)
        self.assertIn("sensitive", str(ctx.exception).lower())
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before)
        self.assertFalse((self.repo / "notes.md").exists())
        (self.repo / "personal.key").unlink()

    def test_dry_run_changes_nothing(self) -> None:
        before_local = git(self.repo, "rev-parse", "HEAD")
        before_origin = self.origin_head()
        (self.repo / "notes.md").write_text("preview only\n", encoding="utf-8")
        report = yap_sync.sync_repo(self.repo, dry_run=True, run_tests=False, quiet=True)
        self.assertTrue(report["dry_run"])
        self.assertFalse(report["committed"])
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before_local)
        self.assertEqual(self.origin_head(), before_origin)
        self.assertEqual(git(self.repo, "status", "--porcelain").strip(), "?? notes.md")

    def test_rebases_onto_upstream_before_pushing(self) -> None:
        other = self.root / "other"
        subprocess.run(["git", "clone", "-q", str(self.origin), str(other)], check=True)
        git(other, "config", "user.name", "Other")
        git(other, "config", "user.email", "other@example.invalid")
        (other / "upstream.md").write_text("from another machine\n", encoding="utf-8")
        git(other, "add", "upstream.md")
        git(other, "commit", "-q", "-m", "upstream edit")
        git(other, "push", "-q", "origin", "main")
        upstream_sha = self.origin_head()

        (self.repo / "local.md").write_text("my edit\n", encoding="utf-8")
        report = yap_sync.sync_repo(self.repo, run_tests=False, quiet=True)
        self.assertTrue(report["committed"])
        self.assertTrue(report["pulled"])
        self.assertTrue(report["pushed"])
        files = git(self.repo, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
        self.assertIn("local.md", files)
        self.assertIn("upstream.md", files)
        self.assertNotEqual(self.origin_head(), upstream_sha)
        self.assertEqual(self.origin_head(), git(self.repo, "rev-parse", "HEAD"))

    def test_nothing_to_do_is_clean(self) -> None:
        report = yap_sync.sync_repo(self.repo, run_tests=False, quiet=True)
        self.assertFalse(report["committed"])
        self.assertFalse(report["pushed"])

    def test_install_and_uninstall_post_commit_hook(self) -> None:
        result = yap_sync.install_hook(self.repo)
        self.assertEqual(result["status"], "installed")
        hook = Path(result["hook"])
        text = hook.read_text(encoding="utf-8")
        self.assertIn(yap_sync.HOOK_START, text)
        self.assertIn("YAP_SYNC_ACTIVE", text)
        self.assertIn("sync --quiet --repo", text)
        self.assertEqual(text.count(yap_sync.HOOK_START), 1)
        again = yap_sync.install_hook(self.repo)
        self.assertEqual(again["status"], "installed")
        self.assertEqual(hook.read_text(encoding="utf-8").count(yap_sync.HOOK_START), 1)
        removed = yap_sync.install_hook(self.repo, uninstall=True)
        self.assertEqual(removed["status"], "removed")
        self.assertFalse(hook.exists())
        self.assertEqual(yap_sync.install_hook(self.repo, uninstall=True)["status"], "not_installed")

    def test_install_hook_keeps_an_existing_hook(self) -> None:
        git(self.repo, "config", "core.hooksPath", str(self.root / "no-hooks"))
        hooks_dir = yap_sync._hooks_dir(self.repo)
        hooks_dir.mkdir(parents=True, exist_ok=True)
        existing = hooks_dir / "post-commit"
        existing.write_text("#!/bin/sh\necho mine\n", encoding="utf-8")
        yap_sync.install_hook(self.repo)
        text = existing.read_text(encoding="utf-8")
        self.assertIn("echo mine", text)
        self.assertIn(yap_sync.HOOK_START, text)
        yap_sync.install_hook(self.repo, uninstall=True)
        self.assertIn("echo mine", existing.read_text(encoding="utf-8"))

    def test_cmd_check_passes_on_valid_repo(self) -> None:
        rc = yap_sync.cmd_check(["--repo", str(self.repo), "--no-tests", "--quiet"])
        self.assertEqual(rc, 0)

    def test_sensitive_path_matcher(self) -> None:
        for bad in (".env", ".env.local", "keys/private.key", "certs/app.pem", ".obsidian/note.md", "private-skills/x/SKILL.md", "TRIGGERS.md"):
            self.assertTrue(yap_sync.is_sensitive(bad), bad)
        for ok in ("skills/demo/SKILL.md", "skills/no-rage-bait/templates/TRIGGERS.md", ".gitignore", "README.md"):
            self.assertFalse(yap_sync.is_sensitive(ok), ok)


if __name__ == "__main__":
    unittest.main()
