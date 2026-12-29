import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import install_core  # noqa: E402
import validate_skills  # noqa: E402


class SkillPacksTest(unittest.TestCase):
    def test_manifest_and_packs_validate(self) -> None:
        report = validate_skills.validate(ROOT)
        self.assertTrue(report["ok"], report["errors"])
        self.assertEqual(report["version"], (ROOT / "VERSION").read_text(encoding="utf-8").strip())
        names = {s["name"] for s in report["skills"]}
        self.assertEqual(len(names), 16)
        for required in ("consequences", "intuitivity", "no-rage-bait", "checkpoint-resume", "verify-before-done"):
            self.assertIn(required, names)
        self.assertEqual(report["packs"]["consequence"]["skills"], ["consequences"])
        self.assertEqual(len(report["packs"]["core"]["skills"]), 13)

    def test_new_skills_ship_with_their_support_files(self) -> None:
        for rel in (
            "skills/consequences/SKILL.md",
            "skills/consequences/README.md",
            "skills/consequences/templates/gate.sh",
            "skills/consequences/templates/CHECKLIST.md",
            "skills/consequences/templates/Scoreboard.md",
            "skills/intuitivity/SKILL.md",
            "skills/intuitivity/input.md",
            "skills/intuitivity/numbers.md",
            "skills/intuitivity/checklist.md",
            "skills/intuitivity/examples.md",
            "skills/no-rage-bait/SKILL.md",
            "skills/no-rage-bait/scripts/lint-reply.mjs",
            "skills/no-rage-bait/hooks/claude-code-stop.mjs",
            "skills/no-rage-bait/templates/TRIGGERS.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), rel)
        # The personal TRIGGERS.md must never be shipped, only the template.
        self.assertFalse((ROOT / "skills/no-rage-bait/TRIGGERS.md").exists())

    def test_install_all_packs_copies_whole_skill_folders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            args = install_core.parse_args(
                ["--profile-root", str(home), "--clients", "claude,codex,freebuff", "--brain", "markdown"]
            )
            report = install_core.run_install(args)
            self.assertEqual(report["status"], "ok", report)
            for base in (home / ".agents" / "skills", home / ".claude" / "skills"):
                self.assertEqual(len(list(base.glob("*/SKILL.md"))), 16, base)
                self.assertTrue((base / "consequences" / "templates" / "gate.sh").is_file())
                self.assertTrue((base / "consequences" / "templates" / "CHECKLIST.md").is_file())
                self.assertTrue((base / "no-rage-bait" / "scripts" / "lint-reply.mjs").is_file())
                self.assertTrue((base / "no-rage-bait" / "hooks" / "claude-code-stop.mjs").is_file())
                self.assertTrue((base / "no-rage-bait" / "templates" / "TRIGGERS.md").is_file())
                self.assertTrue((base / "intuitivity" / "input.md").is_file())
            gate = home / ".agents" / "skills" / "consequences" / "templates" / "gate.sh"
            if os.name != "nt":
                self.assertTrue(gate.stat().st_mode & stat.S_IXUSR, "gate.sh should stay executable")

    def test_packs_filter_installs_only_selected_packs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            args = install_core.parse_args(
                [
                    "--profile-root",
                    str(home),
                    "--clients",
                    "codex,claude",
                    "--brain",
                    "markdown",
                    "--packs",
                    "core,consequence",
                ]
            )
            report = install_core.run_install(args)
            self.assertEqual(report["status"], "ok", report)
            installed = {p.name for p in (home / ".agents" / "skills").iterdir()}
            self.assertEqual(len(installed), 14)
            self.assertIn("consequences", installed)
            self.assertIn("checkpoint-resume", installed)
            self.assertNotIn("intuitivity", installed)
            self.assertNotIn("no-rage-bait", installed)
            self.assertTrue((home / ".agents" / "skills" / "consequences" / "templates" / "gate.sh").is_file())

    def test_unknown_pack_is_rejected_before_changes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            args = install_core.parse_args(
                ["--profile-root", str(home), "--clients", "codex", "--brain", "none", "--packs", "nope"]
            )
            report = install_core.run_install(args)
            self.assertEqual(report["status"], "error")
            self.assertTrue(any("nope" in f["error"] for f in report["failed"]))
            self.assertFalse((home / ".agents").exists())

    def test_manifest_version_matches_release(self) -> None:
        manifest = json.loads((ROOT / "skills-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], install_core.VERSION)
        self.assertEqual(manifest["version"], json.loads((ROOT / "package.json").read_text(encoding="utf-8"))["version"])


if __name__ == "__main__":
    unittest.main()
