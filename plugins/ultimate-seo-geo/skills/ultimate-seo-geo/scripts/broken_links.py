#!/usr/bin/env python3
"""
Check for broken links on a web page (or across an entire site).

Crawls all links (internal + external) on a page, checks HTTP status.
Reports broken (4xx/5xx), redirected (3xx), soft 404s, and timeout links.

Also requests each <img> on the page and reports the ones that fail to load
(404, 410 or an unreachable host) under "images". Broken images are a separate
tally: they are not counted in "broken" or "summary". --no-images skips them.

Usage:
    python broken_links.py https://example.com
    python broken_links.py https://example.com --json
    python broken_links.py https://example.com --internal-only
    python broken_links.py https://example.com --crawl --depth 2
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin, urlparse

from url_safety import REFUSAL_STATUSES, is_crawlable_href, is_refusal  # noqa: F401 (REFUSAL_STATUSES re-exported)

try:
    import requests
except ImportError:
    print("Error: requests library required. Install with: pip install requests")
    sys.exit(1)

try:
    from bs4 import BeautifulSoup
except ImportError:
    print("Error: beautifulsoup4 library required. Install with: pip install beautifulsoup4")
    sys.exit(1)


HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; UltimateSEO/1.8)"}

SOFT_404_TITLE_SIGNALS = [
    "page not found", "404", "not found", "no longer available",
    "does not exist", "doesn't exist", "has been removed",
    "page has moved", "no results found",
]


def extract_links(html: str, base_url: str) -> list:
    """Extract all links from HTML content."""
    soup = BeautifulSoup(html, "html.parser")
    links = []
    seen = set()

    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()

        # Skip anchors, javascript, mailto, tel
        if not is_crawlable_href(href):
            continue

        absolute = urljoin(base_url, href)
        if absolute in seen:
            continue
        seen.add(absolute)

        anchor_text = tag.get_text(strip=True)[:80] or "[no text]"
        links.append({
            "url": absolute,
            "anchor_text": anchor_text,
            "is_internal": urlparse(absolute).netloc == urlparse(base_url).netloc,
        })

    return links


IMAGE_LEARN_MORE = "https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/img"
# Images checked per page: a gallery page can hold hundreds, and each is one request.
MAX_IMAGES_PER_PAGE = 60


def _srcset_first(value: str) -> str:
    """The first URL of a srcset ("a.jpg 1x, b.jpg 2x" -> "a.jpg")."""
    first = (value or "").strip().split(",")[0].strip()
    return first.split()[0] if first else ""


def extract_images(html: str, base_url: str) -> list:
    """Every image the page asks a browser to load: <img src>, else its lazy-load or srcset URL.

    data: URIs and empty sources are skipped: there is nothing to request.
    """
    soup = BeautifulSoup(html, "html.parser")
    images, seen = [], set()
    for tag in soup.find_all("img"):
        src = (tag.get("src") or "").strip()
        if not src or src.startswith("data:"):
            # Lazy-loaded: the real address sits in a data attribute or the srcset.
            src = ((tag.get("data-src") or tag.get("data-lazy-src") or "").strip()
                   or _srcset_first(tag.get("srcset") or tag.get("data-srcset") or ""))
        if not src or src.startswith(("data:", "blob:", "javascript:", "about:")):
            continue
        absolute = urljoin(base_url, src)
        if urlparse(absolute).scheme not in ("http", "https") or absolute in seen:
            continue
        seen.add(absolute)
        images.append({
            "url": absolute,
            "anchor_text": (tag.get("alt") or "").strip()[:80],
            "is_internal": urlparse(absolute).netloc == urlparse(base_url).netloc,
        })
    return images


def is_broken_image(result: dict) -> bool:
    """Gone for certain: the address answers 404 or 410, or the host cannot be reached.

    Anything else (a refusal, a 5xx, a timeout) may be the server turning a
    crawler away, so it is left unverified instead of called broken.
    """
    return result.get("status") in (404, 410) or result.get("error") == "connection_failed"


def _check_image(image: dict, timeout: int) -> dict:
    """One image's status. A HEAD that says 404 or 410 is confirmed with a GET: some image
    services answer HEAD wrongly, and a browser only ever sends GET."""
    result = check_link(image, timeout, detect_soft_404=False)
    if result.get("status") in (404, 410):
        try:
            resp = requests.get(image["url"], timeout=timeout, headers=HEADERS,
                                allow_redirects=True, verify=False, stream=True)
            result["status"] = resp.status_code
            resp.close()
        except requests.exceptions.RequestException:
            result["status"], result["error"] = None, "unconfirmed"
    return result


def check_images(images: list, timeout: int = 10, max_workers: int = 10, found_on: str = "") -> dict:
    """{checked, broken, unverified, skipped} for a page's images. Shown in the report, never scored."""
    out = {"checked": 0, "broken": [], "unverified": [], "skipped": max(0, len(images) - MAX_IMAGES_PER_PAGE)}
    batch = images[:MAX_IMAGES_PER_PAGE]
    if not batch:
        return out
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(lambda image: _check_image(image, timeout), batch))
    for result in results:
        out["checked"] += 1
        if found_on:
            result["found_on"] = found_on
        if is_broken_image(result):
            out["broken"].append(result)
        elif result.get("error") or (result.get("status") or 0) >= 400:
            out["unverified"].append(result)
    return out


