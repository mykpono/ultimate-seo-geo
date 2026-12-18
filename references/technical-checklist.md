<!-- Updated: 2026-12-18 | Review: 2027-03-18 -->

# Technical SEO Checklist
## Updated: August 2026

**Contents:** On-Page SEO Checklist · Core Web Vitals Thresholds · How to Fix CWV · 9-Category Technical Audit · AI Crawler Configuration · Technical SEO Scoring · Detailed CWV Fix Steps · LCP Subparts · IndexNow · Critical Technical Issues · JavaScript SEO Clarifications

---

## On-Page SEO Checklist

| Element | Standard | Fix If Missing |
|---|---|---|
| Title tag | Unique, ≤60 chars, primary keyword present | Rewrite: `[Primary Keyword] — [Brand]` |
| Meta description | Unique, 150–160 chars, no quotes | Write value-first: answer "why should I click?" |
| H1 | One per page, matches title topic | Add single H1 matching the page's main intent |
| URL | Lowercase, hyphens, descriptive, ≤100 chars | Redirect old URL → new clean URL + canonical |
| Canonical | Self-referencing on every indexable page | Add `<link rel="canonical" href="[absolute-url]">` |

**First check for any new site:** `site:yourdomain.com` in Google. Zero results = indexation problem → go to § 4 immediately.

---

## Core Web Vitals Thresholds

**IMPORTANT: INP replaced FID on March 12, 2024. FID was removed from Chrome's field-data tools (CrUX API, PageSpeed Insights) on September 9, 2024. Lighthouse is a lab tool and never reported FID. Never reference FID.**

| Metric | Good | Needs Improvement | Poor |
|---|---|---|---|
| **LCP** (Largest Contentful Paint) | < 2.5s | 2.5s – 4.0s | > 4.0s |
| **INP** (Interaction to Next Paint) | < 200ms | 200ms – 500ms | > 500ms |
| **CLS** (Cumulative Layout Shift) | < 0.1 | 0.1 – 0.25 | > 0.25 |

Measured at **75th percentile** of real user data. Use PageSpeed Insights (CrUX) or field data; lab data is directional only.

### AI Search & Page Speed Correlation
Pages with FCP (First Contentful Paint) < 0.4s average **6.7 AI citations**; slower pages average only **2.1 citations** (3× difference). Page speed is a GEO factor, not just a ranking factor.

---

## How to Fix Core Web Vitals

Each metric has distinct causes and fixes. Diagnose first, then apply the most impactful solutions.

### LCP (Largest Contentful Paint)
**What it is:** Time until the largest visible element (image, heading, block of text) renders. Measures initial page load perception.

**How to diagnose:**
- Use PageSpeed Insights → CrUX or field data (real users); check 75th percentile
- Chrome DevTools Lighthouse → Performance tab shows LCP element
- Check Network tab for which resource is rendering last as LCP

**3 most common fixes:**
1. **Optimize hero images**: Compress (use WebP), resize for viewport, add `rel="preload"` on critical images, use responsive srcset for different screen sizes
2. **Reduce server response time (TTFB)**: Use CDN, add caching headers (Cache-Control), optimize database queries, upgrade hosting if TTFB > 600ms
3. **Remove render-blocking resources**: Defer non-critical CSS/JavaScript in `<head>`, move scripts to end of `<body>` or use `async`/`defer` attributes

### INP (Interaction to Next Paint)
**What it is:** Time from user interaction (click, tap, keystroke) until the browser paints the response. Measures responsiveness during user actions.

**How to diagnose:**
- PageSpeed Insights → CrUX field data shows INP by user action
- Chrome DevTools → Interactions tab (DevTools recorder) shows which interactions are slow
- Look for "long tasks" in Performance tab (> 50ms JavaScript execution)

**3 most common fixes:**
1. **Break up long JavaScript tasks**: Split expensive computations into smaller chunks; use `requestIdleCallback()` or web workers for background processing
2. **Defer or lazy-load third-party scripts**: Move analytics, ads, chat widgets to load after interaction-critical code; use `loading="lazy"` for iframes
3. **Optimize event listeners**: Debounce input handlers (search, resize), avoid heavy operations in scroll/mousemove handlers, use event delegation for many elements

