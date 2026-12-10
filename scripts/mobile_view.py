#!/usr/bin/env python3
"""Mobile view: what a phone-sized browser shows, and whether it matches desktop.

Google indexes the mobile version of every page. A raw-HTML crawl cannot see
layout, so this script renders each page in Chromium at a phone viewport
(390x844, touch, mobile user agent) and measures:

  * the viewport meta tag: missing, a fixed width, or zoom blocked;
  * horizontal overflow: the page is wider than the screen, and which element
    sticks out furthest;
  * tap targets: links, buttons and fields under 48x48 CSS px that also sit
    within 8px of another target (a link inside a sentence is exempt, as in
    WCAG 2.5.8);
  * small text: the share of visible text under 12px, and the size most of the
    text is set in;
  * mobile/desktop parity: a second render at 1366x768 with a desktop user
    agent, compared on words in the DOM, headings, internal links, JSON-LD
    types, title, canonical and robots meta.

    python scripts/mobile_view.py https://example.com/ --json
    python scripts/mobile_view.py https://example.com/ https://example.com/pricing --json
    python scripts/mobile_view.py https://example.com/ --screenshot phone.jpg
    python scripts/mobile_view.py https://example.com/ --no-parity --json
    python scripts/mobile_view.py https://example.com/ --graph site_graph.json --json

With --graph (a site_graph.py output) the check also renders one page from each
of the site's largest page types, up to --max-pages in all, so a fault in the
product or article template is seen and not only the homepage's. A finding seen
on several pages is reported once, with the pages it was seen on.

Display-only: the findings never move the Health Score. Needs Playwright:
pip install playwright && playwright install chromium. Without it the result is
{"measured": false, "error": ...}, never a pass.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from url_safety import validate_url  # noqa: E402

MOBILE = {
    "viewport": {"width": 390, "height": 844},
    "device_scale_factor": 1,
    "is_mobile": True,
    "has_touch": True,
    "user_agent": ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/131.0.0.0 Mobile Safari/537.36 UltimateSEO-MobileView"),
}
DESKTOP = {
    "viewport": {"width": 1366, "height": 768},
    "user_agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                   "Chrome/131.0.0.0 Safari/537.36 UltimateSEO-MobileView"),
}

TAP_MIN = 48            # CSS px, Google's long-standing guidance
TAP_GAP = 8             # CSS px between neighbouring targets
TAP_WCAG_MIN = 24       # WCAG 2.2 SC 2.5.8 (AA)
TAP_ISSUE_MIN = 5       # crowded small targets before a finding is raised...
TAP_ISSUE_SHARE = 0.10  # ...or this share of all targets
TAP_MEDIUM_SHARE = 0.25
TEXT_LEGIBLE_PX = 12    # Lighthouse's legacy font-size audit
TEXT_LEGIBLE_SHARE = 0.60
TEXT_BASE_PX = 16
OVERFLOW_TOLERANCE = 1  # px of sub-pixel rounding
PARITY_RATIO = 0.80     # mobile below this share of desktop is a gap
PARITY_MIN_WORDS = 100  # and at least this many words missing
PARITY_MIN_LINKS = 5
MAX_SAMPLE_PAGES = 5    # the audited page plus one page from each of the largest page types
TIME_BUDGET = 120       # seconds; no further page is started after this
SITEWIDE_SHARE = 0.8    # a finding on this share of the pages checked is site-wide...
SITEWIDE_MIN_PAGES = 3  # ...when at least this many pages were checked
BUDGET_ERROR = "Not rendered: the check's time budget ran out before this page."

LIMITS = [
    "One phone size (390x844) in Chromium; Safari on iOS and smaller or larger screens can differ.",
    "A sample, not the whole site: the audited page plus one page from each of the largest page types "
    "when a crawl is available, otherwise the audited page alone.",
    "The page is measured as loaded: content that appears after a tap, a scroll or a consent choice is not seen.",
    "Tap targets and text size are layout facts, not ranking signals; Google retired its mobile-friendly test in 2023.",
    "Parity compares two loads a moment apart, so rotating or personalised content shows as a small difference.",
]

# Runs in the page. Returns raw measurements only; every judgement is made in Python.
COLLECT_JS = r"""
() => {
  const vw = window.innerWidth;
  const doc = document.documentElement;
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) return false;
    const s = getComputedStyle(el);
    return s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.opacity || '1') > 0.05;
  };
  const describe = (el) => {
    let d = el.tagName.toLowerCase();
    if (el.id) d += '#' + el.id;
    const cls = (typeof el.className === 'string' ? el.className : '').trim().split(/\s+/).filter(Boolean).slice(0, 2);
    if (cls.length) d += '.' + cls.join('.');
    return d.slice(0, 80);
  };
  const clipped = (el) => {
    for (let p = el.parentElement; p && p !== document.body && p !== doc; p = p.parentElement) {
      const ox = getComputedStyle(p).overflowX;
      if (ox !== 'visible') return true;
    }
    return false;
  };

  // Viewport meta
  const vm = document.querySelector('meta[name="viewport" i]');

  // Horizontal overflow
  const scrollWidth = Math.max(doc.scrollWidth, document.body ? document.body.scrollWidth : 0);
  const offenders = [];
  if (scrollWidth > vw + 1) {
    for (const el of document.body.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (r.width <= 0 || r.height <= 0 || r.right <= vw + 1) continue;
      if (getComputedStyle(el).position === 'fixed' && r.left >= vw) continue;
      if (clipped(el)) continue;
      offenders.push({el: describe(el), right: Math.round(r.right), width: Math.round(r.width)});
    }
    offenders.sort((a, b) => b.right - a.right);
  }

  // Tap targets
  const sel = 'a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=link], [onclick]';
  // A link in running text, including one wrapped in <sup>, <span> or <cite> (a footnote marker).
  const inSentence = (el) => {
    if (el.tagName !== 'A') return false;
    let node = el;
    for (let depth = 0; depth < 4 && node && node.parentElement; depth++) {
      if (!getComputedStyle(node).display.startsWith('inline')) return false;
      for (const n of node.parentElement.childNodes) {
        if (n.nodeType === 3 && n.textContent.trim().length > 1) return true;
      }
      node = node.parentElement;
    }
    return false;
  };
  const targets = [];
  const seen = new Set();
  for (const el of document.querySelectorAll(sel)) {
    if (targets.length >= 600) break;
    if (!visible(el) || el.disabled) continue;
    if (el.closest('a[href], button') !== el && el.closest('a[href], button')) continue;  // nested: count the outer one
    const r = el.getBoundingClientRect();
    const key = [Math.round(r.left), Math.round(r.top + window.scrollY), Math.round(r.width), Math.round(r.height)].join(',');
    if (seen.has(key)) continue;
    seen.add(key);
    targets.push({
      el: describe(el),
      text: (el.innerText || el.getAttribute('aria-label') || el.value || '').trim().replace(/\s+/g, ' ').slice(0, 40),
      x: r.left, y: r.top + window.scrollY, w: r.width, h: r.height,
      inline: inSentence(el),
    });
  }

  // Text sizes (visible text only)
  const sizes = {};
  let total = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let checked = 0;
  for (let n = walker.nextNode(); n && checked < 20000; n = walker.nextNode()) {
    const len = n.textContent.trim().length;
    if (!len) continue;
    const p = n.parentElement;
    if (!p || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(p.tagName) || !visible(p)) continue;
    checked++;
    const px = Math.round(parseFloat(getComputedStyle(p).fontSize) * 10) / 10;
    sizes[px] = (sizes[px] || 0) + len;
    total += len;
  }

  // Content in the DOM (what Google can index, shown or not)
  const clone = document.body.cloneNode(true);
  clone.querySelectorAll('script, style, noscript, template, svg').forEach((e) => e.remove());
  const domWords = (clone.textContent || '').split(/\s+/).filter(Boolean).length;
  const visibleWords = (document.body.innerText || '').split(/\s+/).filter(Boolean).length;
  const host = location.hostname.replace(/^www\./, '');
  const links = new Set();
  for (const a of document.querySelectorAll('a[href]')) {
    try {
      const u = new URL(a.href, location.href);
      if (!/^https?:$/.test(u.protocol)) continue;
      if (u.hostname.replace(/^www\./, '') === host) links.add(u.origin.replace('//www.', '//') + u.pathname);
    } catch (e) { /* not a URL */ }
  }
  const types = new Set();
  const collect = (node) => {
    if (!node || typeof node !== 'object') return;
    if (Array.isArray(node)) return node.forEach(collect);
    const t = node['@type'];
    (Array.isArray(t) ? t : [t]).forEach((x) => typeof x === 'string' && types.add(x));
    if (node['@graph']) collect(node['@graph']);
  };
  for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
    try { collect(JSON.parse(s.textContent)); } catch (e) { /* invalid JSON-LD is another check's finding */ }
  }
  const meta = (n) => (document.querySelector('meta[name="' + n + '" i]') || {}).content || null;
  const canonical = document.querySelector('link[rel="canonical" i]');

  return {
    inner_width: vw,
    scroll_width: scrollWidth,
    viewport_meta: vm ? (vm.getAttribute('content') || '') : null,
    offenders: offenders.slice(0, 5),
    targets,
    text_sizes: sizes,
    text_chars: total,
    dom_words: domWords,
    visible_words: visibleWords,
    headings: document.querySelectorAll('h1, h2, h3, h4, h5, h6').length,
    h1: Array.from(document.querySelectorAll('h1')).map((h) => h.textContent.trim().replace(/\s+/g, ' ').slice(0, 120)),
    internal_links: Array.from(links).sort(),
    jsonld_types: Array.from(types).sort(),
    title: document.title || '',
    canonical: canonical ? canonical.href : null,
    robots: meta('robots'),
  };
}
"""


# ---------------------------------------------------------------------------
# Sampling (pure: tested without a browser)
# ---------------------------------------------------------------------------

def pick_sample(graph: dict, site_url: str, max_pages: int = MAX_SAMPLE_PAGES) -> list:
    """[(url, page_type | None)]: the audited URL, then one page from each of the largest page types.

    A page type stands in for a template. Types are taken largest first, with
    pages no rule could name ("generic") last; within a type the page of median
    length is taken, as the most ordinary one. Pages that redirect, did not
    answer 200 or carry noindex are left out. When there are fewer types than
    places, a second page is taken from each type in the same order.
    """
    from page_type_classifier import classify_page
    from site_graph import page_key

    home_key = page_key(site_url)
    pages = (graph or {}).get("pages") or {}
    home_type = None
    groups: dict = {}
    for key, page in pages.items():
        if not isinstance(page, dict) or not page.get("url"):
            continue
        label = (classify_page(page) or {}).get("label") or "generic"
        if key == home_key or page_key(page["url"]) == home_key:
            home_type = label
            continue
        if page.get("status") != 200 or page.get("redirected") or "noindex" in (page.get("robots_meta") or ""):
            continue
        groups.setdefault(label, []).append(page)
    sample = [(site_url, home_type)]
    for members in groups.values():
        members.sort(key=lambda p: (p.get("word_count") or 0, p["url"]))
    order = sorted(groups, key=lambda label: (label == "generic", -len(groups[label]), label))
    while len(sample) < max(1, max_pages) and any(groups[label] for label in order):
        for label in order:
            if len(sample) >= max_pages:
                break
            members = groups[label]
            if members:
                sample.append((members.pop(len(members) // 2)["url"], label))
    return sample


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def _collect(browser, url: str, profile: dict, timeout: int, screenshot: str | None = None) -> dict:
    context = browser.new_context(**profile)
    try:
        page = context.new_page()

        def _guard(route):
            if validate_url(route.request.url).ok:
                route.continue_()
            else:
                route.abort()

        page.route("**/*", _guard)
        response = page.goto(url, timeout=timeout * 1000, wait_until="load")
        try:  # late scripts and fonts; a page that never goes idle is still measured
            page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        final = validate_url(page.url)
        if not final.ok:
            return {"error": f"Rendered page redirected to unsafe URL: {final.reason}"}
        status = response.status if response else None
        if status and status >= 400:
            return {"error": f"HTTP {status}", "status": status, "final_url": page.url}
        raw = page.evaluate(COLLECT_JS)
        raw["status"] = status
        raw["final_url"] = page.url
        if screenshot:
            page.evaluate("window.scrollTo(0, 0)")
            page.screenshot(path=screenshot, type="jpeg", quality=60, full_page=False)
            raw["screenshot"] = screenshot
        return raw
    finally:
        context.close()


def _launch(pw):
    """Playwright's own Chromium, or the installed Google Chrome when that download is missing."""
    try:
        return pw.chromium.launch(headless=True)
    except Exception as exc:
        if "Executable doesn't exist" not in str(exc):
            raise
        try:
            return pw.chromium.launch(headless=True, channel="chrome")
        except Exception:
            raise RuntimeError("No browser to render with. Run: playwright install chromium "
                               "(or install Google Chrome)") from exc


