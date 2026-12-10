#!/usr/bin/env python3
"""Serve or export an A/B-eval fixture site.

Each fixture site lives in ab-eval/fixtures/<case>/site/ and carries a
vercel.json with its redirects, headers and trailingSlash setting. This server
applies the same rules locally, so the site behaves the same here as it does
when deployed. Text files use the placeholder {{BASE}} for the site's own
origin; it is replaced when the file is served or exported.

    python3 ab-eval/serve.py saas-indexing --port 8801
    python3 ab-eval/serve.py saas-indexing --export dist/saas-indexing \
        --base-url https://abeval-saas-indexing.vercel.app
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import re
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

AB_ROOT = Path(__file__).resolve().parent
FIXTURES = AB_ROOT / "fixtures"
TEXT_SUFFIXES = {".html", ".xml", ".txt", ".json", ".css", ".js", ".md"}
PLACEHOLDER = "{{BASE}}"
HIDDEN = {"vercel.json"}


def load_config(site: Path) -> dict:
    cfg_path = site / "vercel.json"
    if not cfg_path.exists():
        return {}
    return json.loads(cfg_path.read_text(encoding="utf-8"))


def _source_regex(source: str) -> re.Pattern:
    # vercel.json uses path-to-regexp; the fixtures only need literal paths and "(.*)".
    pattern = re.escape(source).replace(re.escape("(.*)"), "(.*)")
    return re.compile(f"^{pattern}$")


def _same_path(a: str, b: str) -> bool:
    return a.rstrip("/") == b.rstrip("/") if a != "/" and b != "/" else a == b


def _matches(source: str, path: str) -> bool:
    if "(" in source:
        return bool(_source_regex(source).match(path))
    return source == path


def find_redirect(cfg: dict, path: str) -> tuple[str, int] | None:
    for rule in cfg.get("redirects", []):
        if _matches(rule["source"], path):
            return rule["destination"], 308 if rule.get("permanent", True) else 307
    return None


def extra_headers(cfg: dict, path: str) -> list[tuple[str, str]]:
    out = []
    for rule in cfg.get("headers", []):
        if _source_regex(rule["source"]).match(path):
            out.extend((h["key"], h["value"]) for h in rule["headers"])
    return out


def resolve(site: Path, cfg: dict, path: str) -> tuple[str, object]:
    """Return ("file", Path) | ("redirect"|"slash", (location, status)) | ("missing", None).

    Order follows Vercel (checked against real deploys with check_deploy.py): with
    trailingSlash, any path whose last segment has no dot first gets a 308 to the
    slash form, even when nothing exists there; then redirects (matched exactly), then
    the filesystem, then rewrites.
    """
    last = path.rsplit("/", 1)[-1]
    if cfg.get("trailingSlash") and not path.endswith("/") and "." not in last:
        return "slash", (path + "/", 308)
    redirect = find_redirect(cfg, path)
    if redirect:
        return "redirect", redirect
    rel = unquote(path).lstrip("/")
    parts = [p for p in rel.split("/") if p]
    if any(p.startswith(".") or p == ".." for p in parts) or (parts and parts[-1] in HIDDEN):
        return "missing", None
    target = (site / rel).resolve()
    if site.resolve() not in target.parents and target != site.resolve():
        return "missing", None
    if target.is_dir():
        index = target / "index.html"
        if not index.exists():
            return "missing", None
        return "file", index
    if target.is_file():
        return "file", target
    # Like Vercel, rewrites only apply when no file matched.
    for rule in cfg.get("rewrites", []):
        if _matches(rule["source"], path):
            dest = (site / rule["destination"].lstrip("/")).resolve()
            dest = dest / "index.html" if dest.is_dir() else dest
            if dest.is_file():
                return "file", dest
    return "missing", None


def render(file: Path, base_url: str) -> bytes:
    data = file.read_bytes()
    if file.suffix in TEXT_SUFFIXES:
        data = data.decode("utf-8").replace(PLACEHOLDER, base_url.rstrip("/")).encode("utf-8")
    return data


def content_type(file: Path) -> str:
    ctype = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
    if file.suffix in TEXT_SUFFIXES:
        ctype += "; charset=utf-8"
    return ctype


def make_handler(site: Path):
    """The handler reads the site origin from server.base_url, set once the port is bound."""
    cfg = load_config(site)

    class Handler(BaseHTTPRequestHandler):
        server_version = "ab-eval-fixture/1.0"

        def log_message(self, fmt, *args):  # keep test and run output quiet
            pass

        def _send(self, status: int, body: bytes, headers: list[tuple[str, str]]):
            self.send_response(status)
            for k, v in headers:
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass  # client stopped reading; nothing to do

        def do_GET(self):
            base_url = self.server.base_url
            path = urlsplit(self.path).path or "/"
            kind, value = resolve(site, cfg, path)
            headers = [(k, v.replace(PLACEHOLDER, base_url.rstrip("/"))) for k, v in extra_headers(cfg, path)]
            if kind == "slash":  # Vercel sends no custom headers on its trailing-slash redirect
                location, status = value
                self._send(status, b"", [("Location", base_url.rstrip("/") + location)])
            elif kind == "redirect":
                location, status = value
                if location.startswith("/"):
                    location = base_url.rstrip("/") + location
                self._send(status, b"", headers + [("Location", location)])
            elif kind == "file":
                self._send(200, render(value, base_url), headers + [("Content-Type", content_type(value))])
            else:
                page = site / "404.html"
                body = render(page, base_url) if page.exists() else b"Not found"
                self._send(404, body, headers + [("Content-Type", "text/html; charset=utf-8")])

        do_HEAD = do_GET

    return Handler


def start(case: str, port: int, host: str = "127.0.0.1", base_url: str | None = None) -> ThreadingHTTPServer:
    """Serve a fixture in a daemon thread (port 0 picks a free port); call stop(server) when done."""
    site = FIXTURES / case / "site"
    if not site.is_dir():
        raise SystemExit(f"No fixture site at {site}")
    server = ThreadingHTTPServer((host, port), make_handler(site))
    server.base_url = base_url or f"http://{host}:{server.server_address[1]}"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def stop(server: ThreadingHTTPServer) -> None:
    server.shutdown()
    server.server_close()


def export(case: str, out: Path, base_url: str) -> None:
    """Write the site with {{BASE}} filled in, ready to deploy (vercel.json kept)."""
    site = FIXTURES / case / "site"
    if out.exists():
        shutil.rmtree(out)
    for file in sorted(site.rglob("*")):
        if file.is_dir():
            continue
        dest = out / file.relative_to(site)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(render(file, base_url))  # vercel.json too: header values can carry {{BASE}}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case", help="fixture name under ab-eval/fixtures/")
    ap.add_argument("--port", type=int, default=8801)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--export", type=Path, help="write a deployable copy here instead of serving")
    ap.add_argument("--base-url", help="origin the site is reached at (required with --export)")
    args = ap.parse_args()
    if args.export:
        if not args.base_url:
            ap.error("--export needs --base-url")
        export(args.case, args.export, args.base_url)
        print(f"Exported {args.case} to {args.export} for {args.base_url}")
        return
    server = start(args.case, args.port, args.host, args.base_url)
    print(f"Serving {args.case} at http://{args.host}:{args.port}/  (Ctrl-C to stop)")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        stop(server)


if __name__ == "__main__":
    main()
