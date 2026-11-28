"""
The demo target: a small local web server run by the team ("Banque Démo - preprod"), deliberately misconfigured.
Agent Market never tests a third-party site. This one serves the ownership tokens of the demo missions.
"""
import threading
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKENS: deque = deque(maxlen=300)        # tokens of demo missions, served at /.well-known/kasguard.txt


class Handler(BaseHTTPRequestHandler):
    server_version = "Apache/2.4.49"      # a known vulnerable version, for the demo
    sys_version = ""

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/.well-known/kasguard.txt":
            body = "\n".join(TOKENS).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
        else:
            body = b"<html><body>Banque Demo - preprod</body></html>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.send_header("Set-Cookie", "session=abc")      # no Secure, no HttpOnly
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def start(port: int):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