def render_pages(urls: list, timeout: int = 30, compare: bool = True, screenshot: str | None = None,
                 delay: float = 0.0, budget: float = TIME_BUDGET) -> dict:
    """{"pages": [(url, mobile_raw, desktop_raw | None)], "error": str | None}.

    The first page is always rendered. A later page is not started once
    ``budget`` seconds have passed, and waits ``delay`` seconds first.
    """
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return {"pages": [], "error": "Playwright not installed. Install with: pip install playwright && "
                                      "playwright install chromium"}
    out = []
    started = time.monotonic()
    try:
        with sync_playwright() as pw:
            browser = _launch(pw)
            try:
                for i, url in enumerate(urls):
                    safe = validate_url(url)
                    if not safe.ok:
                        out.append((url, {"error": f"URL safety check failed: {safe.reason}"}, None))
                        continue
                    target = safe.normalized_url or url
                    if i and time.monotonic() - started > budget:
                        out.append((url, {"error": BUDGET_ERROR, "skipped": True}, None))
                        continue
                    if i and delay > 0:
                        time.sleep(delay)
                    try:
                        mobile = _collect(browser, target, MOBILE, timeout, screenshot if i == 0 else None)
                    except Exception as exc:
                        mobile = {"error": f"{type(exc).__name__}: {str(exc).splitlines()[0][:200]}"}
                    desktop = None
                    if compare and not mobile.get("error"):
                        try:
                            desktop = _collect(browser, target, DESKTOP, timeout)
                        except Exception as exc:
                            desktop = {"error": f"{type(exc).__name__}: {str(exc).splitlines()[0][:200]}"}
                    # A difference must show twice: a CDN can hand one load a stale or
                    # personalised copy, and that is not a mobile/desktop gap.
                    if desktop and not desktop.get("error") and parity(mobile, desktop)["gaps"]:
                        try:
                            again = parity(_collect(browser, target, MOBILE, timeout),
                                           _collect(browser, target, DESKTOP, timeout))["gaps"]
                        except Exception:
                            again = []
                        mobile["parity_confirmed"] = sorted(again)
                    out.append((url, mobile, desktop))
            finally:
                browser.close()
    except Exception as exc:  # the browser binary is missing or would not start
        return {"pages": out, "error": f"{type(exc).__name__}: {str(exc).splitlines()[0][:300]}"}
    return {"pages": out, "error": None}