### CLS (Cumulative Layout Shift)
**What it is:** Sum of all unexpected layout shifts (without user input) during page load and interaction. Measures visual stability.

**How to diagnose:**
- PageSpeed Insights shows CLS score with list of shifting elements
- Chrome DevTools → Performance tab with "Layout Shift" events highlighted
- Look for which elements move after initial render

**3 most common fixes:**
1. **Reserve space for images and embeds**: Always include `width` and `height` attributes on images; use CSS aspect-ratio for videos/iframes; avoid width/height on dynamic content
2. **Font loading strategy**: Use `font-display: swap` (show fallback first, replace when font loads) instead of `font-display: block` (invisible text)
3. **Ads and dynamic content**: Reserve space with padding/min-height before ads/popups load; don't inject content above existing content without accounting for space

---

## 9-Category Technical Audit

### 1. Crawlability

**robots.txt**
- [ ] File exists at `/robots.txt`
- [ ] Does not block Googlebot, Bingbot, or key crawlers
- [ ] References XML sitemap(s)
- [ ] AI crawlers configured (see Section below)

**XML Sitemap**
- [ ] File exists at `/sitemap.xml`
- [ ] Referenced in robots.txt
- [ ] All key URLs included
- [ ] Only canonical URLs (no duplicates or noindex pages)
- [ ] Updated automatically (via CMS) or manually when publishing
- [ ] Submitted to Google Search Console and Bing Webmaster Tools

**Crawl Depth**
- [ ] All important pages reachable within 3 clicks of homepage
- [ ] No orphan pages (pages with zero internal links pointing to them)
- [ ] Internal linking connects related content

**JavaScript Rendering**
- [ ] Critical content visible in raw HTML (not JS-only)
- [ ] Check by fetching page source with JS disabled
- [ ] React/Vue/Angular SPAs: verify dynamic rendering or SSR setup

### 2. Indexability

**Canonical Tags** — run `scripts/canonical_checker.py URL` or `--crawl` for site-wide
- [ ] Every indexable page has a self-referencing canonical tag
- [ ] Canonical is absolute URL (includes protocol + domain)
- [ ] Canonical uses HTTPS (no HTTP canonical on HTTPS page)
- [ ] No www/non-www mismatch between page URL and canonical
- [ ] Trailing slash consistent between page URL and canonical
- [ ] Canonical target resolves to HTTP 200 (not 404, not redirect)
- [ ] Canonical target has self-referencing canonical (no canonical chain)
- [ ] No conflicts between canonical and noindex — never both on same page
- [ ] Only one `<link rel="canonical">` tag per page (no duplicates)
- [ ] HTTP Link header canonical (if present) matches HTML canonical
- [ ] www and non-www redirect to single canonical domain (301)
- [ ] HTTPS enforced — HTTP 301 redirects to HTTPS

**Duplicate Content**
- [ ] Pagination handled properly (noindex on paged archives, or proper canonical)
- [ ] URL parameters not creating duplicate pages
- [ ] Near-duplicate content addressed with canonical or consolidation

**Index Bloat**
- [ ] No unnecessary pages consuming crawl budget (thin tag pages, infinite scroll artifacts, faceted navigation pages)
- [ ] 404 errors addressed — run `scripts/sitemap_checker.py --sample 50` to catch sitemap URLs returning 404 before GSC flags them
- [ ] Soft 404s addressed — run `scripts/broken_links.py` to detect pages returning HTTP 200 but showing "not found" in title (also check GSC Coverage: "Crawled - currently not indexed")
- [ ] No search result URLs in sitemap or index — URLs with `?q=`, `?search=`, `{search_term_string}` must have noindex and be excluded from sitemap
- [ ] No template/placeholder URLs in sitemap — URLs containing `{variable}` patterns removed
- [ ] Images load — `scripts/broken_links.py` requests each `<img>` and lists the ones answering 404 / 410 or on an unreachable host (shown, not scored)
- [ ] Site-wide broken internal link scan — run `scripts/broken_links.py --crawl` or `scripts/internal_links.py` to find internal pages returning 404/5xx

**Hreflang** (multi-language/region sites)
- [ ] hreflang tags correct if site serves multiple languages/regions
- [ ] x-default hreflang specified