def _broken_image_issue(broken: list, pages: int = 1) -> dict:
    def describe(image):
        status = f"HTTP {image['status']}" if image.get("status") else "host unreachable"
        where = f" on {image['found_on']}" if image.get("found_on") and pages > 1 else ""
        return f"{image['url']} -> {status}{where}"
    scope = f" across {pages} pages" if pages > 1 else ""
    return {
        "code": "broken-images",
        "severity": "medium",
        "lane": "Auto",
        "finding": f"{len(broken)} image{'' if len(broken) == 1 else 's'} fail to load{scope}",
        "evidence": _examples(broken, describe),
        "impact": "Each leaves a visible gap on the page, and an image that does not load cannot rank in image search.",
        "fix": "Correct each image's address or restore the file; remove the tag if the image is gone for good.",
        "confidence": "Confirmed",
        "falsifiability": "Wrong if the image shows in a browser: some image hosts answer crawlers differently.",
        "learn_more": IMAGE_LEARN_MORE,
    }


def is_redirect_chain(link_result: dict) -> bool:
    """True when a checked link travelled through more than one redirect hop.

    `check_link` initialises "redirect" to None on every result, so the {}
    default of `.get("redirect", {})` was never reached: the call returned None
    and chaining `.get("hops", 0)` onto it raised AttributeError on the first
    link that was not redirected.
    """
    return (link_result.get("redirect") or {}).get("hops", 0) > 1


def _broken_issue(broken: list, finding: str) -> dict:
    """The broken-links finding, naming the links: a Critical with no evidence cannot be acted on."""
    shown = []
    for link in broken[:5]:
        status = f"HTTP {link['status']}" if link.get("status") else (link.get("error") or "no response")
        text = (link.get("anchor_text") or "").strip()[:40]
        anchor = f' ("{text}")' if text else ""
        shown.append(f"{link['url']}{anchor} -> {status}")
    more = f"; and {len(broken) - 5} more" if len(broken) > 5 else ""
    return {
        "severity": "critical",
        "lane": "Auto",
        "finding": finding,
        "evidence": "; ".join(shown) + more,
        "impact": "Visitors and crawlers hit dead ends, and the links pass no value to their targets.",
        "fix": "Point each link at the live URL, or remove it. If the target moved, link to its new address directly.",
        "confidence": "Confirmed",
        "falsifiability": "Wrong if the target answers 200 to a normal browser: some hosts refuse crawlers.",
    }