# ---------------------------------------------------------------------------
# Judgement (pure: tested without a browser)
# ---------------------------------------------------------------------------

def parse_viewport(content: str | None) -> dict:
    """{"present", "content", "device_width", "fixed_width", "blocks_zoom", "problems"} for a viewport meta value."""
    if content is None:
        return {"present": False, "content": None, "device_width": False, "fixed_width": None,
                "blocks_zoom": False, "problems": ["missing"]}
    props = {}
    for part in re.split(r"[,;]", content):
        if "=" in part:
            k, v = part.split("=", 1)
            props[k.strip().lower()] = v.strip().lower()
    width = props.get("width")
    fixed = None
    if width and width != "device-width":
        try:
            fixed = int(float(width))
        except ValueError:
            fixed = None
    max_scale = None
    try:
        max_scale = float(props["maximum-scale"]) if "maximum-scale" in props else None
    except ValueError:
        pass
    blocks = props.get("user-scalable") in ("no", "0") or (max_scale is not None and max_scale < 2)
    problems = []
    if fixed is not None:
        problems.append("fixed_width")
    elif width != "device-width" and "initial-scale" not in props:
        problems.append("no_device_width")
    if blocks:
        problems.append("blocks_zoom")
    return {"present": True, "content": content, "device_width": width == "device-width", "fixed_width": fixed,
            "blocks_zoom": blocks, "problems": problems}


