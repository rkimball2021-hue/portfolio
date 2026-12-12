"""Serve the generated site on localhost with Cloudflare Pages' clean URLs."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SITE = Path(__file__).resolve().parent / "site"


class PreviewHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE), **kwargs)

    def translate_path(self, path):
        local = Path(super().translate_path(path))
        if not local.suffix and local.with_suffix(".html").is_file():
            return str(local.with_suffix(".html"))
        return str(local)

    def send_error(self, code, message=None, explain=None):
        if code != 404 or not (SITE / "404.html").is_file():
            return super().send_error(code, message, explain)
        page = (SITE / "404.html").read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(page)


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 8000), PreviewHandler) as server:
        print("Preview at http://127.0.0.1:8000/")
        server.serve_forever()