### 3. Security

- [ ] HTTPS enforced with valid SSL certificate — `scripts/security_headers.py` reads the certificate: rejected by browsers, or within 14 days of expiry with renewal overdue
- [ ] No mixed content warnings (HTTP resources on HTTPS page)
- [ ] HSTS header present
- [ ] Security headers present:
  - Content-Security-Policy (CSP)
  - Strict-Transport-Security (HSTS)
  - X-Frame-Options (or CSP frame-ancestors)
  - X-Content-Type-Options: nosniff
  - Referrer-Policy
- [ ] No sensitive files exposed (/.env, /backup, /config)

### 4. URL Structure

- [ ] Clean, descriptive URLs (hyphens, lowercase, no special characters)
- [ ] Logical folder hierarchy reflecting site architecture
- [ ] No redirect chains (max 1 hop; 301 for permanent)
- [ ] No URL length > 100 characters
- [ ] Consistent trailing slash policy

### 5. Mobile Optimization

**Mobile-first indexing is 100% complete as of July 5, 2024.** Google now crawls ALL websites exclusively with the mobile Googlebot user-agent.

Measure these with `scripts/mobile_view.py URL` (Playwright; display-only in the report). Add `--graph site_graph.json` to also render one page from each of the largest page types (5 pages in all by default, `--max-pages` to change it); the full report does this itself. A fault seen on several pages is one finding that lists them.

- [ ] Responsive design with viewport meta tag
- [ ] Touch targets ≥ 48×48px with 8px spacing
- [ ] Base font size ≥ 16px
- [ ] No horizontal scroll on mobile
- [ ] Content identical between desktop and mobile (Google indexes mobile version)
- [ ] Images sized for mobile (lazy-load, srcset)

### 6. Core Web Vitals

**Assessment approach:**
1. Run PageSpeed Insights (PSI) for real CrUX data (if available)
2. Check Chrome DevTools Lighthouse for lab baseline
3. Assess likely issues from code/content structure

**Common LCP issues:**
- Large unoptimized hero images
- Render-blocking resources (sync CSS/JS in `<head>`)
- Slow server response (TTFB > 600ms)
- Missing `rel="preload"` for above-the-fold images

**Common INP issues:**
- Heavy JavaScript execution on interaction
- Long tasks blocking main thread
- Third-party scripts (analytics, chat widgets, ads)

**Common CLS issues:**
- Images without `width` and `height` attributes
- Ads or embeds without reserved space
- Web fonts causing layout shift (use `font-display: swap` or `optional`)
- Dynamically injected content above existing content

### 7. Structured Data

See `schema-types.md` for full type reference. Technical checks:
- [ ] All JSON-LD in `<script type="application/ld+json">` tags
- [ ] Structured data in server-rendered HTML (not JS-injected) for time-sensitive types
- [ ] No retired types (SpecialAnnouncement, ClaimReview, VehicleListing, etc.)
- [ ] HowTo schema: keep if present (no rich results in Google, but valid for Bing and AI systems — do NOT remove)
- [ ] Validate with Google Rich Results Test

### 8. JavaScript SEO (December 2025 Google guidance)

Critical clarifications for JS-heavy sites:

1. **Canonical conflicts**: If canonical in raw HTML differs from JS-injected canonical, Google may use EITHER. Keep them identical.
2. **noindex via JS**: If raw HTML has `noindex` but JS removes it, Google MAY still honor the raw HTML noindex. Serve correct robots directives in initial HTML.
3. **Non-200 pages**: Google does NOT render JavaScript on pages returning non-200 status codes. Error pages with JS-only content will be unseen.
4. **Structured data timing**: Product, Article schemas injected via JS may face delayed processing. Include in server-rendered HTML.

**Best practice:** Serve critical SEO elements (canonical, meta robots, structured data, title, meta description) in initial server-rendered HTML.

### 9. IndexNow Protocol

**Status (Jan 2026):** 80M+ websites using; supported by Bing, Yandex, Naver, Seznam, Yep. **Google does NOT support IndexNow.**