def is_refused(link: dict) -> bool:
    """The host refused the crawler: unverified, not broken (the rule lives in url_safety.is_refusal)."""
    return is_refusal(link.get("status"), bool(link.get("is_internal")))


def _refused_issue(refused: list) -> dict:
    shown = "; ".join(f"{link['url']} -> HTTP {link['status']}" for link in refused[:5])
    more = f"; and {len(refused) - 5} more" if len(refused) > 5 else ""
    return {
        "severity": "info",
        "kind": "data_gap",
        "finding": f"{len(refused)} link(s) could not be verified: the server refused the crawler",
        "evidence": shown + more,
        "fix": "Open each in a browser. A page that loads there is fine; only then treat a failure as a broken link.",
        "confidence": "Confirmed",
    }


def _examples(links: list, describe) -> str:
    shown = "; ".join(describe(link) for link in links[:5])
    return shown + (f"; and {len(links) - 5} more" if len(links) > 5 else "")


def _soft_404_issue(links: list, finding: str) -> dict:
    return {
        "severity": "medium",
        "finding": finding,
        "evidence": _examples(links, lambda l: f"{l['url']} -> HTTP {l.get('status')}"),
        "fix": "Make each missing page answer 404 or 410, or 301 it to the closest live page; "
               "then point the links at the live URL.",
        "confidence": "Likely",
        "falsifiability": "Wrong if the page has real content that merely mentions 'not found'.",
    }


def _timeout_issue(links: list, finding: str) -> dict:
    return {
        "severity": "medium",
        "finding": finding,
        "evidence": _examples(links, lambda l: f"{l['url']} ({l.get('error') or 'no response'})"),
        "fix": "Open each in a browser. If it is slow for people too, fix the server response time; "
               "if it loads, re-run with a longer --timeout before acting.",
        "confidence": "Hypothesis",
    }


def _chain_issue(links: list, finding: str) -> dict:
    def describe(link):
        r = link.get("redirect") or {}
        codes = ", ".join(str(c) for c in r.get("codes") or [])
        return f"{link['url']} -> {r.get('to', '?')} ({r.get('hops', '?')} hops: {codes})"
    return {
        "severity": "medium",
        "lane": "Auto",
        "finding": finding,
        "evidence": _examples(links, describe),
        "fix": "Change each link to point straight at its final URL, and collapse the server "
               "redirects so any old URL takes one hop.",
        "confidence": "Confirmed",
    }


def _issue_text(issue) -> str:
    if not isinstance(issue, dict):
        return issue
    icon = {"critical": "🔴", "medium": "⚠️"}.get(issue.get("severity"), "ℹ️")
    return f"{icon} {issue['finding']}"


def check_link(link: dict, timeout: int = 10, detect_soft_404: bool = True) -> dict:
    """Check a single link's HTTP status, including soft 404 detection."""
    url = link["url"]
    result = {
        **link, "status": None, "error": None, "redirect": None,
        "response_time_ms": None, "soft_404": False,
    }

    try:
        use_get = detect_soft_404 and link.get("is_internal", False)
        if use_get:
            resp = requests.get(url, timeout=timeout, headers=HEADERS,
                                allow_redirects=True, verify=False, stream=True)
        else:
            resp = requests.head(url, timeout=timeout, headers=HEADERS,
                                 allow_redirects=True, verify=False)
            if resp.status_code == 405:
                resp = requests.get(url, timeout=timeout, headers=HEADERS,
                                    allow_redirects=True, verify=False, stream=True)

        result["status"] = resp.status_code
        result["response_time_ms"] = round(resp.elapsed.total_seconds() * 1000)

        if resp.history:
            result["redirect"] = {
                "from": url,
                "to": resp.url,
                "hops": len(resp.history),
                "codes": [r.status_code for r in resp.history],
            }

        if (
            detect_soft_404
            and resp.status_code == 200
            and "text/html" in resp.headers.get("content-type", "")
        ):
            try:
                body_lower = resp.text[:5000].lower() if hasattr(resp, "text") else ""
                title_match = re.search(r"<title[^>]*>(.*?)</title>", body_lower)
                if title_match:
                    title_text = title_match.group(1)
                    for signal in SOFT_404_TITLE_SIGNALS:
                        if signal in title_text:
                            result["soft_404"] = True
                            break
            except Exception:
                pass

    except requests.exceptions.Timeout:
        result["error"] = "timeout"
    except requests.exceptions.ConnectionError:
        result["error"] = "connection_failed"
    except requests.exceptions.TooManyRedirects:
        result["error"] = "too_many_redirects"
    except requests.exceptions.RequestException as e:
        result["error"] = str(e)[:100]

    return result


