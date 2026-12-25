"""Local web server: serves the pitch view and passes API requests to web/api.py.

Run with: python3 -m web.server [port]
"""

import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from web import api

STATIC_DIR = Path(__file__).parent / "static"
STATIC_FILES = {
    "/": ("index.html", "text/html"),
    "/index.html": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}
LOCK = threading.Lock()  # requests are threaded, matches are mutable


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, content_type: str, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload):
        self._send(json.dumps(payload).encode("utf-8"), "application/json", status)

    def log_message(self, fmt, *args):
        pass

    def do_GET(self):
        if self.path in STATIC_FILES:
            filename, content_type = STATIC_FILES[self.path]
            self._send((STATIC_DIR / filename).read_bytes(), content_type)
        else:
            self._send_json(*api.handle(self.path))

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
        except ValueError as error:
            self._send_json(400, {"error": str(error)})
            return
        with LOCK:
            response = api.handle(self.path, body)
        self._send_json(*response)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8420
    server = ThreadingHTTPServer(("localhost", port), Handler)
    print(f"Motor de meci pornit -> http://localhost:{port}")
    print("Apasa Ctrl+C pentru oprire.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nOprit.")


if __name__ == "__main__":
    main()
