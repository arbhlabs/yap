"""Serve only the two guest assets, then close the local listener."""
import os
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class GuestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        assets = {"/": ("index.html", "text/html"), "/room.js": ("room.js", "text/javascript")}
        if self.path not in assets:
            self.send_error(404)
            return
        name, mime = assets[self.path]
        data = (Path(__file__).resolve().parents[1] / "guest" / name).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(data)
        if name == "room.js":
            self.server.loaded = True

    def log_message(self, *args):
        pass


def _has_desktop():
    if sys.platform.startswith("linux"):
        return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    return True


def open_lobby():
    if not _has_desktop():
        print("No desktop browser detected here. On an Ubuntu desktop, run: yap lobby")
        return 1
    with HTTPServer(("127.0.0.1", 0), GuestHandler) as server:
        server.timeout = 1
        server.loaded = False
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Opening VibeLobby. If needed, open {url} within 45 seconds.", flush=True)
        try:
            opened = webbrowser.open_new_tab(url)
        except Exception:
            opened = False
        if not opened:
            print(f"No browser opened. Open this address yourself within 45 seconds: {url}", flush=True)
        until = time.monotonic() + 45
        while not server.loaded and time.monotonic() < until:
            server.handle_request()
        if not server.loaded:
            print("No browser connected. Run yap lobby to try again.")
            return 1
    print("Leave in the browser to disconnect. Run yap lobby for another room.")
    return 0