def _gap(a: dict, b: dict) -> float:
    """Distance in px between two rectangles; 0 when they touch or overlap."""
    dx = max(a["x"] - (b["x"] + b["w"]), b["x"] - (a["x"] + a["w"]), 0)
    dy = max(a["y"] - (b["y"] + b["h"]), b["y"] - (a["y"] + a["h"]), 0)
    return (dx * dx + dy * dy) ** 0.5


def tap_targets(targets: list) -> dict:
    """Counts of small and crowded tap targets, with examples.

    A target fails when it is under 48px in either dimension and another target
    sits within 8px of it: a small button alone in open space is still easy to
    hit. A link inside a sentence is exempt.
    """
    pool = [t for t in targets or [] if not t.get("inline")]
    small = [t for t in pool if min(t["w"], t["h"]) < TAP_MIN]
    crowded = [t for t in small if any(o is not t and _gap(t, o) < TAP_GAP for o in pool)]
    under_wcag = [t for t in pool if min(t["w"], t["h"]) < TAP_WCAG_MIN]
    examples = [{"element": t["el"], "text": t.get("text") or "", "size": f"{round(t['w'])}x{round(t['h'])}"}
                for t in sorted(crowded, key=lambda t: min(t["w"], t["h"]))[:5]]
    total = len(pool)
    return {"total": total, "inline_exempt": len(targets or []) - total, "small": len(small),
            "small_and_crowded": len(crowded), "under_24px": len(under_wcag),
            "share_failing": round(len(crowded) / total, 3) if total else 0.0, "examples": examples}


def text_sizes(sizes: dict, total: int) -> dict:
    """Share of visible text under 12px and under 16px, and the size most text is set in."""
    buckets = {float(k): int(v) for k, v in (sizes or {}).items()}
    total = total or sum(buckets.values())
    if not total:
        return {"chars": 0, "dominant_px": None, "share_under_12": 0.0, "share_under_16": 0.0, "legible_share": 1.0}
    under12 = sum(v for k, v in buckets.items() if k < TEXT_LEGIBLE_PX)
    under16 = sum(v for k, v in buckets.items() if k < TEXT_BASE_PX)
    dominant = max(buckets.items(), key=lambda kv: kv[1])[0]
    return {"chars": total, "dominant_px": dominant, "share_under_12": round(under12 / total, 3),
            "share_under_16": round(under16 / total, 3), "legible_share": round(1 - under12 / total, 3)}