def probe_missing_page(url: str, timeout: int = 10) -> dict | None:
    """Request a URL that cannot exist on the site. A 200 answer means unknown URLs
    are soft 404s: error pages that can be indexed. Returns an issue, or None."""
    import uuid
    parsed = urlparse(url)
    probe = f"{parsed.scheme}://{parsed.netloc}/seo-audit-missing-{uuid.uuid4().hex[:10]}/"
    try:
        resp = requests.get(probe, timeout=timeout, headers=HEADERS, allow_redirects=True, verify=False)
    except requests.exceptions.RequestException:
        return None
    if resp.status_code != 200:
        return None
    landed = f" (it redirects to {resp.url})" if getattr(resp, "history", None) else ""
    return {
        "code": "soft-404-unknown-urls",
        "severity": "high",
        "finding": "Unknown URLs return HTTP 200 instead of 404 (soft 404s): error pages can be indexed and waste crawl budget",
        "evidence": f"GET {probe} → {resp.status_code}{landed}",
        "fix": "Return a 404 (or 410) status for URLs that do not exist; keep the friendly error page as the body.",
        "confidence": "Confirmed",
    }


def check_broken_links(url: str, internal_only: bool = False,
                       max_workers: int = 10, timeout: int = 10, images: bool = True) -> dict:
    """
    Check all links on a page for broken links.

    Args:
        url: Page URL to check
        internal_only: Only check internal links
        max_workers: Concurrent request threads
        timeout: Per-request timeout in seconds

    Returns:
        Dictionary with all link check results
    """
    result = {
        "page_url": url,
        "total_links": 0,
        "checked": 0,
        "broken": [],
        "redirected": [],
        "timeout": [],
        "refused": [],
        "soft_404s": [],
        "healthy": 0,
        "summary": {},
        "images": {"checked": 0, "broken": [], "unverified": [], "skipped": 0},
        "issues": [],
        "error": None,
    }

    try:
        resp = requests.get(url, timeout=15, headers=HEADERS)
        if resp.status_code != 200:
            result["error"] = f"Failed to fetch page: HTTP {resp.status_code}"
            return result
        html = resp.text
    except requests.exceptions.RequestException as e:
        result["error"] = f"Failed to fetch page: {e}"
        return result

    probe = probe_missing_page(url, timeout)
    if probe:
        result["issues"].append(probe)

    links = extract_links(html, url)
    if internal_only:
        links = [l for l in links if l["is_internal"]]

    result["total_links"] = len(links)

    # Images are a separate tally: they never enter "broken" or "summary", which the score reads.
    if images:
        result["images"] = check_images(extract_images(html, url), timeout, max_workers)
        if result["images"]["broken"]:
            result["issues"].append(_broken_image_issue(result["images"]["broken"]))

    if not links:
        # Usually a JavaScript-rendered page: the raw HTML holds no anchors to check.
        result["issues"].append({
            "code": "no-links-found-on-page",
            "severity": "info",
            "kind": "data_gap",
            "finding": "No links found in the page's HTML, so no links were checked",
            "evidence": f"0 {'internal ' if internal_only else ''}<a href> links in the response from {url}",
            "fix": "If the page shows links in a browser, they are added by JavaScript: "
                   "re-run generate_report.py with --render always to check them.",
            "confidence": "Confirmed",
        })
        return result

    checked = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(check_link, link, timeout): link for link in links}
        for future in as_completed(futures):
            checked.append(future.result())

    result["checked"] = len(checked)

    for link in checked:
        status = link["status"]

        if link["error"]:
            if link["error"] == "timeout":
                result["timeout"].append(link)
            else:
                result["broken"].append(link)
        elif link.get("soft_404"):
            result["soft_404s"].append(link)
        elif is_refused(link):
            result["refused"].append(link)
        elif status and status >= 400:
            result["broken"].append(link)
        elif link["redirect"]:
            result["redirected"].append(link)
        else:
            result["healthy"] += 1

    result["summary"] = {
        "total": result["total_links"],
        "healthy": result["healthy"],
        "broken": len(result["broken"]),
        "redirected": len(result["redirected"]),
        "timeout": len(result["timeout"]),
        "soft_404s": len(result["soft_404s"]),
        "refused": len(result["refused"]),
    }

    if result["broken"]:
        result["issues"].append(_broken_issue(result["broken"], f"{len(result['broken'])} broken link(s) found"))
    if result["refused"]:
        result["issues"].append(_refused_issue(result["refused"]))
    if result["soft_404s"]:
        result["issues"].append(_soft_404_issue(
            result["soft_404s"],
            f"{len(result['soft_404s'])} soft 404(s) found (page returns 200 but shows 'not found')"))
    if result["timeout"]:
        result["issues"].append(_timeout_issue(result["timeout"], f"{len(result['timeout'])} link(s) timed out"))
    if result["redirected"]:
        chains = [l for l in result["redirected"] if is_redirect_chain(l)]
        if chains:
            result["issues"].append(_chain_issue(chains, f"{len(chains)} redirect chain(s) detected (>1 hop)"))

    return result