- [ ] Implement IndexNow for Bing and other non-Google engines if you publish content frequently. Google does not support it so it has no impact on Google indexation, but Bing indexation speed is meaningfully improved.
- [ ] Available via WordPress plugins (Yoast, Rank Math), Wix, Shopify natively, Cloudflare (paid)
- [ ] Priority for: time-sensitive content, e-commerce product pages, news sites
- [ ] Less critical for: static sites, long-form evergreen content

---

## AI Crawler Configuration (robots.txt)

As of 2025-2026, managing AI crawlers is a critical technical SEO consideration. Approximately 3-5% of websites now use AI-specific robots.txt rules.

| Crawler | Token | Purpose | Recommendation |
|---|---|---|---|
| OAI-SearchBot | `OAI-SearchBot` | ChatGPT Search | Always allow |
| Claude-SearchBot | `Claude-SearchBot` | Claude search | Always allow |
| PerplexityBot | `PerplexityBot` | Perplexity index | Always allow |
| ChatGPT-User | `ChatGPT-User` | ChatGPT user-initiated fetch | Allow |
| Claude-User | `Claude-User` | Claude user-initiated fetch | Allow |
| GPTBot | `GPTBot` | OpenAI training | Optional. No effect on ChatGPT Search |
| ClaudeBot | `ClaudeBot` | Anthropic training | Optional. No effect on Claude search |
| Google-Extended | `Google-Extended` | Gemini training, and grounding in Gemini Apps and Vertex AI | Optional block — does NOT affect Google Search or AI Overviews |
| Google-Agent | `Google-Agent` | Google agents acting for a user | Allow in the firewall or CDN; generally ignores robots.txt |
| Bytespider | `Bytespider` | ByteDance/TikTok AI | Optional block |
| CCBot | `CCBot` | Common Crawl dataset | Optional block |

The full table, with Meta, DuckDuckGo, Amazon and Mistral tokens and the search / user / training roles, is in `references/ai-search-geo.md`.

**Recommended robots.txt for AI visibility:**
```
User-agent: OAI-SearchBot
User-agent: Claude-SearchBot
User-agent: PerplexityBot
User-agent: ChatGPT-User
User-agent: Claude-User
Allow: /

User-agent: GPTBot
User-agent: ClaudeBot
Allow: /

User-agent: *
Allow: /
Sitemap: https://[domain]/sitemap.xml
```

---

## Technical SEO Scoring by Category

| Category | Good | Needs Work | Critical Issue |
|---|---|---|---|
| Crawlability | No blocked resources, sitemap present, AI crawlers configured | Minor blocks, incomplete sitemap | Googlebot blocked, no sitemap |
| Indexability | Clean canonicals, no duplicate issues | Some duplicate pages | Accidental noindex, canonical conflicts |
| Security | HTTPS, all security headers, no mixed content | HTTPS only, missing some headers | No HTTPS |
| URL Structure | Clean, short, consistent | Some long URLs, minor inconsistencies | Keyword-free URLs, redirect chains |
| Mobile | Fully responsive, fast on mobile | Some mobile issues | Not mobile-friendly |
| Core Web Vitals | All Good thresholds | Mixed or Needs Improvement | Poor for any metric |
| Structured Data | Active types only, validates | Missing opportunities | Deprecated types, validation errors |
| JS Rendering | SSR or no JS dependency for critical content | Some JS dependency | Critical content JS-only |
| IndexNow | Implemented | Not implemented | N/A (optional) |

---

## Detailed CWV Fix Steps

### Fixing LCP

The LCP element is usually the hero image or largest above-fold text block.

1. **Identify the LCP element** — PageSpeed Insights → Diagnostics shows exactly what it is.
2. **If LCP is an image:**
   - Add `fetchpriority="high"` to the `<img>` tag
   - Remove `loading="lazy"` if present — never lazy-load the LCP image
   - Serve in WebP format, sized to display dimensions
   - Self-host critical images where possible (avoids DNS overhead of third-party CDNs)
   - Add `<link rel="preload" as="image" href="hero.webp">` in `<head>`
3. **If LCP is a text element (H1, paragraph):**
   - Inline critical CSS; defer non-critical JS
   - Preload critical fonts: `<link rel="preload" as="font" href="font.woff2" crossorigin>`
   - If TTFB > 600ms → fix server response time first

### Fixing INP

INP measures the delay between user interaction and visual response.