def parity(mobile: dict, desktop: dict | None) -> dict:
    """What the mobile render lacks that the desktop render has. {"measured": False} without a desktop render."""
    if not desktop or desktop.get("error"):
        return {"measured": False, "reason": (desktop or {}).get("error") or "desktop render skipped", "gaps": []}
    m_links, d_links = set(mobile.get("internal_links") or []), set(desktop.get("internal_links") or [])
    m_types, d_types = set(mobile.get("jsonld_types") or []), set(desktop.get("jsonld_types") or [])
    m_words, d_words = mobile.get("dom_words") or 0, desktop.get("dom_words") or 0
    gaps = []
    if d_words and m_words < d_words * PARITY_RATIO and d_words - m_words >= PARITY_MIN_WORDS:
        gaps.append("words")
    missing_links = sorted(d_links - m_links)
    if d_links and len(m_links) < len(d_links) * PARITY_RATIO and len(missing_links) >= PARITY_MIN_LINKS:
        gaps.append("links")
    if d_types - m_types:
        gaps.append("structured_data")
    if (desktop.get("headings") or 0) and (mobile.get("headings") or 0) < desktop["headings"] * PARITY_RATIO:
        gaps.append("headings")
    for key in ("title", "canonical", "robots"):
        if (mobile.get(key) or "") != (desktop.get(key) or ""):
            gaps.append(key)
    seen_twice = mobile.get("parity_confirmed")
    unconfirmed = []
    if seen_twice is not None:
        unconfirmed = [g for g in gaps if g not in seen_twice]
        gaps = [g for g in gaps if g in seen_twice]
    return {
        "measured": True,
        "seen_once_only": unconfirmed,
        "words": {"mobile": m_words, "desktop": d_words},
        "visible_words": {"mobile": mobile.get("visible_words") or 0, "desktop": desktop.get("visible_words") or 0},
        "headings": {"mobile": mobile.get("headings") or 0, "desktop": desktop.get("headings") or 0},
        "internal_links": {"mobile": len(m_links), "desktop": len(d_links), "missing_on_mobile": missing_links[:10]},
        "jsonld_types": {"mobile": sorted(m_types), "desktop": sorted(d_types),
                         "missing_on_mobile": sorted(d_types - m_types)},
        "title": {"mobile": mobile.get("title") or "", "desktop": desktop.get("title") or ""},
        "canonical": {"mobile": mobile.get("canonical"), "desktop": desktop.get("canonical")},
        "robots": {"mobile": mobile.get("robots"), "desktop": desktop.get("robots")},
        "gaps": gaps,
    }


def analyse_page(url: str, mobile: dict, desktop: dict | None = None) -> dict:
    """One page's measurements, judged."""
    if mobile.get("error"):
        return {"page": url, "measured": False, "error": mobile["error"]}
    inner, scroll = mobile.get("inner_width") or 0, mobile.get("scroll_width") or 0
    overflow_px = max(0, scroll - inner)
    page = {
        "page": mobile.get("final_url") or url,
        "measured": True,
        "viewport": parse_viewport(mobile.get("viewport_meta")),
        "layout_width": inner,
        "overflow": {"overflows": overflow_px > OVERFLOW_TOLERANCE, "by_px": overflow_px if overflow_px > OVERFLOW_TOLERANCE else 0,
                     "content_width": scroll, "widest": mobile.get("offenders") or []},
        "tap_targets": tap_targets(mobile.get("targets")),
        "text": text_sizes(mobile.get("text_sizes"), mobile.get("text_chars") or 0),
        "parity": parity(mobile, desktop),
        "rendered_robots": mobile.get("robots"),
    }
    if mobile.get("screenshot"):
        page["screenshot"] = mobile["screenshot"]
    return page


def _issue(code: str, severity: str, finding: str, evidence: str, impact: str, fix: str, url: str, **extra) -> dict:
    issue = {"code": f"mobile_view.{code}", "severity": severity, "finding": finding, "evidence": evidence[:600],
             "impact": impact, "fix": fix, "confidence": "Confirmed", "lane": "Assisted", "url": url,
             "tags": ["technical", "mobile"]}
    issue.update(extra)
    return issue


_SEVERITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def build_issues(pages: list) -> list:
    """One finding per fault. With several pages checked, the same fault on several
    pages is one finding that carries the pages it was seen on."""
    measured = [p for p in pages if p.get("measured")]
    per_page = [(p, _page_issues(p)) for p in measured]
    for p, found in per_page:
        p["findings"] = [i["code"] for i in found]
    if len(measured) <= 1:
        return [i for _, found in per_page for i in found]
    checked = len(measured)
    by_code: dict = {}
    for _, found in per_page:
        for issue in found:
            by_code.setdefault(issue["code"], []).append(issue)
    merged = []
    for group in by_code.values():
        lead = min(group, key=lambda i: _SEVERITY_RANK.get(i["severity"], 9))  # the first page at the worst severity
        urls = [lead["url"]] + [i["url"] for i in group if i is not lead]
        issue = dict(lead)
        issue.pop("url")
        issue["finding"] = f"{lead['finding']} ({len(group)} of {checked} pages checked)"
        evidence = f"{lead['url']}: {lead['evidence']}"
        if len(urls) > 1:
            evidence += " Also on: " + ", ".join(urls[1:4]) + ("." if len(urls) <= 4 else f" and {len(urls) - 4} more.")
        issue["evidence"] = evidence[:900]
        issue["pages_affected"] = len(group)
        issue["pages_checked"] = checked
        issue["urls"] = urls[:5]
        if checked >= SITEWIDE_MIN_PAGES and len(group) / checked >= SITEWIDE_SHARE:
            issue["scope"] = "sitewide"
        merged.append(issue)
    return merged


