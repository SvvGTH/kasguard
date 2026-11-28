"""Cible de test locale, contrôlée par l'équipe (on ne teste JAMAIS un site tiers).

Volontairement mal configurée : en-têtes de sécurité manquants, cookie sans Secure/HttpOnly,
bannière serveur qui révèle la version. Sert aussi le jeton de contrôle /.well-known/kasguard.txt.
"""
from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def make_handler(token: str, hardened: bool):
    class Handler(BaseHTTPRequestHandler):
        server_version = "Apache/2.4.49"   # version vulnérable connue, pour la démo
        sys_version = ""

        def log_message(self, *a):         # silence
            pass

        def do_GET(self):
            if self.path == "/.well-known/kasguard.txt":
                body = token.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
            else:
                body = b"<html><body>Banque Demo - preprod</body></html>"
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                if hardened:
                    self.send_header("Strict-Transport-Security", "max-age=31536000")
                    self.send_header("Content-Security-Policy", "default-src 'self'")
                    self.send_header("X-Frame-Options", "DENY")
                    self.send_header("X-Content-Type-Options", "nosniff")
                    self.send_header("Referrer-Policy", "no-referrer")
                    self.send_header("Set-Cookie", "session=abc; Secure; HttpOnly; SameSite=Strict")
                else:
                    self.send_header("Set-Cookie", "session=abc")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


def start(port: int = 0, token: str = "", hardened: bool = False):
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(token, hardened))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"
