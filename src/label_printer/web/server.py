"""What the page loads: its own files, served to this computer only (pywebview
runs it on 127.0.0.1)."""

from collections.abc import Callable
from pathlib import Path

STATIC = Path(__file__).parent / "static"
# Not from mimetypes: on Windows it asks the registry, where another program
# may have said that .js is plain text - and then the page doesn't run
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".ttf": "font/ttf",
    ".txt": "text/plain; charset=utf-8",
}
# 'unsafe-eval' is for pywebview, which runs its own code in the page with eval
POLICY = (
    "default-src 'none'; script-src 'self' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; "
    "font-src 'self'; img-src 'self' data:; connect-src 'self'"
)


class Server:
    """A WSGI app. ``theme()`` is "dark" or "light": the page is that from the
    first moment, so it doesn't flash."""

    def __init__(self, theme: Callable[[], str]):
        self.theme = theme

    def __call__(self, environ, start_response):
        status, headers, body = self._answer(environ)
        start_response(status, [*headers, ("Content-Length", str(len(body)))])
        return [body]

    def _answer(self, environ) -> tuple[str, list, bytes]:
        not_found = ("404 Not Found", [("Content-Type", "text/plain")], b"not found")
        # Another web page can't reach this one under a name of its own
        if environ.get("HTTP_HOST", "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return not_found
        path = environ.get("PATH_INFO", "/").lstrip("/") or "index.html"
        file = (STATIC / path).resolve()
        if not file.is_relative_to(STATIC.resolve()) or not file.is_file() or file.suffix not in TYPES:
            return not_found
        content = file.read_bytes()
        if path == "index.html":
            content = content.replace(b'data-theme="light"', f'data-theme="{self.theme()}"'.encode(), 1)
        headers = [
            ("Content-Type", TYPES[file.suffix]),
            ("Cache-Control", "no-store"),
            ("Content-Security-Policy", POLICY),
            ("X-Content-Type-Options", "nosniff"),
        ]
        return "200 OK", headers, content
