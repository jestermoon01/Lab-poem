#!/usr/bin/env python3
"""Local dead drop for the Kali VM.

Serves dash.css at the exact path the implant expects, on 127.0.0.1:8081, so
the implant resolves the C2 offline. Edit dash.css to rotate the C2 the way the
real dead drop is rotated (one word -> one byte).
"""
import http.server, socketserver
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = 8081
PATH = "/ejejejdfbbebe/nodejs.org/refs/heads/main/static/dash.css"


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path != PATH:
            self.send_error(404)
            return
        data = (ROOT / "dash.css").read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/css")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        print(f"[dropbox] GET {self.path} -> {len(data)} bytes", flush=True)


if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    print(f"[dropbox] serving {PATH} on 127.0.0.1:{PORT}", flush=True)
    socketserver.TCPServer(("127.0.0.1", PORT), H).serve_forever()