def crawl_broken_links(start_url: str, max_depth: int = 2, max_pages: int = 50,
                       internal_only: bool = True, max_workers: int = 8,
                       timeout: int = 10, images: bool = True) -> dict:
    """
    Multi-page broken link scan: BFS-crawl the site and check all
    discovered links across multiple pages.
    """
    parsed = urlparse(start_url)
    domain = parsed.netloc

    result = {
        "start_url": start_url,
        "domain": domain,
        "pages_crawled": 0,
        "total_links_checked": 0,
        "broken": [],
        "soft_404s": [],
        "redirected_chains": [],
        "timeout": [],
        "refused": [],
        "summary": {},
        "images": {"checked": 0, "broken": [], "unverified": [], "skipped": 0},
        "issues": [],
        "error": None,
    }

    checked_images = set()
    visited_pages = set()
    checked_links = set()
    queue = [(start_url, 0)]
    all_broken = []
    all_soft_404s = []
    all_chains = []
    all_timeouts = []
    all_refused = []
    links_checked_count = 0
    healthy_count = 0
    broken_by_target = defaultdict(list)

    while queue and len(visited_pages) < max_pages:
        page_url, depth = queue.pop(0)
        if page_url in visited_pages or depth > max_depth:
            continue
        visited_pages.add(page_url)

        try:
            resp = requests.get(page_url, timeout=15, headers=HEADERS, allow_redirects=True)
            if resp.status_code != 200 or "text/html" not in resp.headers.get("content-type", ""):
                continue
            html = resp.text
        except requests.exceptions.RequestException:
            continue

        links = extract_links(html, resp.url)
        if internal_only:
            links = [l for l in links if l["is_internal"]]

        if images:
            new_images = [i for i in extract_images(html, resp.url) if i["url"] not in checked_images]
            checked_images.update(i["url"] for i in new_images)
            page_images = check_images(new_images, timeout, max_workers, found_on=page_url)
            for key in ("broken", "unverified"):
                result["images"][key].extend(page_images[key])
            result["images"]["checked"] += page_images["checked"]
            result["images"]["skipped"] += page_images["skipped"]

        new_links = [l for l in links if l["url"] not in checked_links]
        for l in new_links:
            checked_links.add(l["url"])

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(check_link, link, timeout): link for link in new_links}
            for future in as_completed(futures):
                link_result = future.result()
                links_checked_count += 1
                status = link_result["status"]

                link_result["found_on"] = page_url

                if link_result["error"]:
                    if link_result["error"] == "timeout":
                        all_timeouts.append(link_result)
                    else:
                        all_broken.append(link_result)
                        broken_by_target[link_result["url"]].append(page_url)
                elif link_result.get("soft_404"):
                    all_soft_404s.append(link_result)
                elif is_refused(link_result):
                    if link_result["url"] not in {r["url"] for r in all_refused}:
                        all_refused.append(link_result)
                elif status and status >= 400:
                    all_broken.append(link_result)
                    broken_by_target[link_result["url"]].append(page_url)
                elif is_redirect_chain(link_result):
                    all_chains.append(link_result)
                else:
                    healthy_count += 1

        for link in links:
            if (
                link["is_internal"]
                and link["url"] not in visited_pages
                and depth + 1 <= max_depth
            ):
                queue.append((link["url"], depth + 1))

    # Deduplicate broken by target URL
    seen_broken = set()
    unique_broken = []
    for b in all_broken:
        if b["url"] not in seen_broken:
            seen_broken.add(b["url"])
            b["linked_from"] = broken_by_target.get(b["url"], [b.get("found_on", "")])[:5]
            unique_broken.append(b)

    result["pages_crawled"] = len(visited_pages)
    result["total_links_checked"] = links_checked_count
    result["broken"] = unique_broken
    result["soft_404s"] = all_soft_404s
    result["refused"] = all_refused
    result["redirected_chains"] = all_chains
    result["timeout"] = all_timeouts
    result["summary"] = {
        "pages_crawled": len(visited_pages),
        "total_checked": links_checked_count,
        "healthy": healthy_count,
        "broken": len(unique_broken),
        "soft_404s": len(all_soft_404s),
        "redirect_chains": len(all_chains),
        "timeout": len(all_timeouts),
        "refused": len(all_refused),
    }

    if result["images"]["broken"]:
        result["issues"].append(_broken_image_issue(result["images"]["broken"], len(visited_pages)))
    if unique_broken:
        result["issues"].append(_broken_issue(
            unique_broken, f"{len(unique_broken)} unique broken link target(s) found across {len(visited_pages)} pages"))
    if all_refused:
        result["issues"].append(_refused_issue(all_refused))
    if all_soft_404s:
        result["issues"].append(_soft_404_issue(
            all_soft_404s, f"{len(all_soft_404s)} soft 404(s) — pages return 200 but show 'not found' content"))
    if all_chains:
        result["issues"].append(_chain_issue(all_chains, f"{len(all_chains)} redirect chain(s) with >1 hop"))
    if all_timeouts:
        result["issues"].append(_timeout_issue(all_timeouts, f"{len(all_timeouts)} link(s) timed out"))
    probe = probe_missing_page(start_url, timeout)
    if probe:
        result["issues"].append(probe)

    return result