1. **Identify slow interactions** — PageSpeed Insights → "Improve INP" lists culprits.
2. **Most common causes:**
   - Long JavaScript tasks on click/tap → break into smaller tasks using `setTimeout(fn, 0)` or `scheduler.postTask()`
   - Heavy third-party scripts on interaction → audit with Chrome DevTools → Performance → record a click
   - DOM size too large (>1,400 nodes) → reduce DOM depth; virtualize long lists
3. **Fastest win**: Defer/remove unused third-party scripts — chat widgets, tag manager, analytics payloads are the most common INP culprits.

### Fixing CLS

CLS measures unexpected layout shifts as the page loads.

1. **Identify shifting elements** — PageSpeed Insights → "Avoid large layout shifts."
2. **Common causes:**
   - **Images without dimensions** → add `width` and `height` to every `<img>` — most common CLS fix
   - **Ads/embeds without reserved space** → set `min-height` on the container
   - **Web fonts causing text reflow** → use `font-display: swap`; preload critical fonts
   - **Dynamic content inserted above fold** → insert below existing content or reserve space

## LCP Subparts Breakdown

Total LCP = sum of four diagnosable subparts (available in CrUX since February 2025):

| Subpart | What It Measures | Target |
|---|---|---|
| **TTFB** | Time to First Byte — server response | < 800ms |
| **Resource Load Delay** | Time from TTFB to resource request start | Minimize |
| **Resource Load Time** | Time to download the LCP resource | Depends on size |
| **Element Render Delay** | Time from resource loaded to rendered | Minimize |

Use PageSpeed Insights → Diagnostics to see which subpart is causing LCP failure. TTFB > 800ms = server/CDN problem. Large Resource Load Time = image too large or unoptimized.

## IndexNow

IndexNow notifies **Bing, Yandex, Naver, and Seznam** of URL updates — enabling faster indexing on non-Google engines. **Google does not use IndexNow.**

**When to add**: Sites that publish or update content frequently. E-commerce sites with price changes benefit most.

**Implementation**: Create an IndexNow key file at the root, then submit via API. Use `scripts/indexnow_checker.py` to validate.

**Note**: Siri, Alexa, and Cortana voice searches are powered by Bing — submit to Bing Webmaster Tools (separate from Google Search Console) for voice search visibility.

---

## Critical Technical Issues + Fix Directives

| Issue | How to Detect | Fix |
|---|---|---|
| CSS/JS blocked from Googlebot | robots.txt Disallow | Remove from Disallow |
| Dynamic content not in raw HTML | View source vs. DOM | Implement SSR or pre-rendering |
| No HTTPS / mixed content | Browser security indicator | Force HTTPS via 301; fix mixed assets |
| Missing canonical tags | Crawl or view source | Add `<link rel="canonical">` to every indexable page |
| Redirect chains (>1 hop) | Screaming Frog redirect report | Collapse to 1 hop |
| Internal links to redirect URLs | `scripts/internal_links.py` detects redirected pages | Update href to final destination URL |
| Alternate page (wrong canonical) | `scripts/canonical_checker.py --crawl` | Fix canonical to self-referencing if unique content |
| Orphan pages | Crawl + compare to sitemap | Add 1+ internal link from related indexed page |
| Soft 404s | GSC Coverage → "Crawled - currently not indexed" | Return real 404 or add genuine content |
| Missing OG / Twitter Card | View source: no `og:title` | Add to `<head>` on all shareable pages |
| Missing security headers | `curl -I` or DevTools Network | Add HSTS, X-Frame-Options, X-Content-Type-Options |

**Mobile-first indexing is 100% complete (July 5, 2024).** Google uses mobile Googlebot for ALL sites.

---

## Lighthouse 13.9.0 (December 2026)

Lighthouse 13.9.0 (released December 17, 2026) is the latest stable version. Key changes:
- **Agentic Browsing** category: added in 13.2.0, default from 13.3.0. See below.
- Insight-based audits (introduced in 13.0, October 2025) provide contextual recommendations rather than just pass/fail.
- Cite 13.9.0 as current stable after checking `npm view lighthouse version`; minor releases come about weekly.

### Agentic Browsing category

