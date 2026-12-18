#!/usr/bin/env python3
"""Check that deployed fixtures behave like the local server before trusting a --base-url run.

For each case it requests the same paths from the local server and the deployed
site, without following redirects, and compares the status code, the redirect
target, and the SEO-relevant headers (X-Robots-Tag, Link). Origins are
normalised, so http://127.0.0.1:PORT/x and https://abeval-case.vercel.app/x
compare equal. Any difference would change what the agent sees, so this
exits non-zero on the first mismatch per case.

    python3 ab-eval/check_deploy.py --base-url 'https://abeval-{case}.vercel.app'
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))

import serve  # noqa: E402
from common import FIXTURES, list_cases  # noqa: E402

COMPARED_HEADERS = ("x-robots-tag", "link")
PROBES = ["/", "/does-not-exist/", "/does-not-exist", "/robots.txt", "/sitemap.xml"]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def fetch(url: str) -> tuple[int, dict]:
    req = urllib.request.Request(url, headers={"User-Agent": "ab-eval-check/1.0"})
    try:
        with _opener.open(req, timeout=20) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}


def paths_for(case: str) -> list[str]:
    """Every page, file and redirect source of the fixture, with and without trailing slashes."""
    site = FIXTURES / case / "site"
    cfg = serve.load_config(site)
    out = set(PROBES)
    for f in site.rglob("*"):
        if not f.is_file() or f.name in serve.HIDDEN or f.name == "404.html":
            continue
        rel = "/" + str(f.relative_to(site))
        if f.name == "index.html":
            d = rel[: -len("index.html")]
            out.update({d, d.rstrip("/") or "/"})
        else:
            out.add(rel)
    for rule in cfg.get("redirects", []):
        src = rule["source"].replace("(.*)", "example-item/")
        out.update({src, src.rstrip("/") or "/", src.rstrip("/") + "/"})
    return sorted(out)


def normalise(status: int, headers: dict, origin: str) -> dict:
    view = {"status": status}
    loc = headers.get("location")
    if loc:
        parts = urlsplit(loc)
        view["location"] = parts.path + (f"?{parts.query}" if parts.query else "") if parts.netloc else loc
    for h in COMPARED_HEADERS:
        if h in headers:
            view[h] = headers[h].replace(origin, "{BASE}")
    return view


def check_case(case: str, base_url: str) -> list[dict]:
    server = serve.start(case, 0)
    try:
        diffs = []
        for path in paths_for(case):
            local = normalise(*fetch(server.base_url + path), server.base_url)
            remote = normalise(*fetch(base_url.rstrip("/") + path), base_url.rstrip("/"))
            # Vercel answers a redirect with 308 + Location; treat 301/308 and 302/307 as the same kind.
            for v in (local, remote):
                v["status"] = {301: 308, 302: 307}.get(v["status"], v["status"])
            if local != remote:
                diffs.append({"path": path, "local": local, "deployed": remote})
        return diffs
    finally:
        serve.stop(server)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", required=True, help="URL template with {case}")
    ap.add_argument("--cases", default="all")
    args = ap.parse_args()
    cases = list_cases() if args.cases == "all" else args.cases.split(",")
    failed = False
    for case in cases:
        url = args.base_url.format(case=case)
        diffs = check_case(case, url)
        print(f"{case:16} {len(paths_for(case)):3} paths  " + ("OK" if not diffs else f"{len(diffs)} DIFFER"))
        for d in diffs:
            failed = True
            print(f"    {d['path']}\n      local:    {json.dumps(d['local'])}\n      deployed: {json.dumps(d['deployed'])}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