def main():
    parser = argparse.ArgumentParser(description="Check for broken links on a page or site")
    parser.add_argument("url", help="Page URL to check")
    parser.add_argument("--json", "-j", action="store_true", help="Output as JSON")
    parser.add_argument("--internal-only", "-i", action="store_true",
                        help="Only check internal links")
    parser.add_argument("--crawl", action="store_true",
                        help="Multi-page crawl mode: BFS-crawl the site checking all links")
    parser.add_argument("--depth", "-d", type=int, default=2,
                        help="Max crawl depth for --crawl mode (default: 2)")
    parser.add_argument("--max-pages", "-m", type=int, default=50,
                        help="Max pages to crawl in --crawl mode (default: 50)")
    parser.add_argument("--workers", "-w", type=int, default=10,
                        help="Concurrent workers (default: 10)")
    parser.add_argument("--timeout", "-t", type=int, default=10,
                        help="Per-link timeout in seconds (default: 10)")
    parser.add_argument("--no-images", action="store_true",
                        help="Skip the broken-image check (links only)")

    args = parser.parse_args()

    if args.crawl:
        result = crawl_broken_links(
            args.url, max_depth=args.depth, max_pages=args.max_pages,
            internal_only=args.internal_only, max_workers=args.workers,
            timeout=args.timeout, images=not args.no_images,
        )
    else:
        result = check_broken_links(args.url, internal_only=args.internal_only,
                                    max_workers=args.workers, timeout=args.timeout,
                                    images=not args.no_images)

    if args.json:
        print(json.dumps(result, indent=2, default=str))
        return

    if result.get("error"):
        print(f"Error: {result['error']}")
        sys.exit(1)

    if args.crawl:
        print(f"Site-Wide Broken Link Scan — {result['domain']}")
        print("=" * 50)
        s = result["summary"]
        print(f"Pages crawled: {s['pages_crawled']} | Links checked: {s['total_checked']}")
        print(f"✅ Healthy: {s['healthy']} | 🔴 Broken: {s['broken']} | "
              f"⚠️ Soft 404s: {s['soft_404s']} | ⏱️ Timeout: {s['timeout']}")
    else:
        print(f"Broken Link Check — {result['page_url']}")
        print("=" * 50)
        s = result["summary"]
        print(f"Total: {s['total']} | ✅ Healthy: {s['healthy']} | "
              f"🔴 Broken: {s['broken']} | ↪️ Redirected: {s['redirected']} | "
              f"⚠️ Soft 404s: {s.get('soft_404s', 0)} | ⏱️ Timeout: {s['timeout']}")

    if result["broken"]:
        print(f"\n🔴 Broken Links:")
        for link in result["broken"]:
            status = link.get("status") or link.get("error")
            loc = "internal" if link.get("is_internal") else "external"
            print(f"  [{status}] ({loc}) {link['url']}")
            if link.get("anchor_text"):
                print(f"         anchor: \"{link['anchor_text']}\"")
            if link.get("linked_from"):
                for src in link["linked_from"][:3]:
                    print(f"         ← linked from {src}")

    images = result.get("images") or {}
    if images.get("checked"):
        print(f"\nImages checked: {images['checked']} | Broken: {len(images['broken'])} | "
              f"Not verified: {len(images['unverified'])}")
        for image in images["broken"]:
            print(f"  [{image.get('status') or 'unreachable'}] {image['url']}")

    if result.get("soft_404s"):
        print(f"\n⚠️ Soft 404s:")
        for link in result["soft_404s"]:
            print(f"  {link['url']}")

    redirected = result.get("redirected", result.get("redirected_chains", []))
    if redirected:
        chains = [l for l in redirected if is_redirect_chain(l)]
        if chains:
            print(f"\n⚠️ Redirect Chains (>1 hop):")
            for link in chains:
                r = link["redirect"]
                print(f"  {link['url']}")
                print(f"    → {r['to']} ({r['hops']} hops: {r.get('codes', [])})")

    if result.get("timeout"):
        print(f"\n⏱️ Timed Out:")
        for link in result["timeout"]:
            print(f"  {link['url']}")

    if result.get("issues"):
        print(f"\nIssues:")
        for issue in result["issues"]:
            print(f"  {_issue_text(issue)}")


if __name__ == "__main__":
    main()
