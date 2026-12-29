import json
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import yap_autoupdate


def make_zip(path: Path, files: dict[str, str]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name, content in files.items():
            info = zipfile.ZipInfo(name)
            info.external_attr = 0o644 << 16
            zf.writestr(info, content)


class AutoUpdateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.install = self.root / "share" / "yap" / "app"
        self.state = self.root / "state"
        (self.install / "scripts").mkdir(parents=True)
        (self.install / "scripts" / "yap.py").write_text("old", encoding="utf-8")
        (self.install / "VERSION").write_text("old-version", encoding="utf-8")
        self.zip = self.root / "update.zip"
        self.sha_file = self.root / "sha.json"
        self.sha_file.write_text(json.dumps({"sha": "newsha1234567890"}), encoding="utf-8")
        make_zip(
            self.zip,
            {
                "yap-ubuntu/scripts/yap.py": (
                    "import os, pathlib, sys\n"
                    "p = pathlib.Path.cwd() / 'update-install-ran.txt'\n"
                    "p.write_text(' '.join(sys.argv[1:]) + '|' + os.environ.get('USERPROFILE', '') + '|' + os.environ.get('HOME', ''), encoding='utf-8')\n"
                    "raise SystemExit(0)\n"
                ),
                "yap-ubuntu/scripts/yap_tui.py": "pass\n",
                "yap-ubuntu/scripts/install_core.py": "pass\n",
                "yap-ubuntu/VERSION": "new-version\n",
            },
        )
        self.env = patch.dict(
            "os.environ",
            {
                "YAP_UPDATE_API": self.sha_file.as_uri(),
                "YAP_UPDATE_ARCHIVE": self.zip.as_uri(),
                "YAP_UPDATE_INTERVAL": "300",
            },
        )
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def args(self, *extra):
        return yap_autoupdate.parse_args(
            [
                "--quiet",
                "--force",
                "--repo", "arbhlabs/yap",
                "--branch", "ubuntu",
                "--install-dir", str(self.install),
                "--state-dir", str(self.state),
                "--home", str(self.home),
                *extra,
            ]
        )

    def test_init_records_branch_and_commit(self):
        rc = yap_autoupdate.run(self.args("--init"), self.home)
        self.assertEqual(rc, 0)
        state = json.loads((self.state / "autoupdate.json").read_text(encoding="utf-8"))
        self.assertEqual(state["branch"], "ubuntu")
        self.assertEqual(state["applied"], "newsha1234567890")

    def test_force_update_swaps_files_and_refreshes_rules(self):
        keep = self.home / "YapBrain" / "Rules" / "About me.md"
        keep.parent.mkdir(parents=True)
        keep.write_text("my notes", encoding="utf-8")
        rc = yap_autoupdate.run(self.args(), self.home)
        self.assertEqual(rc, 0)
        self.assertEqual((self.install / "VERSION").read_text(encoding="utf-8"), "new-version\n")
        marker = self.home / "update-install-ran.txt"
        self.assertTrue(marker.exists())
        self.assertEqual(marker.read_text(encoding="utf-8"), f"install --clients freebuff --brain markdown --profile-root {self.home}|{self.home}|{self.home}")
        self.assertEqual(keep.read_text(encoding="utf-8"), "my notes")
        state = json.loads((self.state / "autoupdate.json").read_text(encoding="utf-8"))
        self.assertEqual(state["applied"], "newsha1234567890")
        self.assertEqual(state["last_error"], "")

    def test_interval_skips_network_when_recent(self):
        self.state.mkdir(parents=True)
        (self.state / "autoupdate.json").write_text(
            json.dumps({"branch": "ubuntu", "applied": "old", "last_check": time.time()}),
            encoding="utf-8",
        )
        rc = yap_autoupdate.run(
            yap_autoupdate.parse_args(
                [
                    "--quiet",
                    "--branch", "ubuntu",
                    "--install-dir", str(self.install),
                    "--state-dir", str(self.state),
                    "--home", str(self.home),
                ]
            ),
            self.home,
        )
        self.assertEqual(rc, 0)
        self.assertEqual((self.install / "VERSION").read_text(encoding="utf-8"), "old-version")
        self.assertFalse((self.home / "update-install-ran.txt").exists())

    def test_path_traversal_archive_is_rejected(self):
        bad = self.root / "bad.zip"
        make_zip(
            bad,
            {
                "yap-ubuntu/scripts/yap.py": "pass\n",
                "yap-ubuntu/scripts/install_core.py": "pass\n",
                "yap-ubuntu/../evil.txt": "bad",
            },
        )
        with self.assertRaises(ValueError):
            yap_autoupdate.extract_verified(bad, self.root / "bad-extract")
        self.assertFalse((self.root / "evil.txt").exists())

    def test_failed_rules_refresh_keeps_previous_version(self):
        make_zip(
            self.zip,
            {
                "yap-ubuntu/scripts/yap.py": "raise SystemExit(3)\n",
                "yap-ubuntu/scripts/install_core.py": "pass\n",
                "yap-ubuntu/VERSION": "broken-version\n",
            },
        )
        rc = yap_autoupdate.run(self.args(), self.home)
        self.assertEqual(rc, 1)
        self.assertEqual((self.install / "VERSION").read_text(encoding="utf-8"), "old-version")
        state = json.loads((self.state / "autoupdate.json").read_text(encoding="utf-8"))
        self.assertNotEqual(state.get("applied"), "newsha1234567890")
        self.assertIn("failed", state.get("last_error", ""))

    def test_missing_install_dir_returns_error(self):
        args = self.args()
        args.install_dir = str(self.root / "missing")
        self.assertEqual(yap_autoupdate.run(args, self.home), 1)
        state = json.loads((self.state / "autoupdate.json").read_text(encoding="utf-8"))
        self.assertEqual(state.get("last_error"), "install folder missing")

    def test_offline_check_keeps_old_version_and_records_error(self):
        with patch.dict("os.environ", {"YAP_UPDATE_API": (self.root / "offline.json").as_uri()}):
            rc = yap_autoupdate.run(self.args(), self.home)
        self.assertEqual(rc, 0)
        self.assertEqual((self.install / "VERSION").read_text(encoding="utf-8"), "old-version")
        state = json.loads((self.state / "autoupdate.json").read_text(encoding="utf-8"))
        self.assertNotEqual(state.get("applied"), "newsha1234567890")
        self.assertTrue(state.get("last_error", "").startswith("check"))


if __name__ == "__main__":
    unittest.main()