Checks whether an AI agent can read and operate the page (forms, booking, checkout); separate from agents *searching*, where normal SEO applies. Experimental and unbenchmarked: a pass ratio (e.g. 4/7), not a 0–100 score. Needs Chrome 150+ (DevTools → Lighthouse → Agentic Browsing); WebMCP audits also need the origin trial. Off in the PSI API since 13.4.0 (not rechecked), so `pagespeed.py` does not collect it.

Audits in 13.9.0: `agent-accessibility-tree` (33 accessibility checks: names on buttons, links and fields, valid ARIA, `document-title`), `webmcp-registered-tools`, `webmcp-form-coverage`, `webmcp-schema-validity`, `cumulative-layout-shift`, `llms-txt`, `ard-schema` (Agentic Resource Discovery manifest, `/.well-known/ai-catalog.json`). Report accessibility-tree and CLS failures as real fixes; WebMCP, ARD and llms.txt as emerging, never as ranking factors. Procedure and detail: `geo-aeo-playbook.md` → R4.

## Google Core Updates (2026)

- **January 2027 Core Update**: Pre-announced December 16, 2026, scheduled for January 2027; Google says it improves how its systems evaluate content, including freshness, especially for longer, more complex questions.
- **December 2026 Core Update**: Rolled out December 2 to December 18, 2026 (pre-announced November 24; Google confirmed the start only on December 16). Covers how its systems understand and rank relevant content, including longer and more complex questions, and personalized results. The December 2026 spam update (December 8 to 9) ran inside it. Dates and later updates: `references/analytics-reporting.md` → Algorithm Update Response Protocol.
- **November 2026 Core Update**: November 10 to about November 24, 2026 (dashboard duration 13 days 20 hours).
- **May 2026 Core Update**: Rolled out May 21 to June 2, 2026. Continued the December 2025 trajectory of universal E-E-A-T enforcement.
- **March 2026 Core Update**: Completed April 8, 2026 (rollout March 27 to April 8).

## WebMCP (Emerging Standard)

**Status**: origin trial (sign-up opened June 9, 2026, starting in Chrome 149); Lighthouse's WebMCP audits need Chrome 150 or later and the trial. Early-stage proposed standard that lets a page expose its forms and actions to AI agents as tools, either declared in HTML or registered in JavaScript.

Three Lighthouse audits in the Agentic Browsing category (ids as of 13.9.0; see the table above):
- `webmcp-registered-tools`: lists the tools the page registers; warns above 40
- `webmcp-form-coverage`: flags forms without declarative WebMCP annotations
- `webmcp-schema-validity`: validates WebMCP schema correctness

Old ids `registered-webmcp-tools` and `forms-missing-declarative-webmcp` no longer exist.

Not yet required for SEO. Monitor as an emerging signal for agent-era web development.

## Back-Button Hijacking (Spam Policy)

Google spam policy targets sites that manipulate browser back-button behavior (preventing users from returning to search results). Sites using JavaScript `history.pushState` abuse or redirect loops on back navigation risk manual action. Check for:
- Multiple `history.pushState` calls on page load that prevent back navigation
- Redirect loops triggered on `popstate` events
- Pages that re-redirect users back to themselves when back button is pressed

Scope, from the FAQ Google added to the policy on November 23, 2026 (the policy itself dates from April 13, 2026):
- It applies to any in-browser visit, including visitors arriving from Discover or from social media
- It does not apply to app navigation or "open in app" behaviour
- Working with an ad platform is not a violation in itself; action is taken on pages that show the behaviour, so check third-party ad and widget scripts on the affected templates
- Users can report it through the spam report form

---

## JavaScript SEO — December 2025 Clarifications

1. **Canonical conflicts**: Raw HTML and JS injecting different canonicals → Google may use either. Serve identical canonicals in both.
2. **noindex in raw HTML**: If raw HTML has `noindex` and JS later removes it, Google may honor the raw HTML version. Never rely on JS to "fix" robots directives.
3. **Non-200 status pages**: Google does not render JS on non-200 pages.
4. **Structured data in JS**: Product/Article schema injected via JS may face delayed processing — include JSON-LD in the initial server-rendered HTML.

**Best practice**: Serve all critical SEO elements (canonical, meta robots, structured data, title, meta description, hreflang) in the **initial server-rendered HTML**.