def _page_issues(p: dict) -> list:
    issues = []
    url = p["page"]
    raw, rendered = p.get("raw_robots"), (p.get("rendered_robots") or "").lower()
    if raw is not None and "noindex" in rendered and "noindex" not in raw.lower():
        issues.append(_issue(
            "js_noindex", "high", "JavaScript adds noindex: the served HTML has none, the rendered page does",
            f"robots meta in the HTML: {raw or '(none)'}; after JavaScript runs: {p.get('rendered_robots')}",
            "Google renders the page and obeys the rendered noindex, so it drops the page from search "
            "while the source looks clean.",
            "Find the script that writes the robots meta tag and stop it adding noindex on pages meant to rank.", url))
    vp = p["viewport"]
    if "missing" in vp["problems"]:
        issues.append(_issue(
            "viewport-missing", "medium", "No viewport meta tag: phones lay the page out as a desktop page and shrink it",
            f"No <meta name=\"viewport\"> in the rendered page; Chromium laid it out {p['layout_width']}px wide on a 390px screen.",
            "Text and controls are shown at a fraction of their size, so visitors must pinch and pan.",
            'Add <meta name="viewport" content="width=device-width, initial-scale=1"> to the <head> of the shared layout.',
            url, lane="Auto",
            falsifiability="Wrong if the tag is present in the page a phone receives.",
            leading_indicator="The rendered layout width equals the screen width on re-run."))
    elif "fixed_width" in vp["problems"] or "no_device_width" in vp["problems"]:
        issues.append(_issue(
            "viewport-fixed-width", "medium", "The viewport meta tag does not use the device's width",
            f"content=\"{vp['content']}\"; Chromium laid the page out {p['layout_width']}px wide on a 390px screen.",
            "The page is laid out at one width and scaled to fit, so it is too small on phones or cut off.",
            'Set content="width=device-width, initial-scale=1".', url, lane="Auto",
            falsifiability="Wrong if the layout width equals the screen width at every phone size.",
            leading_indicator="The rendered layout width equals the screen width on re-run."))
    if "blocks_zoom" in vp["problems"]:
        issues.append(_issue(
            "viewport-blocks-zoom", "low", "The viewport meta tag stops visitors zooming in",
            f"content=\"{vp['content']}\"",
            "People with low vision cannot enlarge the text; it fails WCAG 1.4.4 (Resize Text). Not a ranking signal.",
            "Remove user-scalable=no and any maximum-scale below 5.", url, lane="Auto",
            falsifiability="Wrong if the tag is rewritten by script before the page is usable.",
            leading_indicator="Lighthouse accessibility audit meta-viewport passes."))
    of = p["overflow"]
    if of["overflows"] and "missing" not in vp["problems"]:
        widest = of["widest"][:3]
        names = ", ".join(f"{w['el']} (ends at {w['right']}px)" for w in widest) or "not identified"
        issues.append(_issue(
            "horizontal-overflow", "medium", f"The page is {of['by_px']}px wider than a phone screen and scrolls sideways",
            f"Content width {of['content_width']}px on a {p['layout_width']}px viewport. Sticking out furthest: {names}.",
            "Sideways scroll hides part of the content and makes the page feel broken; visitors leave.",
            "Constrain the named element: max-width:100% on images, video and embeds, overflow-x:auto on wide "
            "tables and code blocks, and no fixed pixel widths above the screen width.",
            url,
            falsifiability="Wrong if the overflow is a deliberate horizontal scroller the script did not recognise.",
            leading_indicator="Content width equals viewport width on re-run."))
    # Without a device-width viewport every size below is in desktop px, then shrunk
    # to fit: the viewport finding is the cause, and sizes read here would understate it.
    shrunk = p["layout_width"] > MOBILE["viewport"]["width"] + OVERFLOW_TOLERANCE
    tt = p["tap_targets"]
    if not shrunk and (tt["small_and_crowded"] >= TAP_ISSUE_MIN or (tt["total"] and tt["share_failing"] >= TAP_ISSUE_SHARE
                                                     and tt["small_and_crowded"] >= 2)):
        ex = " | ".join(f"{e['text'] or e['element']} ({e['size']})" for e in tt["examples"][:3])
        issues.append(_issue(
            "tap-targets", "medium" if tt["share_failing"] >= TAP_MEDIUM_SHARE else "low",
            f"{tt['small_and_crowded']} of {tt['total']} tap targets are under {TAP_MIN}px and within {TAP_GAP}px of another",
            f"{tt['small_and_crowded']} small and crowded; {tt['under_24px']} under {TAP_WCAG_MIN}px (WCAG 2.5.8 minimum). "
            f"Smallest: {ex}.",
            "A finger covers about 48px, so close, small targets get mis-tapped: wrong page, back button, lost visit.",
            f"Give links and buttons at least {TAP_MIN}px of height and width (padding counts) and {TAP_GAP}px between "
            "them. Navigation, footer link lists and icon rows are the usual place.",
            url, confidence="Likely",
            falsifiability="Wrong if the listed targets are hidden behind a menu or overlay on a real phone.",
            leading_indicator="Lighthouse accessibility audit target-size passes; the count here falls on re-run."))
    tx = p["text"]
    if shrunk:
        pass
    elif tx["chars"] and tx["legible_share"] < TEXT_LEGIBLE_SHARE:
        issues.append(_issue(
            "small-text", "medium", f"{round(tx['share_under_12'] * 100)}% of the text is under {TEXT_LEGIBLE_PX}px on a phone",
            f"{tx['chars']} characters of visible text; most of it is set in {tx['dominant_px']}px.",
            "Text under 12px cannot be read on a phone without zooming.",
            f"Set the body text to {TEXT_BASE_PX}px or more and keep captions and legal text at {TEXT_LEGIBLE_PX}px or more.",
            url,
            falsifiability="Wrong if the small text is decorative or belongs to an embedded widget.",
            leading_indicator="The share under 12px falls below 40% on re-run."))
    elif tx["chars"] and tx["dominant_px"] is not None and tx["dominant_px"] < TEXT_BASE_PX - 2:
        issues.append(_issue(
            "small-base-text", "low", f"Most text is set in {tx['dominant_px']}px on a phone; {TEXT_BASE_PX}px is the usual minimum",
            f"{round(tx['share_under_16'] * 100)}% of {tx['chars']} visible characters are under {TEXT_BASE_PX}px.",
            "Small body text is tiring to read on a phone. Not a ranking signal.",
            f"Raise the body font size to {TEXT_BASE_PX}px on small screens.", url, confidence="Likely",
            falsifiability="Wrong if the page is mostly navigation or captions with little running text.",
            leading_indicator="The dominant text size is 16px or more on re-run."))
    par = p["parity"]
    if par.get("measured") and par["gaps"]:
        gaps = par["gaps"]
        parts = []
        if "words" in gaps:
            parts.append(f"{par['words']['mobile']} words in the mobile DOM against {par['words']['desktop']} on desktop")
        if "links" in gaps:
            il = par["internal_links"]
            parts.append(f"{il['mobile']} internal links against {il['desktop']} (missing e.g. "
                         f"{', '.join(il['missing_on_mobile'][:3])})")
        if "structured_data" in gaps:
            parts.append("JSON-LD types missing on mobile: " + ", ".join(par["jsonld_types"]["missing_on_mobile"]))
        if "headings" in gaps:
            parts.append(f"{par['headings']['mobile']} headings against {par['headings']['desktop']}")
        for key in ("title", "canonical", "robots"):
            if key in gaps:
                parts.append(f"{key} differs: mobile \"{par[key]['mobile'] or ''}\" / desktop \"{par[key]['desktop'] or ''}\"")
        heavy = {"words", "links", "structured_data", "canonical", "robots"} & set(gaps)
        issues.append(_issue(
            "parity", "medium" if heavy else "low",
            "The mobile version carries less than the desktop version: " + ", ".join(g.replace("_", " ") for g in gaps),
            "; ".join(parts) + ".",
            "Google indexes only the mobile version, so content, links and structured data that exist only on "
            "desktop do not count.",
            "Serve the same content, links, structured data and meta tags at every width; hide with CSS if "
            "needed, do not leave it out of the mobile HTML.",
            url, confidence="Likely", lane="Human",
            falsifiability="Wrong if the difference is rotating or personalised content: run it again and compare.",
            leading_indicator="The mobile and desktop counts match on re-run."))
    return issues


