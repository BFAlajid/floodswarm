"""Serves the 3D page. python3 serve.py [port]    then open http://127.0.0.1:8123 in a browser.

three.js comes from the web. With a folder in NPM (npm install three@0.187.0 fflate@0.8.4 @fontsource/barlow @fontsource/barlow-semi-condensed) it comes from there."""

import http.server, os, re, sys, threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
NPM = os.environ.get("NPM")
DRAW = [
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
    "--ignore-gpu-blocklist",
]  # a browser that draws without a graphics card
KIND = {
    ".html": "text/html",
    ".js": "text/javascript",
    ".jpg": "image/jpeg",
    ".webp": "image/webp",
    ".json": "application/json",
    ".woff2": "font/woff2",
    ".css": "text/css",
}


class Page(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        p = self.path.split("?")[0].lstrip("/") or "index.html"
        for d in (HERE, *([Path(NPM) / "node_modules"] if NPM else [])):
            f = (d / p).resolve()
            if f.is_file() and f.is_relative_to(d):
                b = f.read_bytes()
                if NPM and f.suffix == ".html":
                    b = re.sub(
                        rb"https://cdn.jsdelivr.net/npm/(three|fflate|@fontsource/[a-z-]+)@[0-9.]+/", rb"/\1/", b
                    )
                self.send_response(200)
                self.send_header("content-type", KIND.get(f.suffix, "application/octet-stream"))
                self.send_header("content-length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                return
        self.send_response(404)
        self.end_headers()


def serve(port=0):
    """Starts in the background, gives back the address."""
    s = http.server.ThreadingHTTPServer(("127.0.0.1", port), Page)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_address[1]}/"


if __name__ == "__main__":
    print("open", serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8123))
    threading.Event().wait()
