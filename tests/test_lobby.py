import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import urlopen
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import yap
import yap_lobby


class LobbyTest(unittest.TestCase):
    def test_explicit_launch(self):
        with patch.object(yap_lobby, "open_lobby", return_value=0) as launch:
            self.assertEqual(yap.main(["lobby"]), 0)
            launch.assert_called_once()

    def test_guest_assets_only(self):
        with yap_lobby.HTTPServer(("127.0.0.1", 0), yap_lobby.GuestHandler) as server:
            url = f"http://127.0.0.1:{server.server_port}/"
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                with urlopen(url, timeout=3) as page:
                    self.assertIn(b"Join room", page.read())
                with self.assertRaises(HTTPError) as err:
                    urlopen(url + "scripts/yap.py", timeout=3)
                self.assertEqual(err.exception.code, 404)
                with urlopen(url + "room.js", timeout=3) as script:
                    self.assertNotIn(b"innerHTML", script.read())
            finally:
                server.shutdown()
                worker.join()

    def test_open_lobby_closes_after_browser_loads_guest(self):
        def fake_open(url):
            def fetch():
                urlopen(url, timeout=3).read()
                urlopen(url + "room.js", timeout=3).read()
            threading.Thread(target=fetch, daemon=True).start()
            return True

        with patch.object(yap_lobby, "_has_desktop", return_value=True), \
                patch.object(yap_lobby.webbrowser, "open_new_tab", side_effect=fake_open):
            self.assertEqual(yap_lobby.open_lobby(), 0)

    def test_open_lobby_skips_cleanly_without_desktop(self):
        with patch.object(yap_lobby, "_has_desktop", return_value=False), \
                patch.object(yap_lobby.webbrowser, "open_new_tab") as open_tab:
            self.assertEqual(yap_lobby.open_lobby(), 1)
            open_tab.assert_not_called()