def analyse(rendered: dict, page_types: dict | None = None, raw_robots: dict | None = None) -> dict:
    """The script's result from render_pages() output. page_types: {url: label} from pick_sample().
    raw_robots: {url: robots meta in the served HTML} from the crawl, to spot JavaScript that adds noindex."""
    if rendered.get("error") and not rendered.get("pages"):
        return {"measured": False, "error": rendered["error"], "issues": []}
    pages = []
    for url, mobile, desktop in rendered["pages"]:
        page = analyse_page(url, mobile, desktop)
        if (page_types or {}).get(url):
            page["page_type"] = page_types[url]
        if raw_robots and url in raw_robots:
            page["raw_robots"] = raw_robots[url]
        if mobile.get("skipped"):
            page["skipped"] = True
        pages.append(page)
    measured = [p for p in pages if p.get("measured")]
    if not measured:
        first = pages[0].get("error") if pages else rendered.get("error")
        return {"measured": False, "error": first or "No page could be rendered.", "pages": pages, "issues": []}
    return {
        "measured": True,
        "device": f"{MOBILE['viewport']['width']}x{MOBILE['viewport']['height']} phone, Chromium",
        "pages_checked": len(measured),
        "pages_not_measured": len(pages) - len(measured),
        "sample": "page_types" if page_types else "given",
        "issues": build_issues(measured),
        "pages": pages,
        "limits": LIMITS,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def print_human(result: dict) -> None:
    if not result.get("measured"):
        print(f"Mobile view: not measured. {result.get('error', '')}")
        return
    for p in result["pages"]:
        if not p.get("measured"):
            print(f"{p['page']}: not measured ({p.get('error')})")
            continue
        vp, of, tt, tx, par = p["viewport"], p["overflow"], p["tap_targets"], p["text"], p["parity"]
        print(p["page"])
        print(f"  viewport meta : {vp['content'] if vp['present'] else 'MISSING'}"
              f"{'  [' + ', '.join(vp['problems']) + ']' if vp['problems'] else ''}")
        print(f"  layout width  : {p['layout_width']}px, content {of['content_width']}px"
              f"{'  OVERFLOWS by ' + str(of['by_px']) + 'px' if of['overflows'] else ''}")
        print(f"  tap targets   : {tt['total']} checked, {tt['small_and_crowded']} small and crowded, "
              f"{tt['under_24px']} under 24px ({tt['inline_exempt']} in-sentence links exempt)")
        print(f"  text          : mostly {tx['dominant_px']}px, {round(tx['share_under_12'] * 100)}% under 12px, "
              f"{round(tx['share_under_16'] * 100)}% under 16px")
        if par.get("measured"):
            print(f"  parity        : words {par['words']['mobile']}/{par['words']['desktop']}, "
                  f"links {par['internal_links']['mobile']}/{par['internal_links']['desktop']}, "
                  f"headings {par['headings']['mobile']}/{par['headings']['desktop']} (mobile/desktop)"
                  f"{'  GAPS: ' + ', '.join(par['gaps']) if par['gaps'] else ''}")
        else:
            print(f"  parity        : not measured ({par.get('reason')})")
    print()
    if not result["issues"]:
        print("  ✅ No mobile layout or parity findings.")
    for i in result["issues"]:
        print(f"  [{i['severity']}] {i['finding']}")
        print(f"      {i['evidence']}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Mobile view: viewport, overflow, tap targets, text size, mobile/desktop parity")
    parser.add_argument("urls", nargs="+", help="Pages to render")
    parser.add_argument("--no-parity", action="store_true", help="Skip the desktop render and the comparison")
    parser.add_argument("--screenshot", metavar="FILE", help="Save a JPEG of the first page's phone view")
    parser.add_argument("--timeout", type=int, default=30, help="Render timeout per page in seconds")
    parser.add_argument("--graph", metavar="FILE", help="site_graph.py JSON: also render one page from each of "
                                                        "the largest page types")
    parser.add_argument("--max-pages", type=int, default=MAX_SAMPLE_PAGES,
                        help=f"Pages to render with --graph, the audited one included (default {MAX_SAMPLE_PAGES})")
    parser.add_argument("--delay", type=float, default=0.0, help="Seconds to wait before each page after the first")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args(argv)

    urls, page_types, raw_robots = list(args.urls), None, None
    if args.graph:
        from site_graph import load_graph, page_key
        try:
            graph = load_graph(args.graph)
            sample = pick_sample(graph, urls[0], args.max_pages)
        except (OSError, ValueError) as exc:  # a missing or foreign graph: the given pages alone
            print(f"--graph: cannot read {args.graph}: {exc}", file=sys.stderr)
            graph, sample = {}, []
        by_key = {k: (p.get("robots_meta") or "") for k, p in (graph.get("pages") or {}).items() if isinstance(p, dict)}
        for url, label in sample:
            if url not in urls:
                urls.append(url)
        page_types = {url: label for url, label in sample if label} or None
        raw_robots = {url: by_key[page_key(url)] for url in urls if page_key(url) in by_key} or None
    result = analyse(render_pages(urls, timeout=args.timeout, compare=not args.no_parity,
                                  screenshot=args.screenshot, delay=args.delay), page_types, raw_robots)
    if args.json:
        # Exit 0 with the reason in the JSON: the report shows "not measured" and why.
        print(json.dumps(result, indent=2))
        return 0
    print_human(result)
    return 0 if result.get("measured") else 1


if __name__ == "__main__":
    sys.exit(main())
