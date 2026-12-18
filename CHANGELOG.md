# Changelog

## [1.41.0] - 2026-12-18

Google Search releases from November and December 2026, part 4: smaller checks and reference
updates. Checked against Google's sitemap, preferred sources, explicit content, QAPage and common
crawlers pages and its October 30, 2026 blog post.

### Added
- **`sitemap_checker.py --lastmod`** flags a `<lastmod>` that gives a time with no time-zone offset:
  Google treats it as invalid. Every run flags curly quotes inside the sitemap's tags (the XML
  declaration, `xmlns`), which break XML parsing.
- **`ai_bot_access.py`** also requests the page as Googlebot (skip with `--no-googlebot`). A refusal
  is reported as a lead for Search Console's URL Inspection, not as proof, because a firewall that
  verifies Googlebot by IP should refuse this request. It does not count against the AI crawler score.

### Changed
- **`preferred_sources_checker.py`** follows Google's rename to Favorites (December 1, 2026): it
  detects `google-favorites-btn` and its `data-label` (default, source, creator), reads both the
  `/preferences/favorites` and `/preferences/source` deeplinks, recommends the current markup, and
  notes the older attribute as still working.
- `ai-search-geo.md`: the preferred sources section uses the Favorites markup and deeplink.
- `eeat-framework.md`: the December 10, 2026 Quality Rater Guidelines (a minor update; Google says
  rating guidance is unchanged).
- `google-ai-controls.md`: how Google will read the shared `__usage_ai-training` token.
- `schema-types.md`: QAPage `answerCount` (required) and `upvoteCount` (recommended); VideoObject
  notes that Googlebot must be able to fetch video files on explicit-video sites.

## [1.40.0] - 2026-12-18

Google Search releases from November and December 2026, part 3: newer Search Console and GA4
data sources. Checked against Google's Search Analytics API reference, its "identify Google Search
traffic" page and GA4's default channel group page.

### Added
- **`gsc_query.py --by-search-type`**: window totals for every search type (web, image, video, news,
  discover, googleNews, webMultimodal), with the generative AI subset for web, webMultimodal and
  discover from May 18, 2026. Each type is reported apart and never summed. webMultimodal covers
  Google Lens, Circle to Search and image uploads.
- **`gsc_query.py --countries` / `--devices`**: the API's `filterLists` (added November 2026), exact
  ISO alpha-3 country codes and desktop, mobile, tablet. Rows and totals use the same filter group,
  together with `--query`. Google allows lists for these two dimensions only.
- **Platform properties** (`sc-creator-profile:`, API support from December 9, 2026): recognised as
  `property_type: platform`, with a note that the figures are a social profile's, start on the day it
  was verified, and never add to a website's.
- **`ga4_report.py --google-ai-uk`**: sessions that landed with `googsrc=ai-uk` (UK clicks from AI
  Overviews, AI Mode and Discover's AI features, from December 1, 2026), per landing page with the
  query string removed. It says that this is UK-only and a part of the total.

### Changed
- **`ga4_report.py --ai-referrals`** also counts GA4's own AI Assistant channel (medium
  `ai-assistant`), names an unlisted assistant by its host, adds Grok, and says that GA4 counts Google's
  AI Overviews and AI Mode as Organic Search.

## [1.39.0] - 2026-12-18

Google Search releases from November and December 2026, part 2: dated events that move Search
Console numbers without moving rankings.

### Added
- **`gsc_events.py`**: one dated list of Google ranking updates (Search Status Dashboard) and
  Search Console measurement changes (data anomalies page and tested reports), each with the
  slice it touches, the metrics it moves, and whether Google confirmed it. `--near DATE` lists
  what could explain a step. Entries include the December 5, 2026 branded reclassification, the
  generative AI and Discover logging errors, the FAQ rich result retirement, the impressions
  logging fix, the December 16, 2026 desktop sign-in cap (reported, not Google-confirmed) and
  bot clicks counted from about October 31, 2026 (reported).
- **`gsc_insights.py --change-points`** attaches the events within 3 days of each step
  (`known_events`), only those that touch total traffic. A measurement change counts near its
  start or end, not every day of a long logging error.

### Changed
- **Clicks-drop finding:** a step on a Google-logged measurement change that touched clicks
  becomes a low-severity measurement finding (check GA4 for the same days first); a step inside
  a ranking update says so and when to compare; reported events are listed as leads.
- **Branded split:** windows that straddle December 5, 2026 are marked not comparable, and the
  non-branded decline finding drops to "Possible" confidence.
- `analytics-reporting.md` and procedure 10 point to the events list; the rank-tracking notes say
  desktop positions past 30 are missing data from December 16, 2026.

## [1.38.0] - 2026-12-18

Google Search releases from November and December 2026, part 1: what the skill had wrong.

### Added
- **`gsc_query.py --generative-ai`** reads clicks, impressions and CTR from AI Overviews, AI Mode
  and Discover's AI features through the Search Analytics API (`scope=generativeAi`, added by
  Google on December 9, 2026; data from May 18, 2026). It refuses what the API does not return
  (a query breakdown, a query filter, search types other than web, webMultimodal and discover),
  warns when the window starts before May 18, 2026, reports no position for these rows, and says
  that no rows means no data, not zero visibility. Totals use the same scope.
- **`gsc_query.py --search-type`** (web, image, video, news, discover, googleNews, webMultimodal).

### Fixed
- **The skill said Search Console's generative AI data had no API and called any API figure
  fabricated.** Since December 1, 2026 the reports carry clicks and CTR, and since December 9 the
  API serves them. `gsc_ai_import.py` (now the fallback for a CSV export without a sign-in) reads
  the clicks column, recomputes CTR, and says when an export predates clicks.
  `analytics-reporting.md`, `ai-search-geo.md`, procedure 21 and the script matrix are rewritten to
  match, with the Insights report's AI query groups and impression share bands.
- **Ranking update history** (`analytics-reporting.md`, `technical-checklist.md`): the December
  2026 core update ran December 2 to 18 (Google confirmed the start only on December 16), the
  December 2026 spam update ran December 8 to 9 inside it, and the January 2027 core update is
  pre-announced (freshness, longer and more complex questions). The feedback hashtag example now
  uses Google's format, and the guide says when a post-update window can first be read.
- **Listicle citation share** (`ai-search-geo.md`): the content-type share table is labelled as an
  unsourced estimate, and the listicle row records that AI Overviews cite far fewer self-promotional
  vendor listicles (DataForSEO data, confirmed by Google's Rajan Patel, December 2026).

## [1.37.2] - 2026-12-18

A GEO / AEO playbook: new guidance, no script or score changes. Numbered 1.37.2 because
1.37.0 (decision content) and 1.37.1 (live-audit fixes) shipped first.

### Added
- **`references/geo-aeo-playbook.md`**: one place for field methods around AI search, in five
  sections (queries and regexes, prompts, processes, tactics, source log). Every entry is marked
  `Tested` (run here, result noted) or `Reported` (a practitioner's claim, not to be presented as
  fact). Entries near the spam-policy line (§ 19 rule 10c) carry a boundary note. First entries:
  - Two Search Console query regexes for real buyer questions (queries of seven or more words;
    queries that start with a question word), with notes from a live run. Queries of 12+ words
    are read as agent searches, as `gsc_insights.py` already treats them.
  - Bing Webmaster AI Performance queries, customer emails and competitor reviews as question
    sources; five brand-check prompts.
  - Processes: a citation map (questions → runs → cited pages by type → monthly re-run),
    correcting what engines say about the brand, and a striking-distance page-gap comparison
    against the top 3 ranking pages.
  - The file is read on demand from §3 step 8, §7 and the sampling method in `ai-search-geo.md`,
    so the GEO route stays inside its context budget.
- `link-building.md`: Bing Webmaster Tools Backlinks and the Ahrefs free backlink checker as free
  backlink sources next to CommonCrawl.
- `keyword-strategy.md`: Google Trends named as the source for the Trend Direction factor.
- `optional-extensions-mcp.md`: Jina Reader as a no-key way to read a public page as Markdown.
- Playbook process R4: running Lighthouse's Agentic Browsing check on the templates an agent would
  use (forms, booking, pricing, checkout), accessibility-tree fixes first, WebMCP and ARD as
  optional experiments.

### Changed
- **`technical-checklist.md` → Lighthouse:** brought up to Lighthouse 13.9.0 (was 13.4.0). New
  Agentic Browsing section listing the seven audits in the 13.9.0 source
  (`agent-accessibility-tree`, three WebMCP audits, CLS, `llms-txt`, `ard-schema`), the Chrome 150
  and origin-trial requirements, and how to report it (accessibility and CLS fixes now; WebMCP,
  ARD and llms.txt as emerging, never as ranking factors). The per-audit table, with the 33
  accessibility checks reused and where Lighthouse looks for an ARD manifest, is in playbook R4,
  so the Technical route stays inside its context budget.
- **WebMCP audit ids corrected:** `registered-webmcp-tools` → `webmcp-registered-tools`,
  `forms-missing-declarative-webmcp` → `webmcp-form-coverage`.

## [1.37.1] - 2026-12-16

The skill answers even when it cannot open its own files, and writes a High-Risk file the user asked for.

### Fixed
- **No more replies that stop at "I'll start by reading…".** With no file or shell access (a plain chat,
  an API call), the skill tried to open its procedure files and ended there with no answer. On the
  SEO-GEO benchmark's 15 advice questions, 11 of 45 replies were like this and scored 0. `SKILL.md`
  and `AGENTS.md` now say a file read or script is a step, never the answer: without them, answer in
  full from knowledge and say in one line that nothing was measured.
- **A robots.txt the user asks for is written, not withheld.** The High-Risk gate held back every
  robots.txt, redirect map, noindex, canonical or hreflang file until the user confirmed, even when
  the user had asked for exactly that file. A request for the file is now the confirmation: the
  skill lists the consequences, then outputs it. Changes the skill proposes still need a yes first.
  Updated in `SKILL.md`, `AGENTS.md`, procedure 02 and quality gate 11.
- **Sitemaps where only some URLs have `<lastmod>` are flagged.** `sitemap_checker.py --lastmod`
  spoke up only when no URL had one. On a live site, 86 of 120 URLs had none, the homepage among
  them, and the audit said nothing. It now reports a warning when at least 20% of URLs lack it,
  homepage first in the examples.
- **Long titles and descriptions on sampled pages.** `page_sample.py` now flags titles over 60
  characters and meta descriptions over 160 on every sampled page, not only the homepage.
- **More checks on the sampled pages**, each one something plain Claude found on a live site and the
  scripts did not look for. `page_sample.py` now reports:
  - two Article, BlogPosting, NewsArticle, Product, Recipe or Event JSON-LD blocks on one page, as
    medium when they disagree (one live site had two Article blocks with different dates and images);
  - relative URLs in JSON-LD `image`, `logo`, `url`, `thumbnailUrl` or `contentUrl`;
  - a missing meta description, and `og:url` that differs from the canonical;
  - one `dateModified` day on 80% or more of the sampled pages (a bulk reset: 8 of 8 on one site);
  - the same main text at two URLs that each canonicalise to themselves, from the crawl;
  - a favicon that does not load, at the URL the homepage declares (or `/favicon.ico` when none).
- **Every host variant is followed.** `redirect_checker.py --host-variants` (run by `generate_report.py`)
  follows the other three of http/https × www/apex. One that lands on another site or an error page is
  high, one that serves a second copy without redirecting is medium, and a `www` name that does not
  answer is low. On a live site, `www.` 302'd to a parked page that answered 404; no check looked.
- **Numbered copies in the sitemap.** `sitemap_checker.py --structure` flags a listed URL whose slug is
  another listed slug plus `-2` to `-9` or `-copy` (`/post/` and `/post-2/`), the usual sign of a
  duplicated post that went live twice.

### Changed
- **The digest ends with how to write the audit.** A new `## Writing the audit` section: number only
  problems confirmed on the site, list info items, open questions and unmeasured checks once under
  "Not checked", name pages and values, and order by effect. When the scripts find fewer than four
  problems, it says to read more pages instead of padding the list. In live-site A/B runs the skill's
  write-up lost to plain Claude's for doing exactly that. Procedure 02 gains a matching pre-delivery check.
## [1.37.0] - 2026-12-16

Decision content on commercial pages. Minor per D-020: a guidance refresh and one new script.
The new check is display-only; the Health Score and its weights are unchanged.

### Added
- **`scripts/decision_content.py`** looks for five kinds of decision content on a category,
  product, comparison or best-of page: named top picks, how-to-choose criteria, pros and cons,
  who each option suits, and a comparison table. It lists what is missing for that kind of page.
  - The page kind comes from the URL, the H1 and JSON-LD, or from `--type`. Any other page is
    reported as not applicable. A requested `/x-vs-y` address that redirects is still read as a
    comparison page.
  - Pros count only when cons are labelled too. Product pages are not asked for cons.
  - Display-only: no score, every finding is Low, English pages only. It matches wording, so the
    guidance says to open the page before reporting a finding.
  - Tuned on live shop, product, comparison and roundup pages before release.
- **`references/decision-content.md`** (loaded on demand): the build order for a thin category
  page (structure, then criteria, then fit), what each page kind needs, and the evidence with its
  limits. The evidence is one 2026 blind-ranking test with a single AI model, so the file says not
  to quote its win rates as expected results.

### Changed
- **Category page guidance.** §24 and the e-commerce template no longer recommend a generic
  "200–300 word intro". They recommend a decision block: named picks, how to choose, who each
  suits.
- **FAQ blocks on commercial pages.** §3 and §24 now put decision content ahead of an FAQ block on
  category, product, comparison and best-of pages. FAQPage markup is still a citability signal
  (D-016); only the order of work changes.
- The E-commerce context-budget ceiling rises from 30,000 to 31,000 bytes for the new pointers;
  the long material is in the on-demand file.

## [1.36.0] - 2026-12-09

Report files are named after the website. Minor per D-020: the default output file names change.

### Changed
- **Every report file starts with the website name.** The name is the host without `www.`, with
  dots as hyphens (`https://falkster.ai/` → `falkster-ai`).
  - `generate_report.py` writes `<site>-seo-report.html` (and `.xlsx` / `.pdf`) by default,
    instead of `seo-report-<host_with_underscores>.<ext>`. `--output` still overrides it.
  - `render_report.py` writes `<site>-report.html`, naming it from the source's `meta.site`,
    instead of `report.html`. A source with no `meta.site` still gets `report.html`.
  - The GitHub Action writes `<site>-report.html` into `output-dir` when `report: true`. The
    `report-path` output carries the new path; workflows that hard-code `report.html` need to
    read `report-path` instead.
  - The procedures (§2, §21), the report template, SKILL.md, AGENTS.md and the README use the
    names `<site>-summary.json`, `<site>-digest.md`, `<site>-seo-audit.md` and
    `<site>-report-source.json` in their commands. §2 states the rule: never a bare `report.html`,
    because reports for different clients end up in one folder.
- New helpers `render_report.site_slug(url)` and `render_report.report_filename(source)`, shared
  by the three scripts.

## [1.35.1] - 2026-12-09

A full audit now runs by default and catches the indexing faults it used to miss. Patch per
D-020: behaviour fixes plus additive output keys; the Health Score weights are unchanged.

### Fixed
- **A bare URL gets the full audit.** SKILL.md and AGENTS.md sent a URL with no ownership
  signal to Competitive Mode, so the agent did a surface pass and skipped the scripts. It now
  runs the full scored audit (`generate_report.py`, not `--quick`) without asking. Only a site
  the user says is not theirs is labelled "External Observation Only". Ownership never decides
  whether a check runs, since every script only reads public pages.
- **Sitemap honours `X-Robots-Tag`.** The sitemap/crawl reconcile counted only the robots meta
  tag, so URLs noindexed by a response header were missed. `site_graph.py` now also records the
  canonical sent in an HTTP `Link` header (`http_canonical`), and sitemap URLs reached through a
  redirect are no longer reported as unreached.
- **HTML and header canonicals that disagree** are a High finding, in the sitemap reconcile
  (`canonical_header_conflict`) and in the canonical check.
- **Canonicals on crawled pages.** In a full report `canonical_checker.py` reads the site graph
  (`--graph`), so it flags canonical conflicts, noindex plus a canonical elsewhere, and pages
  that canonicalise to another URL (such as blog page 2 pointing at page 1), not only the
  homepage.
- **Soft-404 probe.** `broken_links.py` requests a URL that cannot exist; a 200 answer is a High
  finding (`soft-404-unknown-urls`).
- **robots.txt blocking CSS/JS.** `robots_checker.py` lists same-host stylesheets and scripts on
  the homepage that Googlebot may not fetch (`blocked_render_assets`), a High finding.
- **Pages beyond the homepage.** The page checks read only the audited URL, so a fault in the
  product, article or FAQ template went unreported. New display-only `page_sample.py` takes up
  to three pages of each page type from the crawl (15 in all) and checks each for more than one
  H1, conflicting canonical tags, images with no alt, and JSON-LD that breaks Google's rules or
  contradicts the page: a non-numeric Offer price, InStock on a sold-out page, a schema price no
  visible price matches, a rating from zero reviews, self-serving stars on the site's own
  business, and FAQ answers the page does not show. One finding per fault names every page.
- **The agent reads the sampled pages.** The digest lists them under "Pages to open yourself"
  (`sampled_pages` in the summary), and procedure 02 tells the agent to open each one and check
  the markup against the text, and to request a few retired URLs to see where they land.
- **Retired sitemap URLs.** The sitemap comparison used only the primary sitemap and only pages
  the crawl reached, so an old sitemap still listed in robots.txt, and URLs nothing links to any
  more, were never checked. It now reads every sitemap the crawl found and requests up to 50
  listed URLs the crawl did not fetch. New findings: sitemap URLs that redirect to the homepage
  (High: a blanket redirect is treated as a soft 404) and a sitemap whose every URL redirects or
  fails (`sitemap_redirect_to_home`, `retired_sitemaps`).
- **JavaScript that adds noindex.** `mobile_view.py` already renders sampled pages; it now
  compares the rendered robots meta tag with the served HTML's (from the crawl) and flags pages
  where JavaScript adds noindex (`mobile_view.js_noindex`).
- **The digest tells the agent to read the sampled pages** before writing the audit, so the
  instruction reaches it even when it does not open procedure 02.
- **Plain-text breadcrumbs.** A trail written as text, such as `<p><a href="/">Home</a> › Shoes</p>`,
  was not seen as a visible breadcrumb, so `navigation_checker.py` reported BreadcrumbList JSON-LD
  "without a visible breadcrumb" on pages that show one. `site_graph.py` now reads such a trail
  when it starts with a link and the page has BreadcrumbList markup or the trail starts at Home.
- **Severities.** Missing Open Graph tags (social link previews) and a missing Organization
  node or `sameAs` were Critical and crowded out real indexing faults. They are now warnings.
## [1.35.0] - 2026-12-08

Search Console figures you can quote. Minor per D-020: two new analyses and new output fields.
Everything new is display-only; the Health Score weights are unchanged. The settled-day probe,
the coverage denominators and the change-point method follow burns-gsc
(github.com/burnszilla/burns-gsc, MIT).

### Fixed
- **Windows no longer end on unfinished days.** `gsc_insights.py` and `gsc_query.py` ended every
  window 3 days before today and read final data. Search Console returns nothing for a day it
  has not finished, so when processing ran late the window read low with no error. Both
  scripts now read the last finished day from the API (`metadata.firstIncompleteDate`, from a
  date-grouped `dataState: "all"` request) and end there. The output's `settled` names the day;
  `warnings` carries `PARTIAL_DAYS` when `--end-date` reaches past it and `SETTLED_UNKNOWN` when
  it cannot be read (the window then ends 3 days ago, as before).

### Added
- **Totals and coverage.** Both scripts read the window's totals with the same filter and
  report how much of them the rows carry. `gsc_insights.py` reads a by-page total (the
  denominator for query x page and page rows) and a by-property total (the figure to quote);
  `gsc_query.py` reads one total matching its rows' aggregation. Below 90% of clicks, `limits`
  says to quote totals, not summed rows. `gsc_query.py`'s human output now prints the window
  total instead of the sum of the listed rows.
- **`gsc_insights.py --change-points`**: dates in the last 120 days where daily clicks or
  impressions moved to a new level. Binary segmentation with a robust noise estimate; a cut
  needs a shift of 5+ noise units and 10%+, 14 days on each side, and a real jump at the date,
  so a slow ramp is reported as a trend, not a step. A clicks drop becomes a
  `traffic_level_drop` finding (medium at 20%+, otherwise low).
- **`gsc_insights.py --branded`**: branded vs non-branded clicks and impressions from Google's
  own `brandedClassification` dimension, now and against the previous window, with each class's
  share of the property total and the unclassified rest. Google classifies from 2026-02-21 and
  only top-level properties with enough volume; anything else reads "not measured". A
  non-branded fall of 20%+ (from 50+ clicks) becomes a `non_branded_decline` finding (medium).
- The report's *Search performance* panel shows the last settled day, the property totals, the
  share of clicks the query rows carry, level changes and the branded split.

### Changed
- `--all` now includes `--change-points` and `--branded`. With the settled probe and the totals
  this adds up to eight requests per run. Any of them that fails is reported as not measured;
  only a failure of the core query x page or page rows fails the run.
- `--replay` files saved before 1.35.0 still run; the new sections read "not measured".

## [1.34.0] - 2026-12-08

Page-level entity markup. Minor per D-020: a new script and a new offline schema check. The new
script is display-only; the Health Score weights are unchanged.

### Added
- **`page_entities.py`** checks every Wikidata and Wikipedia link in a page's JSON-LD
  (`sameAs`, `about`, `mentions`, at any depth) and proposes `about`/`mentions` entities for the
  page, with a ready-to-review WebPage snippet.
  - Link checks: a Wikidata link must name an item by Q-ID and the item must exist; a merged item
    is reported with its new Q-ID; a node's Wikipedia article must be the same item as its
    Wikidata link; a Wikipedia link to a disambiguation page names no entity; a node's name is
    compared with the item's label and aliases to catch links to a namesake.
  - Proposals: candidate phrases come from the title, headings and main text and are resolved
    through Wikipedia titles, which pick the primary sense, fold variants such as plurals and
    acronyms, and flag disambiguation pages. Niche multi-word topics with no article fall back to
    an exact-label Wikidata search. One-word matches must share vocabulary with the page, creative
    works (albums, films, bands) need the page title to name them, and the site's own name is
    left out. `about` takes the most specific entities the title names; `mentions` takes up to
    eight more.
  - Every proposal is automated and marked for review: the output and the schema procedure say to
    confirm each match before it ships, and to present `about`/`mentions` as disambiguation, not
    as a ranking factor or rich result.
  - `--check-only`, `--file` with `--page-url`, `--lang`, `--max-about`, `--max-mentions`,
    `--render`. API calls are batched (one or two per page for the proposals) and retried on
    429/503; a lookup that fails is reported as not measured, never as clean.
- **`validate_schema.py` flags Wikidata links that name no item** (for example
  `wikidata.org/wiki/Some_Name`), offline, anywhere in `sameAs`, `about` or `mentions`. It is a
  warning, never critical, so it does not block an edit.
- `jsonld.py` gains `wikidata_qid()`, `wikipedia_article()`, `is_wikidata_url()` and
  `entity_links()`, shared by both scripts.
- `schema-types.md` documents `about`/`mentions` with a template and rules; procedure 05 adds the
  step and a validation-checklist line.

### Changed
- A page whose JSON-LD carries a Wikidata link without a Q-ID now gets one more
  `validate_schema.py` warning, which lowers that page's schema validation score like any other
  warning.

### Limits
- Proposals are a starting list, not a verdict: on real pages most matches were right, but a
  common word can still resolve to an unrelated sense. A person checks each one.
- Name/label comparison is word-based, so a correct link whose name shares no word with the
  Wikidata label (a brand's legal name, a translation) is reported as a possible mismatch.

## [1.33.0] - 2026-12-03

Mobile view now checks more than the audited page. Minor per D-020: a new capability with
additive output keys. Display-only as before; the Health Score and its weights are unchanged.

### Added
- **Mobile view samples the site's page types.** In a full report, `mobile_view.py` renders the
  audited page plus one page from each of the largest page types found by the crawl, five pages
  in all by default. A page type stands in for a template, so a fault in the article or product
  layout is seen even when the homepage is clean. Within a type the page of median length is
  taken; pages that redirect, do not answer 200 or carry `noindex` are left out.
- **`--graph FILE`, `--max-pages N` and `--delay SECONDS`** on `mobile_view.py`. Without
  `--graph` the script behaves as before and renders only the URLs it is given.
- **One finding per fault.** A fault seen on several pages is reported once, with
  `pages_affected`, `pages_checked` and the `urls` it was seen on, the worst page's evidence
  first. On 80% or more of at least three pages it is marked site-wide. A single-page run
  produces the same findings as before.
- **"Each page checked" table** in the Mobile view panel: page, page type, viewport tag, sideways
  scroll, small crowded tap targets, text under 12px and what is missing against desktop.
- Output keys `pages_not_measured`, `sample`, and per page `page_type` and `findings`.

### Changed
- The report allows `mobile_view.py` 300 seconds instead of 120. The script starts no further
  page once 120 seconds have passed and lists the pages it did not reach as not measured.
- With `--polite`, the report's delay is also applied between rendered pages.

### Limits
- A sample of up to five pages, not the whole site. A template with no page in the crawl, or
  one the page-type rules do not tell apart, is not checked.
- `--quick` runs have no crawl and still skip the check.

## [1.32.1] - 2026-12-02

Fixes to how `pagespeed.py` reads a current PageSpeed response. Patch per D-020: defect fixes
with additive output keys. The Health Score and its weights are unchanged.

### Fixed
- **Diagnostics were nearly always empty.** The list looked for audit ids that Lighthouse 13
  renamed (`render-blocking-resources`, `uses-responsive-images`, `uses-webp-images`,
  `font-display`, `dom-size`). It now reads the insight audits that replaced them
  (`render-blocking-insight`, `image-delivery-insight`, `font-display-insight`,
  `dom-size-insight`) and keeps the old ids for responses from an older Lighthouse.
- **Opportunities missed the insight audits.** Savings were read only from
  `details.overallSavingsMs`; the insight audits state them per metric in `metricSavings`.
  Both are read now, and each opportunity carries its audit `id` and `learn_more` link.
- **Retired and bookkeeping audits were listed as failing.** Audits in Lighthouse's `hidden`
  group, which its own report does not show, were counted in the performance audits. That put
  Max Potential First Input Delay, a retired metric, in the failing list. They are left out;
  Time to Interactive is still read as a lab metric.
- **Audit descriptions ended mid-link.** Descriptions were cut at 240 characters, which could
  leave half a Markdown link in the text. Links are now reduced to their text and the cut falls
  on a word; the link itself stays in `learn_more`.
- **The report hid failing audits past the 15th.** Each Lighthouse category now lists up to 60,
  with a note when more exist.

### Added
- **`page_facts`** in `pagespeed.py` output and the Performance panel: requests, page weight,
  third-party providers, long tasks and layout shifts. These come from informative audits, which
  have no pass or fail and so never appeared among the failing audits.

### Limits
- Checked against the sample result in Lighthouse 13.7.0's own repository and offline tests,
  not against a live PageSpeed response: the keyless quota was exhausted and no
  `PAGESPEED_API_KEY` was set.
- An audit whose only saving is layout shift (a unitless score) is not listed as a time saving.

## [1.32.0] - 2026-12-02

Two new checks inside existing scripts, and a documentation link on findings. Minor per D-020:
new checks and a new finding field. The Health Score and its weights are unchanged.

### Added
- **TLS certificate check (`security_headers.py`).** Reads the site's certificate and reports it
  in a new `certificate` block: whether browsers accept it, the expiry date, days left and the
  issuer. Two findings:
  - `certificate-invalid` (critical) when verification fails: expired, wrong host name,
    self-signed or an incomplete chain. The finding quotes the reason.
  - `certificate-expiring` (medium) when 14 days or fewer remain and under a third of the
    certificate's lifetime is left, which means automatic renewal did not run. The lifetime test
    keeps short-lived certificates from tripping it while renewal is on schedule.
  The Security panel shows the certificate line. `--no-certificate` skips the check.
- **Broken images (`broken_links.py`).** Requests each `<img>` on the page, including lazy-load
  (`data-src`) and `srcset` sources, and lists the ones that fail to load under a new `images`
  block, with a `broken-images` finding (medium). Works in `--crawl` mode too. `--no-images`
  skips it. Up to 60 images are checked per page; the rest are counted as `skipped`.
- **Learn more link on findings.** Each finding in the JSON summary has a `learn_more` field and
  the finding card shows it as a link. A Lighthouse finding uses the documentation link from the
  audit's own description; other findings use the primary documentation for their check
  (`SECTION_LEARN_MORE` in `generate_report.py`). Six checks have no link and show none.

### Fixed
- **A false Critical "lazy LCP image" on a page with a text hero.** On one live site the first
  large `<img>` is the 15th in the document, 800px down the page under a text hero and two logo
  strips, and the LCP element is text. `image_checker.py` now treats a first large image with
  eight or more `<img>` before it as a weak guess (`first-after-many`): its `loading="lazy"`
  finding is medium with confidence Hypothesis, says how many images come before it, and asks to
  confirm the LCP element with PageSpeed. The `fetchpriority` and LCP `srcset` findings are not
  raised for it, and `lcp_srcset` is `null`. An image marked with `fetchpriority="high"` or a
  preload is still the candidate wherever it sits, and a lazy first content image is still
  Critical. A page with eight or more small icons ahead of a real lazy hero image now gets the
  medium finding, not the Critical one.

### Limits
- Both new checks are shown, not scored. The security score still counts HTTPS and headers
  only, and broken images never enter the broken-link tally the score reads.
- An image counts as broken only on 404, 410 or an unreachable host, and a 404 or 410 from a HEAD request is
  confirmed with a GET. A refusal, a 5xx or a timeout is listed as `unverified`, not broken.
- Images set in CSS (`background-image`) and `<picture><source>` alternatives are not requested.
- A site whose certificate browsers reject still ends the security check in `error`, as before;
  the certificate finding now says why.
- The certificate is read for the host in the audited URL, on port 443 or the URL's own port.

## [1.31.0] - 2026-12-02

The GitHub Action now runs the mobile view check. Minor per D-020: a new Action input. The
Health Score and its weights are unchanged.

### Added
- **The Action installs a browser for `mobile_view.py`.** A new step installs the Playwright
  package and uses the runner's Google Chrome, which GitHub's own runners ship; where there is
  none it downloads Playwright's Chromium. Before this the check read Not measured in every
  Action run.
- **`mobile-view` input** (default `true`). Set it to `false` to skip the install. `quick: true`
  skips it as well, because a quick check does not run the mobile view check.
- **Smoke test.** `action-smoke.yml` runs a full audit through the Action and fails when the
  mobile view check did not run in a browser.

### Limits
- The install is best-effort: when the package or the browser cannot be installed the step
  prints a warning and the build carries on, with the check Not measured.
- `mobile-view: false` skips the install only. On a self-hosted runner that already has
  Playwright and a browser, the check still runs.
## [1.30.0] - 2026-12-02

One new display-only check. Minor per D-020: a new script and a new report panel. The Health
Score and its weights are unchanged.

### Added
- **Mobile view (`mobile_view.py`).** Renders a page in Chromium at a phone viewport (390x844,
  touch, mobile user agent) and reports what a raw-HTML crawl cannot see:
  - *Viewport meta tag*: missing, a fixed width, or zoom blocked.
  - *Sideways scroll*: how many pixels wider than the screen, and the element that sticks out.
  - *Tap targets*: links, buttons and fields under 48px that sit within 8px of another target.
    A link inside a sentence, footnote markers included, is exempt.
  - *Text size*: the share of visible text under 12px, and the size most text is set in.
  - *Mobile/desktop parity*: a second render at 1366x768 with a desktop user agent, compared on
    words in the DOM, headings, internal links, JSON-LD types, title, canonical and robots meta.
    A difference is reported only when a second pair of loads shows it again.
  - `--screenshot FILE` saves the phone view as a JPEG; `--no-parity` skips the desktop render.
- **Report panel and findings.** `generate_report.py` runs the check on the audited page and shows
  the measurements, the mobile/desktop table and the phone screenshot under Technical. Findings
  are capped at Medium like every display-only check. `--quick` skips it.

### Changed
- `procedures/04-technical-seo.md` step 7 names the script instead of Search Console's Mobile
  Usability report, which Google retired in December 2023.

### Limits, stated in the output
- Needs Playwright. It uses Playwright's Chromium, or the installed Google Chrome when that
  download is missing; with neither the check reads Not measured, never a pass.
- One phone size in Chromium. Safari on iOS and other screen sizes can differ.
- Content that appears after a tap, a scroll or a consent choice is not seen.
- Tap targets and text size are usability facts, not ranking signals. Parity is the part that
  bears on indexing, because Google indexes the mobile version only.
- Without a device-width viewport, sizes are in desktop pixels, so only the viewport finding is
  raised.
## [1.29.0] - 2026-11-30

One new display-only check. Minor per D-020: a new script and a new report panel. The Health
Score and its weights are unchanged.

### Added
- **Main content: effort, originality, skill, accuracy (`main_content_attributes.py`).** Counts
  the evidence a page's HTML shows for the four attributes Google says raters judge main content
  on, 0 to 3 each:
  - *Effort*: described images or video, data tables, step lists, code, a working tool, and
    statements of work done first-hand.
  - *Originality*: first-hand language, the site's own data or research, quoted people, its own
    media or tool.
  - *Talent or skill*: starts full and loses a point for a missing H1, long text with no
    subheadings, walls of text or very long sentences, and content images without alt text.
  - *Accuracy*: factual claims that sit beside an external source link or a footnote, a named
    author or reviewer, and a published or updated date.
  It also lists up to five claims for a person to fact-check, and the author it found.
- **Report panel and findings.** `generate_report.py` runs the check on the audited page and shows
  the table under Content. A finding is raised only when an attribute shows no evidence at all,
  at Low severity, lane Human. Effort, originality and accuracy are Confidence: Hypothesis;
  talent or skill is Likely.

### Limits, stated in the output
- It is an evidence count, not Google's rating and not a ranking signal. Originality cannot be
  read from one page, and no script can tell whether a claim is true.
- A plain-prose page by a real expert shows little of the evidence it looks for.
- An author's name is read, never verified.
- A homepage, a page of one-line blurbs, or a page with under 250 words of running prose reads
  Not applicable, never weak. Run the script on an article, guide, review or tool page.
## [1.28.1] - 2026-11-30

Seven defects found by running the report on a live Next.js site. Patch per D-020: behaviour
fixes only. No check weights change. Scores move only where a finding was false.

### Fixed
- **Core Web Vitals were never measured in a report run with a key set.** `pagespeed.py` now reads
  `PAGESPEED_API_KEY` when `--api-key` is not passed, so `generate_report.py` (which passes no key)
  is no longer held to the shared public quota. The report's hints name the variable, not a flag the
  report could not pass. The key is removed from any request error text.
- **A false Critical "lazy LCP image" on a container-sized hero.** `image_checker.py` now reads the
  page's own priority hints first: an `<img fetchpriority="high">` that is not declared small, then
  an `<img>` named by a `<link rel="preload" as="image">` (`href` or `imagesrcset`). A decorative
  image that fills its box (Next.js `fill`, or inline `position:absolute` with width and height
  100%) counts as large. When the candidate is picked after decorative images of unknown size were
  passed over, a lazy-loading finding is High with Confidence Likely, not Critical, and costs 10
  points, not 20.
- **LCP findings said "First `<img>`".** They now say "LCP candidate", which is what the code
  reports. The three findings carry explicit codes equal to their old ones, so a `--previous`
  comparison against an older summary does not read them as resolved and new.
- **Product copy flagged as claims needing citations.** `content_quality.py` matched the bare words
  "report", "study", "research" and "survey", so a reporting product describing itself was read as
  six unsourced claims. A sentence is now a claim when it has a figure, or when one of those nouns
  comes with a finding verb or an attribution ("a study found", "research shows", "a report from X
  found", "according to").
- **Byline and date asked of a home page.** `content_quality.py` no longer raises, or charges for,
  a missing author or publication date when the URL path is `/`. New output key
  `byline_and_date_assessed`.
- **A phone number asked of any Organization.** `entity_checker.py` raised "No phone number detected
  on page for LocalBusiness entity" for Organization schema. It now asks only when a node is a
  LocalBusiness or one of its subtypes.
- **Analytics that load after consent read as absent.** When other technologies are detected, the
  report's Technologies panel now shows Analytics and Tag manager rows that say none was seen in
  the served HTML and that consent-gated or lazy-loaded tags are not visible. `tech_detect.py`
  prints the same line and adds `not_seen` and `not_seen_note` to its JSON.
- **One shared `<lastmod>` date was always called the build time.** `sitemap_checker.py --lastmod`
  keeps the warning when the shared date is the day of the run. An older shared date is Info and
  asks to confirm that a sitewide change landed that day. New output key `most_common_is_today`.
- **"Not organised by section" on theme-grouped sitemaps.** The finding now reads "N of M child
  sitemap files hold more than one top-level path", names the files, and says theme grouping is fine.
- **`agent_readability.py` given a URL failed with "No such file".** The positional argument now
  accepts an `http(s)` URL and fetches it; a missing file says to pass saved HTML or a URL.

## [1.28.0] - 2026-11-30

Guidance refresh against Google's own pages, checked 2026-11-30. Minor per D-020: a knowledge
update plus two new crawler tokens. No check weights change and the Health Score is unchanged.

### Added
- **Main content and the four rater attributes.** `references/eeat-framework.md` now carries
  Google's definition of main content and the four attributes raters judge it on: effort,
  originality, talent or skill, and accuracy. The content procedure (§ 6) has a step to name the
  weakest one per page. These are the attributes Google publishes; it publishes no longer list of
  "signals".
- **Deceptive authorship.** Google names AI-generated headshots, made-up names and false
  credentials as deception that marks a low-quality page. The skill never recommends inventing an
  author, and an author who cannot be found outside the site is raised as an open question, not
  as a confirmed fake. Added as a § 19 hard rule.
- **AI-generated content must be reviewed.** Google's generative AI guidance (updated October 1,
  2026) asks for a manual fact-check of all AI-generated content before publishing, including
  titles, meta descriptions, structured data and alt text. Anything this skill drafts is handed
  over as a draft to check.
- **Google's generative AI controls.** A new reference, `references/google-ai-controls.md`
  (summarised in `references/ai-search-geo.md`), has a table of the controls
  from Google's November 24, 2026 page: the Search generative AI control in Search Console,
  `Google-Extended`, `GoogleOther`, the snippet directives and `noindex`, with what each does and
  does not govern, and which to use for each owner goal. A site missing from AI Overviews while
  ranking normally is first checked against the Search Console setting.
- **How Google AI answers pick and attribute sources.** The four-step selection Google documents,
  when Google shows no AI answer, and the documented steps when an answer misattributes a site.
- **Google-Agent and Google-GeminiNotebook.** Both are user-triggered fetchers in
  `robots_checker.py` (role `user`, so a block is never scored). `ai_bot_logs.py --verify-ips`
  checks Google-Agent against Google's published range file. The reference has Google's firewall
  and CDN checklist for allowing it. `Google-NotebookLM` is reported as a legacy token.
- **Where Google announces updates, and how to send feedback.** Dashboard feed, the wait-a-week
  rule, and Submit Feedback in Search Console with what it does and does not do.
- **Back-button hijacking scope** from the FAQ added November 23, 2026, and the **EEA change to
  the site reputation policy** (August 28, 2026).

### Changed
- **December 2026 core update** is recorded as pre-announced and not yet released, with the
  areas Google's notice names. A pre-announcement is not a cause for a ranking change.
- **Google-Extended** is described as covering Gemini training and grounding in Gemini Apps and
  Vertex AI, not training only. It still has no effect on Google Search or AI Overviews.
- **"E-E-A-T is universal"** in `references/eeat-framework.md` is now stated as this skill's
  audit practice. Google's page says E-E-A-T is not itself a ranking factor, and Google never
  said a core update extended it to all queries. The short forms in `AGENTS.md`,
  `chatgpt/instructions.txt` and § 19 are unchanged.

## [1.27.0] - 2026-11-30

The report now says whether a page can be quoted in AI answers, whether AI agents can operate it,
where a problem lives when it is on every page, and what the site is built on. Minor per D-020:
three new scripts, new `pagespeed.py` output and new summary keys. All five new checks are
display-only, so the Health Score and its weights are unchanged.

### Added
- **Usable in AI answers (`snippet_controls.py`).** Reads the robots meta tags (`robots`,
  `googlebot`, `bingbot`) and the `X-Robots-Tag` header for `nosnippet`, `max-snippet:0`, a
  `max-snippet` under 50 characters, `noarchive`, `nocache` and `data-nosnippet`. A page can be
  crawlable and indexed and still never be quoted; nothing read these directives before. With
  `--graph` it reads every crawled page. `noindex` is listed but left to the on-page checks.
- **Readable by AI agents (`agent_readability.py`).** Counts buttons, links and form fields with no
  accessible name: controls a browsing agent or a screen reader cannot identify. Read from raw
  HTML, so findings are Confidence: Likely. Elements hidden by attribute or by a common utility
  class, and empty `rel="me"` verification links, are skipped.
- **Lighthouse accessibility and best practices.** `pagespeed.py` asks for all three categories in
  its one call and returns `accessibility` and `best_practices` blocks: score, failing audits with
  element counts, and how many audits were measured or had no data. `performance_audits` lists
  every performance diagnostic under 90 (legacy JavaScript, forced reflows, back/forward cache,
  long tasks and the rest), and `lab_metrics` adds Total Blocking Time, Speed Index and Time to
  Interactive. `--categories performance` keeps the old request. FID is still never read.
- **Technologies (`tech_detect.py`).** CMS, framework, analytics, tag manager, hosting, CDN and web
  server from the homepage's HTML and headers. The detected host or CDN is named in header fixes
  (for example `vercel.json` `headers` on Vercel). No match is never a finding. A Universal
  Analytics tag still on the page is a Low finding.
- **Site-wide hints.** Each finding carries `reach` and `reach_hint`. `sitewide`: on at least 80%
  of the pages the check read (3 or more) or in the header or footer, shown as "Probably in your
  shared layout or server setup: fixing it once fixes every page". `whole_site`: the check reads
  one site-wide setting (headers, robots.txt, sitemap, redirects). Scripts set it with `scope` or
  `pages_affected` / `pages_checked`.
- **Fix with AI.** `generate_report.py --fix-prompt PATH` writes one Markdown brief for a coding
  agent: the Auto lane to fix, the Assisted lane to draft for approval, the rest for context. The
  HTML masthead has a "Fix with AI" link to the Auto-lane prompt.
- **Issues found strip.** One tile per check that ran, with its finding count, linked to the
  check. Zero means the check looked and found nothing; a check that did not run is left out.
  The summary carries the same numbers as `issue_counts`.
- **Letter grade and measured counts per category.** The score bars show each category's grade
  and "N of M checks measured" beside its share of the score; `group_scores` gains `grade` and
  `measured_checks`.

### Changed
- `site_graph.py` pages record `robots_metas`, `x_robots_tag`, `data_nosnippet` and
  `unnamed_controls`. Graphs written by earlier versions still load; the two new checks then read
  the homepage only.

### Not verified
- The new `pagespeed.py` blocks were tested against a recorded response shape, not a live call:
  the keyless PageSpeed quota was rate-limited during development.

## [1.26.1] - 2026-11-30

The GitHub Action can now be listed on the GitHub Marketplace. Patch per D-020: metadata only; no
input, output or behaviour change.

### Changed
- **`action.yml` description is under 125 characters,** the Marketplace limit. It was 196, and the
  Marketplace refused to list the Action. A test now keeps the description under the limit and
  checks that the name and branding are present.

## [1.26.0] - 2026-11-30

A report no longer recommends removing a page without checking who uses it, no longer states as
fact what it cannot see inside the company, and says which section of a site the sitemap misses.
Minor per D-020: a new `generate_report.py` option and summary key, a new reconcile key, and new
lint rules; scores and existing keys are unchanged.

### Added
- **Guard on destructive fixes.** A finding whose fix would noindex, delete, remove, redirect,
  consolidate, 410 or disallow pages carries a `guard` in the summary: the action, the pages it
  names, their Search Console clicks and any paid or live use. `--live-pages FILE` reads the pages
  in use: a GA4 paid landing-page export, a Google Ads final-URL report, a JSON list or one URL per
  line (paths match any host). Verdicts:
  - **blocked**: a named page is in paid or live use. The finding moves to Needs a decision, with
    the page and its sessions.
  - **check**: the pages have search clicks. Also Needs a decision.
  - **clear**: both sources were given and neither knows the pages.
  - **unchecked**: a source is missing, or the finding names no page. The finding is never left in
    the Auto lane.

  The HTML finding card shows a "Before acting" row, and the digest adds the guard to the finding's
  line; a blocked or check finding always gets its full line, even past `--digest-max-findings`. "Remove the noindex", "remove from the sitemap", "remove the Disallow line" and an http to
  https redirect are not destructive.
- **Report sources:** a recommendation whose `action` removes, hides or redirects pages needs a
  `guard` note (what was checked and found; warning `unguarded-destructive`) and is never tier
  `Free` (error `destructive-free`).
- **Claims about the company's internals.** `report_data_lint.py` and `report_lint.py` warn
  (`internal-absence`) on a finding that says the company lacks something a crawl cannot see: a
  CRM, lead scoring, call tracking, a content or approval process, a roadmap, a budget, an owner.
  The warning is silenced by `evidence_status: "internal"` in a report source, or by evidence that
  names an interview, a person or an internal export in a Markdown report.
- **Sitemap gaps by section.** `sitemap_checker.py --reconcile` adds `sections`: per first path
  segment, the URLs the sitemap lists, the crawled pages that could be listed, how many of them
  are unlisted (with examples), listed URLs that are noindex, redirect, canonicalised or erroring,
  and, after a complete crawl, listed URLs no link reaches. A section with at least 5 unlisted pages
  that are at least 30% of what was crawled there is one finding, with its pages as examples,
  phrased as a missing section when the sitemap lists none of it.

### Changed
- § 2 says what to do with `internal-absence` and with a guarded fix; the report template documents
  `guard` and the new lint rules; § 26 and the script matrix describe `sections` and `--live-pages`.

## [1.25.0] - 2026-11-30

A site can now be checked for agreeing with itself. A client who verified an earlier report found
their own site giving five to six answers to "how many sources do you connect?" (the homepage, the
integrations page, a page title and llms.txt each said something else), and "HIPAA compliant" still
in llms.txt after the pages were fixed. AI answers quote whichever page they read. Minor per D-020:
one new script; no output of an existing script changes.

### Added
- **`claim_values.py URL`** reads the homepage, the pages it links to (pricing, integrations,
  security, about and customer pages first, up to `--max-pages`, default 30), any `--urls`, and
  `/llms.txt`, one request at a time, and reports:
  - **counts** stated more than one way, grouped by what they count (integrations, customers,
    users, countries, languages, templates, reviews, partners, employees), with one example page per
    number. A number counts when it carries `+` or "over / more than", or sits in a title, heading,
    meta description or llms.txt; years, stat-tile labels and customer outcomes ("unified 200+
    sources", "for 13,000+ employees") are not the site's claim.
  - **compliance claims that conflict:** "SOC 2 certified" and "HIPAA certified" (neither is a
    certification; a list ending in "certified" covers each item), "AICPA certified", SOC 2 Type I
    and Type II on one site, ISO 27001 certified vs aligned, two PCI DSS levels. Every wording found
    is listed; wording variants alone are not findings.
  - **prices off the pricing page** that the pricing page does not state. An amount is a price
    only beside a period (`/month`, per seat) or a pricing word, never beside savings, spend,
    pipeline or funding ("saved $100K", "$5.6B valuation").
  - with `--facts` (the brand facts file `citation_sampling.py` reads): a `false_claims` phrase on
    the site's own pages (high), and prices not in the file's money facts.

  Blog, news and press pages are skipped unless `--include-blog`; single customer stories
  (`/customers/<name>`, `/case-studies/…`) always are. Every finding carries `examples`
  (`url`, `excerpt`, `fetched_at`), so `finding_reprobe.py` can re-check it. Markdown, or `--json`.
  `--polite` / `--delay` for sites that rate-limit.

### Changed
- § 3 step 8 checks that the site agrees with itself before blaming AI answers for wrong facts.
  The script matrix and toolbox list `claim_values.py`; the bundled count is 68.

## [1.24.0] - 2026-11-28

Every finding now says where it was seen and when, and a report can be re-checked against the live
site before it goes out. A client who verified an earlier report re-fetched every site claim first:
one finding did not reproduce because it named no page, and seven held only in part because a
number had moved since it was read. Minor per D-020: a new script and a new summary key; scores and
existing keys are unchanged.

### Added
- **`examples` on every summary finding:** `[{url, excerpt, fetched_at, url_source}]`, up to five.
  A URL the check itself named comes first (`url_source: "check"`). A single-page check falls back to
  the page it read, or to `/robots.txt` and `/llms.txt` for those checks (`"audited_url"`). A
  crawl-wide check that named no page gets no example rather than a guessed one. `fetched_at` is when
  that check read the site, with its UTC offset. `excerpt` is only text a script quoted from the page
  (its `excerpt` or `snippet`), verbatim and cut to 300 characters; a script's `evidence` prose is
  never taken for a quote. The HTML report shows them as a "Seen at" row on each finding card.
- **`examples` on report source findings** (`render_report.py`), same shape; `url` may be a site
  path (`/pricing`). The finding card renders them as "Seen at". `report_data_lint.py` warns
  (`no-example`) on a `measured` or `sampled` site claim with none, accepts an explicit `[]` for
  claims not about a page (Search Console, GA4, a CRM), errors (`bad-example`) on a malformed URL,
  excerpt or date, and warns (`example-undated`) on one without `fetched_at`.
- **`finding_reprobe.py`** re-checks findings before publishing. Given a summary it runs the audit
  again at the same scope (quick or full, polite when the first run was; `--against` reads a
  summary you already re-ran) and matches findings by key: **holds**, **changed** (the same problem
  with different wording, usually a number: correct the copy), **does not hold** (its check ran and
  no longer raises it), or **not re-checked** (its check was unmeasured or throttled on the re-run;
  never counted as gone). For both summaries and report sources it re-fetches each example that
  quotes text, one request at a time, and looks for the excerpt in the markup and the visible text;
  quoted text that left the page does not hold, and a page that does not answer is **unreachable**.
  Examples read more than `--max-age-days` ago (default 7) are listed, and findings that are new on
  the re-run are listed separately. Markdown by default, `--json`, `--output`. Exit 0 when every
  re-checked finding holds, 1 when one changed or does not hold, 3 when nothing could be re-checked.

### Changed
- The full-site audit and client report procedures (§ 2) end with the re-check, and the report
  template documents `examples`. The script matrix and toolbox list `finding_reprobe.py`.

## [1.23.0] - 2026-11-25

A full audit costs far fewer tokens. Before this release a Mode 1 audit read six instruction files
(about 89 KB) and then a 30–50 KB `summary.json`, so roughly 30k tokens went in before any analysis
started. Minor per D-020: new capabilities (`--digest`, `--quick`, `--polite`, `brief.py`, 429 detection, a GitHub Action), a CI context budget, and a restructured audit path; the score,
findings and summary JSON are unchanged.

### Added
- **`generate_report.py --digest PATH`** writes a short Markdown digest of the summary: Health Score
  (or "not scored" below 5 measured checks), group scores, counts, one line per non-info finding
  (ID, severity, lane, kind, fix, traffic at stake), info findings by ID, the action plan by lane,
  open questions, and the change since `--previous`. It is built from the summary, never re-scored.
  On two real audits it was 5.3 KB against a 43.8 KB summary and 3.8 KB against 30.4 KB.
  `--digest-max-findings N` (default 15) caps the full lines and lists the rest by ID, so nothing is
  dropped silently. `--digest -` prints to stdout with progress on stderr. Site text is flattened to
  one line and cut at 240 characters, so a page title cannot add headings or lines to the digest.
- **`generate_report.py --quick`** runs only the checks that read the homepage or a site file
  (robots.txt, headers, sitemap, schema, on-page, entity, AI access): no crawl, PageSpeed or
  backlink sample. With no other output named it prints the digest, so `generate_report.py URL
  --quick` is a one-command snapshot. Its number is labelled "Quick check … NOT a Health Score"
  everywhere: the summary carries `"scope": "quick"` and a `skipped` list, the ten skipped checks
  become one open question (`Q-quick`) instead of ten, no HTML/XLSX/PDF is written (their masthead
  says "Health Score"), `--fail-under` and `--crawl-deep` are refused, and `report_lint.py` errors
  (`quick-score`) on a report that gives a `/100` from a quick summary.
- **Rate-limited sites no longer poison the audit.** A check whose output reports an HTTP 429
  (Too Many Requests) from the audited site is discarded: unmeasured, out of the score, its findings
  dropped, and listed under `"throttled"` in the summary. Checks reading the shared site graph inherit
  its 429s. The digest opens with `⚠ THROTTLED`, the console warns, the checks are one open question
  (`Q-throttled`), and a `--fail-under` gate is inconclusive (exit 3) rather than a fail. PageSpeed and
  Search Console quota errors are not counted. On the summary of a real throttled run (85/100, 93 when
  re-run politely) the detector flags exactly the three checks that hit 429s, and nothing on its clean
  re-run or on eleven live outputs, including a 3.4 MB site graph.
- **`generate_report.py --polite` and `--delay SECONDS`** for sites that rate-limit: one check at a
  time, one worker for `site_graph.py`, `broken_links.py` and `canonical_checker.py`, and a delay
  (default 2 s) between site-graph requests. `--delay` alone implies `--polite`.
- **A GitHub Action.** `uses: mykpono/ultimate-seo-geo@v1.23.0` runs the audit, writes the
  digest to the job summary, prints findings as annotations, and fails the build on `fail-under`
  or `fail-on`. An inconclusive gate (fewer than 5 checks measured, or HTTP 429) warns by default;
  `inconclusive: fail` makes it fail. `quick` cannot be combined with `fail-under` or `report`,
  because a quick check is not a Health Score. Outputs: `score`, `result`, `summary-path`,
  `digest-path`, `report-path`, `exit-code`. Inputs reach `scripts/github_action.py` (CI-only, not
  in the plugin) as environment variables, never through the shell, and a test fails if any
  `${{ }}` expression appears in a `run:` line of the action or its examples.
  `.github/workflows/action-smoke.yml` runs the action from the repository (`uses: ./`) on
  pull requests that change it.
- **Ready-to-copy workflows** in `examples/github-actions/`: `seo-gate.yml` fails a pull request on
  critical findings on staging; `seo-monitor.yml` audits the live site weekly, compares with last
  week's summary, keeps the HTML report, and opens an issue when the gate fails.
- **README: "What an Audit Returns"** with a real quick-check digest of example.com, and a
  "GitHub Action and Scheduled Monitoring" section.
- **A context budget, checked in CI.** `scripts/context_budget.py` (maintainer tool, not in the
  plugin) reads `SKILL.md`'s routing table and reports the bytes and approximate tokens each route
  makes an agent read. `tests/test_context_budget.py` fails when a route passes its ceiling in
  `tests/context_budget.json` (about 10% above today's sizes; a full audit is 33.9 KB against 38 KB),
  when `SKILL.md` passes 16 KB, when a route names a missing file, or when the digest of a
  500-finding run passes 12 KB. Growing a route means raising its ceiling on purpose in that PR.
- **`scripts/brief.py`** runs any one audit script, saves its full output to a file, and prints a
  short view: lists cut to 8 items, strings to 300 characters, maps keyed by URL or path cut like
  lists, deep nesting folded. Every cut says how much it left out, and the script's exit code
  passes through. Only scripts in `scripts/` can be run, by file name. On a live 30-page crawl,
  `site_graph.py --json` printed 3.4 MB and its short view 26 KB; `internal_links.py` went from
  10.9 KB to 5.6 KB and `broken_links.py` from 8.7 KB to 4.8 KB. Most other scripts already print
  under 4 KB and pass through almost unchanged.

### Changed
- **The skill now says "AEO" and "AI search" where people look for it.** The `SKILL.md`
  description, the plugin and marketplace descriptions, the README headline, `GEMINI.md` and the
  Custom GPT instructions name GEO "also called AEO (answer engine optimization)" and list AI Mode.
  The plugin keywords add `aeo`, `answer-engine-optimization`, `generative-engine-optimization`
  and `ai-overviews`. Routing sends "AEO", "AI visibility" and "answer engine optimization"
  requests to § 3. A bare "AEO" goes to § 3 first, then to § 7c for featured-snippet formatting.
- **AI search guidance refreshed against primary sources (checked 2026-11-25).**
  - `references/ai-search-geo.md` cites Google's own guide to generative AI features: still SEO, no
    llms.txt, special schema or chunking needed, and pages made for fan-out queries count as scaled
    content abuse.
  - A new Query Fan-Out section covers Google's definition, Ahrefs' study of 15 million ChatGPT
    fan-out queries, and a mapping method that fills gaps on existing pages rather than adding a
    page per sub-query. § 3 gains a fan-out step, and its quick check now asks whether the brand's
    own pages state its facts, prices and specs.
  - The Reddit advice is rewritten. ChatGPT answers citing Reddit fell from about 1 in 5 to 1 in 43
    between March and September 2026, and those citing Wikipedia from 1 in 7 to 1 in 35, while
    official sources rose. Being the original source now comes first, and the older 47.9% and
    11.3% citation shares are marked out of date.
  - § 24 E-commerce gains a ChatGPT product feed section from OpenAI's feed spec: setup, required
    fields, value formats, the search and checkout flags, and how to audit feed and page agreement.
  - The update timeline adds the September 2026 spam update, the November 2026 core update
    (10 Nov to about 24 Nov) and the December 2026 core update entry listed on 24 Nov.
  - The analytics reference flags the Search Console logging errors that lowered Generative AI
    report impressions on 9–11 Nov and 13–17 Aug 2026.
  - The May 2026 core update is corrected to 21 May – 2 Jun in two files, which had given it as
    completed on 21 May.
- **One file for a full audit.** `references/procedures/02-full-site-audit.md` is now the whole
  Mode 1 playbook. It runs `generate_report.py` with `--digest`, reads the digest first, and ends
  with the ten judgment checks from § 19 that `report_lint.py` cannot make. The script toolbox
  (§ 21), the script matrix, § 19 and the thinking framework are opened only for a script run on
  its own or a rule's full wording. Instructions read for an audit drop from about 89 KB to about
  33 KB (`SKILL.md` plus § 2).
- **`SKILL.md` is shorter (about 20 KB to 14 KB).** Its two routing tables are one table, the mode
  decision tree is a paragraph, and the procedure index is a single line. `SKILL.md` loads on every
  use of the skill, so this saving applies to every task, not only audits.
- `AGENTS.md` and § 21 give the audit command with `--digest`.

## [1.22.1] - 2026-10-01

The skill's files no longer name client or personal projects. Patch per D-020: wording, test data
and fixture names only; no behaviour or output change.

### Changed
- **Examples and test data use fictitious names.** References, script comments, evals and tests
  used real client and project names as examples. They now use `party-co.example` ("Party Co",
  with the competitor "Bloom Party Co Bay Area"), `acme-analytics.example` ("Acme"),
  `mushroom-guide.example`, and "the report design system". Client-specific notes read "a client
  audit" or "a live site", and the namesake example in `entity-optimization.md` is Portland, ME
  vs Portland, OR. A real business phone number in a test fixture is now a 555 number.
- **Test files and test names** that carried a project name are renamed (now
  `tests/test_live_audit_false_positives.py` and three test functions).
- **CHANGELOG** entries for earlier releases describe the same work without the names; their
  GitHub Release notes were edited to match.

## [1.22.0] - 2026-10-01

From an AI facts page built for a local service business (2026-10-01). Its monthly AI visibility panel showed
Google AI Mode and ChatGPT giving a same-market competitor's 4.8/106 rating under the brand's name,
placing the business in a better-known town of the same name in another state, inventing a street address for a
service-area business, and quoting corporate buyers the $200 private-event price rather than the $800
corporate minimum. The facts check could detect the first and last only partly, and the skill had no
guidance on the fix. Minor per D-020: a new fact type and a new optional facts-file key.

### Added
- **Segment-scoped facts in `citation_sampling.py --facts`.** A fact may carry `"context"` terms,
  e.g. `{"field": "price (corporate)", "type": "money", "value": [800], "context": ["corporate",
  "office party"]}`. It is judged in sentences that use a term, and in any sentence of an answer
  whose prompt uses one, unless that sentence names another scoped fact's term. Unscoped facts of
  the same type leave those sentences to the scoped fact. A corporate prompt answered with the
  private price is now wrong, where it used to read as an official price. Findings for a scoped fact
  give the segment in the fix and the falsifiability line.
- **`rating` fact type.** `{"type": "rating", "value": 5.0, "count": 40}` reads "4.8 stars",
  "4.8/5", "4.8 out of 5", "4.8-star rating", "rated 4.8" and the review count after it. A rating
  more than 0.05 off, or a count more than 25% off, is wrong. "5-star service" is not a rating.
- **Money keywords** now include "start at", "minimum", "package" and "packages".
- **`references/brand-facts-example.json`** gains an enterprise-scoped price and a G2 rating, and a
  test now loads it so it can't fall out of step with the validator.
- **Brand Facts Page** section in `references/ai-search-geo.md`: one crawlable HTML page as the fix
  for wrong-fact findings. Statements, not commands to AI ("AI must" wording is flagged as weak);
  corrections as FAQPage Q&A that name the brand; prices by segment; one data source for the page
  and llms.txt; About page, llms.txt and sitemap links, then GSC live test and Request Indexing; an
  honest note that GBP and knowledge-graph errors are only partly fixed on-site; measure with the
  next ≥5-run panel. Also a line in GEO Medium Effort.
- **Three disambiguation rows** in `references/entity-optimization.md`: a same-market competitor with
  a similar name, a namesake in another place, and a service-area business given an invented address.
- **llms.txt notes that dodge the question** ("pricing is custom; call us") leave the model to pick a
  number: state starting prices per segment, and link the facts page.
- **GSC Request Indexing steps** in `references/crawl-indexation.md`: the order (inspect, TEST LIVE
  URL, REQUEST INDEXING), and why a hand-built `inspect?...&id=<URL>` deep link returns a 404.
- **Eval 17**: wrong brand facts in AI answers and an "AI instructions" page request, with a fixture.

### Fixed
- **A competitor whose name contains the brand's was read as the brand.** With brand "Party Co",
  "Bloom Party Co Bay Area has a 4.8 rating" counted as a statement about Party Co even when the
  competitor was listed in `others`. A brand mention inside a listed competitor's longer name now
  belongs to the competitor.

## [1.21.3] - 2026-09-29

1.21.2 let the image check reach a live site's real hero, and it then asked that hero for a
`srcset` it should not have. Patch per D-020: one behaviour fix, plus an additive output key.

### Fixed
- **A cover-fitted hero was told to add `srcset`.** `image_checker.py` raised "First <img> has no
  srcset attribute." for a live site's hero poster, a 1920x696 `<img>` styled
  `position:absolute; inset:0; width:100%; height:100%; object-fit:cover` in a `min-height` hero.
  On a 375x812 phone its box is 375x946 CSS px, so `cover` draws the file 2608px wide: the 1920px
  source is already below display resolution, and a `srcset` would make phones pick smaller,
  blurrier files. When the LCP candidate has no `srcset` and is `object-fit: cover`, the warning is
  replaced by an info-level data gap, "LCP image is object-fit: cover; srcset not assessed.", which
  names how cover was detected. Detection, in order: the image's inline `style`; a rule in a
  same-page `<style>` block (including `@media`) whose selector's last compound (`img`, `.class`,
  `img.class`, `#id`) matches the image; otherwise a heuristic, a decorative image (`alt=""`,
  `aria-hidden`, `role=presentation`) inside an `aria-hidden` ancestor, or with a background-style
  class (`poster`, `backdrop`, `background`, `bg`) on itself or its parent, or an inline
  `width:100%; height:100%`. Not seen: external stylesheets (never fetched), styles applied by
  script, and rendered layout, so a cover image in a box wider than itself, where `srcset` would
  help, is not told apart. The JSON gains `lcp_srcset` (`assessed`, `has_srcset`, and when not
  assessed `reason` and `detected_by`: `inline-style`, `css` or `heuristic`). Wording and severity of
  the normal finding are unchanged, so `--previous` still matches.
  On that site (live, 2026-09-29) the medium finding is gone and the info note names `css`:
  the site inlines its stylesheet in a `<style>` block. Overall score is unchanged at 96, as the
  missing-srcset warning never carried a deduction; findings go from 1 medium + 8 info to 9 info.

## [1.21.2] - 2026-09-29

A live audit of a local-services site raised three medium findings the page does not have, and the
sitemap check fetched every URL with TLS verification switched off. All four are fixed; on
that site the three false findings are gone and the overall score moves from 95 to 96.
Patch per D-020: behaviour fixes, plus additive output keys.

### Security
- **`sitemap_checker.py` did not verify TLS certificates.** Its URL health check passed
  `verify=False`, so a sampled URL with an expired or wrong certificate read as a healthy page,
  and every run printed `InsecureRequestWarning`. Requests are verified now; a certificate
  failure is named in the result (`tls_verification_failed: ...`) and raised as a High finding
  listing the URLs, never retried unverified. Every fetch in the default path (robots.txt,
  sitemaps, the URL sample) also follows redirects one hop at a time through
  `url_safety.get_validated()`, so a sitemap `<loc>` that redirects into a private network is
  refused, as `site_graph.py` and `page_network.py` already did.

### Fixed
- **Image and aria-label links were "links with no anchor text".** `internal_links.py` read only
  a link's visible text, so client-logo links (`<a><img alt="Intuit"></a>`) and card links named by
  `aria-label` were counted as empty (9 on the audited homepage), although the finding's own fix
  says aria-label or alt is the remedy. Links are now read by their accessible name: `aria-label`,
  then `aria-labelledby` when its ids resolve, then visible text, then image `alt` and SVG
  `<title>`, then `title`. `site_graph.py` records the same name, so the anchor audit and
  navigation checks agree with the empty-anchor count (`site_graph.accessible_name()`).
- **A decorative header logo was judged as the LCP image.** `image_checker.py` took the first
  `<img>` in the document, which on the audited site is a 52px logo with `alt="" aria-hidden="true"`,
  and asked for `fetchpriority="high"` on it. The LCP candidate now skips images whose declared
  width and height are both under 200px, and decorative images (`alt=""`, `aria-hidden`,
  `role=presentation`) unless their declared size is large (a hero poster is often `alt=""`). A
  `<link rel="preload" as="image" fetchpriority="high">` satisfies the fetchpriority check;
  attribute names are read case-insensitively (React writes `fetchPriority`). LCP findings now
  carry the candidate's `src` as evidence. Finding wording is unchanged, so `--previous` still
  matches. On that site the check now reaches the real hero and reports that it has no
  `srcset` (true: `/img/hero-slide.webp` is served at 1920px to every screen).
- **Phone numbers and dates were claims needing citations.** `content_quality.py` counted every
  regex hit on the whole page, so the last four digits of a phone number (8 times on
  the audited site), review dates, `© 2026`, `Last updated: ...` and "since 2019" produced "1 claim(s)
  appear to need stronger citation support". Claims are now counted per sentence in the page's own
  content: header, nav and footer, `tel:` links, phone numbers, dates and years, copyright and
  "last updated" lines are left out. The finding names up to three of the sentences it counted
  in its evidence (also `claim_examples` in the JSON). The score deduction is unchanged.

## [1.21.1] - 2026-09-28

The report stops raising false Critical and High findings that a live run on posthog.com and
smashingmagazine.com exposed, and every finding a person must act on now says what to do. The
shared site crawl checks every redirect hop and reads the sitemaps robots.txt declares. The rest
of the 2026-09-28 full review is fixed too: Search Console and CrUX scripts that crashed or
miscounted on real data, a GA4 sign-in path that did not exist, JSON-LD in `@graph` read as one
"Unknown" node, and docs that contradicted the skill's own stance. Patch per D-020.

### Security
- **`site_graph.py` followed redirects into private networks.** `fetch_url` validated the first
  URL, then let requests follow redirects unchecked, so a public page, sitemap `<loc>` or crawled
  link that redirected to `169.254.169.254` (cloud metadata), loopback or an RFC 1918 host was
  fetched, and its title, H1 and links went into `site_graph.json` and the report. The same
  validate-then-follow gap was in `page_network.py --llms-txt` (`requests.get` follows by default)
  and `link_profile.py` (`urlopen` follows on its own). All three now follow redirects one hop at a
  time, validating each (at most 10), as `fetch_page.py` and `crawl_adapter.py` already did:
  `site_graph` and `page_network` through a shared `url_safety.get_validated()`, `link_profile`
  through a validating urllib redirect handler. Checked live: an httpbin redirect to the metadata
  address is refused by all three before any request is sent.
- **A malformed port crashed the fetch instead of being refused.** `url_safety.validate_url`
  raised `ValueError` on `http://host:99999/` or `:abc`, so a hostile `Location` header aborted
  `fetch_page` (and with it a `generate_report.py` run). It now returns "invalid port".

- **Public IPv6 literals were refused and CGNAT addresses were not.** `url_safety.normalize_url`
  dropped the brackets from `http://[2606:4700::1111]/`, so every IPv6 literal failed validation;
  `100.64.0.0/10` (RFC 6598) was not blocked; an IPv4-mapped IPv6 address is now judged as its IPv4
  form.
- **`ga4-oauth-token.json` was not gitignored**, although `ga4_report.py` reads it from the repo
  root by default and the Search Console token beside it was.

### Fixed
- **Sitemaps declared in robots.txt were never read.** robots.txt is served as `text/plain`, and
  `site_graph.fetch_url` kept bodies only for HTML and XML, so its `Sitemap:` lines were dropped
  and discovery fell back to four guessed paths. bbc.com read as a *complete* sitemap of 5 URLs
  (its `/sitemap.xml`) while robots.txt declares dozens of sitemaps, and every absence claim gated
  on a complete sitemap was made against those 5. robots.txt is now read; a crawled page served as
  `text/plain` is still not a page. A sitemap robots.txt declares that fails to load, or loads but
  is not XML, is now a stated reason and marks discovery incomplete; it used to vanish.
- **Every page with labelled SVG icons got a Critical "Multiple `<title>` tags".** `parse_html.py`
  counted the `<title>` inside inline SVG (and MathML), which names the icon for screen readers.
  Both sites have one document title and were flagged. Only titles outside `<svg>`/`<math>` count
  now, and an icon's label is never read as the page title.
- **A SaaS company was told (High) to add LocalBusiness schema.** `local_signals_checker.py` read
  its address and map signals from the whole HTML, JSON-LD included, so posthog.com's
  `Organization.address` (its head office) counted as a local business. Address and map signals
  are now read outside JSON-LD (`jsonld.without_script_blocks()`, the same pattern as
  `script_blocks()`); a LocalBusiness block and a visible address with a phone link still count.
- **A display-only check could fail a CI gate.** `navigation_checker.py` emits High, which is the
  report's critical level, although navigation carries no score. Findings from `page_types`,
  `navigation`, `architecture` and `search_performance` are now capped at medium in the report
  and summary JSON; the new `severity_capped_from` field keeps what the script said.
- **The PageSpeed panel showed "—" for LCP, INP and CLS even when measured.** It read
  `field_data` / `lab_data`, keys `pagespeed.py` never writes; it reads `metrics` now, in the HTML
  and the XLSX ("2,340 ms (fast, field)"). The CrUX CLS percentile, which the API sends ×100, is
  divided by 100 (it printed "5 (target: <0.1)").
- **Findings with no fix and no evidence.** `security_headers.py`, `broken_links.py` and
  `internal_links.py` raised bare strings, which reach the report with neither: a Critical
  "5 security headers missing" named none of them. All three emit structured findings with the
  affected URLs or headers and a fix. Missing hardening headers on an HTTPS site are medium (the
  middle tier of `references/technical-checklist.md`); no HTTPS stays critical. A page with no
  links in its HTML is an open question pointing at `--render always`, not a defect. An
  unreadable HSTS `max-age` is reported instead of silently skipped. Finding codes are those
  earlier runs recorded, so `--previous` still matches, and these three checks score as before.
  The overall score moves only where local signals no longer apply (a non-local site's local
  check is now left out, as it always was for sites with no address at all).
- **Search Console, CrUX and GA4 scripts on real data.**
  - `crux_history.py` crashed on every real response: the CrUX History API returns plain numbers
    (and `"NaN"` for missing periods) in `densities`, not objects. Missing periods are now `None`,
    printed "n/a (no data)", never 0. The script had no tests.
  - `gsc_insights.py` raised `TypeError` when the previous window had no rows or every current
    query was machine traffic, which took out `--all` and `generate_report.py --gsc-property`. When
    human position worsened while blended improved it printed "132% of the apparent gain is a
    change in who searches"; the share is now stated only between 0 and 100%, else said in words.
    The previous window now sets spike-topic queries aside too, so both windows compare one basis.
  - `gsc_query.py --days 28` and `ga4_report.py --days 28` fetched 29 days; they now match
    `gsc_insights.py`. `--top-queries N` / `--top-pages N` asked the API for N rows (ranked by
    clicks) and then sorted those by impressions; they now page through every row (up to 100,000)
    before ranking, and say when the cap cut it.
  - `index_coverage_diff.py` summed "Indexed, though blocked by robots.txt" (indexed pages) into
    "Blocked by robots.txt", and left "Blocked due to other 4xx issue" unclassified. Current
    Search Console wordings now map to their reasons; the first is its own "expected" bucket.
  - `conversion_reconcile.py` rejected a GA4 UI export ("need a month/date column"): the blank line
    after its `#` comment block became the header. `gsc_ai_import.py` read "1.234" as 1 and turned
    unreadable impressions into 0; locale formats now parse and unreadable cells are counted and
    left out. `gsc_export.py` swallowed sitemap fetch errors and ended "No URLs to inspect".
- **GA4 had no working sign-in.** `google_auth.py login` asks only for Search Console access, and
  `ga4_report.py` / `ga4_audit.py` needed a service account or a hand-made token. `login --ga4`
  (opt-in; plain `login` is unchanged) also grants read-only Analytics, GA4 scripts fall back to
  that saved login, a Search-Console-only login asked for GA4 says to run `login --ga4`, and a
  refresh keeps every scope the token holds. `google-analytics-data` joins `requirements-gsc.txt`
  and `google_auth.py setup`. `google_api_tier.py` no longer tells users to create credentials in
  Google Cloud.
- **JSON-LD in `@graph` and odd-case `type` attributes.** `jsonld.nodes()` expands `@graph`, so a
  Yoast or Rank Math page lists its real types (yoast.com: WebPage, ImageObject, BreadcrumbList,
  WebSite, Organization) instead of one "Unknown" node, and retired-type, FAQ-parity and
  preferred-sources checks see them. Every JSON-LD reader now matches `type="application/LD+json"`
  and padded values: `parse_html.py` through `jsonld.script_blocks()`, and `article_seo.py`,
  `entity_checker.py`, `ecommerce_schema.py`, `maps_checker.py`, `drift_monitor.py` through the
  new `jsonld.soup_blocks()`.
- **Pages the audit cannot read no longer score.** A JavaScript shell with under 50 words of text
  used to score readability 0 at weight 8; it is now "not measured" and drops out of the Health
  Score. A homepage answering 4xx/5xx no longer has its error page audited: the seven page-level
  checks are unmeasured with the status as the reason, and no "Missing H1" is raised for it.
  `fetch_page.py` reads a page with no charset header as UTF-8 (or its `<meta charset>`), not
  ISO-8859-1, so non-ASCII titles and their lengths are right.
- **Smaller defects from the review.**
  - `redirect_checker.py --graph` walked with HEAD, so a server answering HEAD with 403/404/405/501
    put every URL in "redirects to an error page"; such a hop is now retried with GET.
  - `page_network.py` called an endpoint open to write calls when a CDN added
    `Access-Control-Allow-Origin: *` to a 404 or 405; the preflight must now succeed and allow
    the method.
  - `finding_verifier.py` merged findings keyed `title`/`issue` into one and crashed on
    `generate_report.py --json` output; it now keys on the first present of
    finding/title/issue/observation plus section/url, and accepts either shape.
  - `report_data_lint.py` checked absence claims ("N orphan pages", "no hub") only on
    opportunities; defects must now show a complete inventory too.
  - `parse_html.py`, `image_checker.py` and `meta_lengths_checker.py` lose a dead lxml branch that
    could never be taken; `parse_html.py` reads a non-UTF-8 saved page instead of crashing.
- **`programmatic_seo` scored differently on every run of the same site.** Page links were
  deduplicated through a `set`, whose order Python randomises per process, so the capped crawl
  sampled different pages each time: posthog.com scored 27, 43, 43 and 0 on four runs, moving the
  Health Score about 2 points by chance. Links now keep page order. Found in this release's live
  verification runs.

### Documentation
- `extensions/dataforseo/README.md` verified with `backlink_analyzer.py --source dataforseo`, a
  value the script rejects; it now shows the MCP → CSV → `--source csv` route.
  `tests/test_documented_commands.py` now also checks `agents/`, `extensions/`, `chatgpt/`,
  `README.md` and `GEMINI.md`.
- Script counts disagreed across ten files (24, 27, 35, 45, 54, 56). The manifests say 65, the
  number in `references/audit-script-matrix.md`, and the prose drops the number; procedure ranges
  say §1–§26 everywhere (some said §1–§21 or §1–§25). A test derives both from the repo.
- The full-audit worked example treated "Missing FAQPage schema" as a finding, and the competitor
  procedure called llms.txt "clearer indexing signal"; both now follow the skill's stance (D-016;
  Google ignores llms.txt), as does eval 12's expected text. `industry-templates.md` points to the
  FAQ rich-result retirement.
- `robots_checker.py` gains `cohere-ai` (training), the one crawler the GEO reference listed and the
  script did not; scoring is unchanged (only search-role crawlers score). A test now checks the
  reference table against the script in both directions.
- `generate_report.py --accent` help said the default was teal; it is blue `#0057B7`.

## [1.21.0] - 2026-09-27

Search data and the site's crawl now say what to fix. It covers Search Console, GA4 and the
shared site graph. `gsc_insights.py` turns query x page rows into ranked lists (striking distance, low CTR against
the site's own curve, cannibalisation, decay, a serve map), reports figures on a human-only
basis with machine queries set aside, and tells machine topic spikes from real interest.
`generate_report.py` joins page clicks to every finding so the action plan can order work by
traffic, and `google_auth.py` signs every user in to Search Console once. New checks:
`index_coverage_diff.py` (Page indexing week over week), `link_opportunities.py`,
`redirect_checker.py --graph`, an in-content anchor audit in `internal_links.py`, brand facts in
AI answers (`citation_sampling.py --facts`), a GA4 conversion audit (`ga4_audit.py`), demo
requests reconciled across two sources (`conversion_reconcile.py`) and the first-party write
endpoints and tag load of a rendered page (`page_network.py`). `report_lint.py` now holds a
written audit to one next action and no unsourced numbers. Minor per D-020: new capability. The
Health Score is unchanged. Known limit: the bundled OAuth client is empty, so `google_auth.py
login` needs `--client-secrets` until the maintainer's client ships.

### Added
- **Topic spikes: `gsc_insights.py --topic-spikes`.** Topics whose impressions jumped since the
  previous window. A query spikes at 20+ impressions and 5x the previous window. Spiking
  queries are grouped by the term covering the most impressions, and clusters merge when
  either's top term is among the other's top four. Each topic gets a verdict:
  - **machine-suspect:** 80%+ of its impressions already machine or agent-like, or the rest
    fall short of a human floor CTR at Poisson P < 1e-6;
  - **real interest:** clicks doubled, reached 10, and reached what people bring at the floor
    CTR;
  - **unclear:** anything else.

  Each topic lists the pages Google showed and its top queries. Queries of a machine-suspect
  topic that the per-query rules left as human are set aside too (`spike_topic`), so the
  human basis and the other analyses drop them. Findings: `topic_spike_non_human` (Decision)
  and `topic_spike_real_interest` (opportunity). `--all` includes it.

  Built on 28,768 real query rows from a B2B SaaS client:
  - the ad-fraud topic is found as one: 36 queries, 1,836 -> 1,052,907 impressions, 1 click;
  - a news topic ('astra / claude fable', 0 -> 13,089 impressions, 268 clicks) is found as
    real interest;
  - the share of the Aug-Sep position gain that is non-human moves from 56% to 62%.

  The real data shaped two rules. First, "ad fraud" and "click fraud" split until the merge
  looked past the top two terms. Second, a topic with 11 clicks on 42k impressions was called
  real interest until clicks had to reach the floor expectation too. What it does not
  explain: on the human basis, the median CTR at position 3 is still 0% (84% of those
  queries have no clicks in both windows). That is structural, not a spike.
- **What a rendered page calls: `page_network.py`.** `render_page.py --network` now
  records every request a page makes. URLs are kept without query strings, since tracker
  hits carry emails and IDs, and no header value is kept except CORS and content type.
  `page_network.py` renders the given pages and reports:
  - **first-party write endpoints with no key that answer any origin.** A `POST`, `PUT`,
    `PATCH` or `DELETE` is checked against the page's own response and one `OPTIONS`
    preflight from a foreign origin; the script never sends a `POST`;
  - **the API-shaped URLs a site advertises in `llms.txt`** (`--llms-txt`), and any
    endpoint given with `--endpoint`;
  - **tracking vendors and third-party hosts per page**, with a tag-load finding at 10+
    vendors.

  This is F26 from a client audit: the site's chat widget called
  an `agent.` subdomain's `/ask` endpoint from every browser, with no key and `Access-Control-Allow-Origin: *`,
  and a crawl saw only the `llms.txt` line. Built against live sites, whose false positives
  shaped the rules:
  - open CORS on `GET`s of public data (posthog.com's 43 Gatsby page-data files, Cloudflare's
    OneTrust files, Vercel's Next.js prefetches) is not a finding;
  - self-hosted analytics ingestion (PostHog's `/e/`, `/flags/`) and tag proxies (a client's
    `/_tag/`) are not APIs;
  - HTML pages that look API-shaped (a client's `/mcp/<source>` pages in `llms.txt`) are
    skipped, and a 403 HTML refusal is not read as authentication.

  On the client's site the widget is gone, the endpoint is still open, and the homepage loads 13
  tracking vendors from 43 third-party hosts.
- **GA4 conversion audit: `ga4_audit.py` (Tier 2).** It checks a conversion event before
  anyone quotes it:
  - events from test and preview hosts, or any host not listed with `--production-host`;
  - burst days, with the same rule `conversion_reconcile.py` uses, so both rulers are
    cleaned alike;
  - repeat firing, as events per user by month;
  - tracking steps: a month where events per 1,000 sessions rise by half or fall to two
    thirds while sessions hold, reported as a Hypothesis with the month to check in the tag
    manager history;
  - the share of organic sessions with landing page `(not set)`.

  `--save-monthly` writes the clean monthly series by channel that
  `conversion_reconcile.py --ga4` reads. `--save-rows`/`--replay` work without credentials.
  These are the questions a client audit report could not answer from GA4: 108 July
  events from one visitor, an unexplained step between August and September 2025, and 10.9%
  of organic landing pages `(not set)`.
- **Demo requests on two rulers: `conversion_reconcile.py`.** A client audit report
  headlined a 44% fall in GA4 organic demo requests, while the client's CRM showed the
  number of distinct clean business people asking for a demo rising 7%. The raw series was
  contaminated three ways: a spam burst, the team's own tests from developer and preview
  hosts, and repeat submitters. The script reads a CRM export (one row per submission;
  columns found by name, `--map` to override) and optional monthly GA4 form events (the API
  or UI export, filtered by `--ga4-channel`). It sets aside, each with a reason:
  - internal addresses;
  - test hosts: localhost, `*.amplifyapp.com`, `*.vercel.app`, staging and preview hosts,
    and anything not a `--production-host`;
  - burst days: 4x the trailing 28-day median and 30+ submissions, plus the decaying tail;
  - free mail, with `--business-only`.

  It counts distinct people per month (organic and qualified where the CRM has them) and
  reports submissions per address. `--compare` puts every ruler side by side. The findings
  name contamination above 10% a month, repeat submitters, and rulers that disagree
  (opposite directions, or 20+ points apart). Burst days are set aside whole, and the output
  estimates the real submissions lost with them.
- **Human-only Search Console figures: `gsc_insights.py --human-basis`.** Search Console
  has no user agent, so rank trackers, scrapers and agents arrive as queries and move
  site-level position, CTR and impressions. A client audit report read a position gain
  that the client's own board showed was mostly machine traffic. Each query is now labelled:
  - **machine** when its text is machine-shaped (search operators, URLs, quoted-phrase
    templates, scraper syntax);
  - **machine** when its clicks are impossible for people: on positions 1-20 with 500+
    impressions, fewer clicks than a floor CTR of 0.2% / 0.1% / 0.05% allows at Poisson
    P < 1e-6;
  - **agent-like** at 12 or more words.

  `--human-basis` reports blended vs human-only figures, the change against the previous
  window with the share of the position gain that is non-human, the queries set aside with
  their reason codes, and the pages mostly shown to them. It emits one Decision finding when
  10% or more of impressions, or 25% or more of the gain, is non-human. `--all` includes it,
  which adds one request. Striking distance, low CTR and cannibalisation now read human
  queries only, so no title rewrite is proposed for a query no person typed;
  `--include-machine` restores the old behaviour.

  Calibrated on 28,768 real query rows from a B2B SaaS client. On Sep 2-15 2026, 41% of impressions were
  machine or agent-like and earned 8 clicks, and 56% of the position gain since Aug 18-31 was
  non-human. A site's own CTR curve could not find this: The client's median CTR was 0% at
  every position, so the floor is fixed.
- **Search Console sign-in for every user: `google_auth.py`.** `setup` installs the Google
  libraries into the skill's own venv (`~/.config/ultimate-seo-geo/venv`). `login` opens a
  browser, signs in with the skill's OAuth client, so no Google Cloud project is needed, and
  lists the properties the account can read. `status` and `logout` (revokes, then deletes)
  complete the set. Access is read-only (`webmasters.readonly`); the scripts never write to
  Search Console. The token is saved once per user outside the skill folder
  (`~/.config/ultimate-seo-geo/gsc-token.json`, mode 600), so every installed copy reads it
  and a plugin update no longer loses it. `gsc_query.py`, `gsc_insights.py`, `gsc_export.py`
  and `google_api_tier.py` load credentials through it, in this order: service account,
  `GSC_CREDENTIALS`, the login token, then the old `gsc-oauth-token.json` in the skill folder.
  A Search Console script run without the Google libraries re-runs itself in the skill's venv.
  A revoked or expired sign-in now says to log in again instead of printing Google's raw error.
  `gsc_export.py --no-browser` works again: it called `run_console()`, which
  google-auth-oauthlib 1.x removed. The bundled client ID is empty until the maintainer's
  OAuth client is created; until then `login` names `--client-secrets` as the way in.
- **`gsc_insights.py`: Search Console opportunity analysis (Tier 1).** One run fetches query x
  page rows for the last 28 days (paged past the API's 25,000-row limit, with a
  `--max-rows` cap it reports when reached) and reports:
  - **striking distance:** average position 8-15 with at least 200 impressions, plus the upside
    at the property's own position-3 CTR;
  - **low CTR:** CTR below half **the property's own median CTR** at that rounded position.
    It replaces the fixed industry table, and a bucket with fewer than 5 rows reads
    "cannot compute";
  - **cannibalisation:** a second URL holding at least 10% of a query's impressions. Fragment
    URLs (`/pricing#faq`) are merged first, so jump links are not reported as competing pages;
  - **decay:** clicks down at least 20% in the latest window and also down in the window
    before it. The page is tagged seasonal when the same two windows fell a year earlier;
  - **serve map:** `--serve-map targets.csv` compares the page you intend for each query with
    the page Google shows.

  Each analysis that finds something emits one finding in the report shape. Redirect advice is
  always Assisted. `--save-rows` and `--replay` analyse saved rows without credentials.
- **Traffic at stake in `generate_report.py`.** `--gsc-property sc-domain:example.com` runs
  `gsc_insights.py` as a new display-only check, *Search performance*, which is never weighted.
  Its page clicks are joined to every finding. `--gsc-pages Pages.csv` does the join from the
  Performance report's Pages export (or `gsc_query.py --dimension page --json` output) without
  API access. How each finding is charged:
  - a finding that names URLs of the audited site is charged their clicks;
  - one from a check that audits only the report's page is charged that page;
  - one from a site-level check (robots.txt, headers, sitemaps) is marked site-wide with no
    figure;
  - anything else, and every data gap, gets no figure.

  Other hosts' URLs, such as broken external links, are never charged. Findings show a
  "Traffic at stake" line, and plan items show "N clicks at stake". Inside each severity, the
  action plan puts site-wide findings first, then the most clicks. The summary JSON gains
  `findings[].traffic_at_stake` and `search_console`, both additive in `schema_version` 2 and
  both `null` without Search Console data. A run without Search Console data orders exactly as
  before.
- **`index_coverage_diff.py`: Page indexing week over week.** The Page indexing report is not in
  the Search Console API, so this reads two of its exports: the zip, the unzipped folder or the
  Critical issues CSV. It compares every reason and the Indexed / Not indexed totals from
  Chart.csv. A reason counts as moved at 50 URLs, or at 5% of a change of at least 10 URLs, so
  2 -> 3 pages is not a "50% rise". Each reason is classed as:
  - technical: robots.txt, noindex, 4xx/5xx, redirect errors;
  - quality: "Crawled - currently not indexed" and duplicates. Every appearance says
    resubmitting does nothing;
  - discovery: "Discovered - currently not indexed";
  - expected: redirects and alternates.

  `--shipped` ties each move to a line of shipped work by keyword, and says so when no line
  matches. The script names one reason to investigate: technical rises first, then a fall in
  Indexed, then quality and discovery. An expected rise that a shipped note explains comes last.
  `--examples OLD NEW` diffs one reason's example URLs and `--sitemap` marks the ones that are
  submitted; Search Console caps those lists at 1,000, and the output calls them a sample. A file
  that is not a Page indexing export fails with an error instead of reporting nothing.
- **Anchor audit in `internal_links.py --graph site_graph.json`.** The script reads anchor text
  per linked-to page from the shared site graph, which `generate_report.py` now passes it.
  - **In-content links only.** It leaves out header, nav, footer and breadcrumb links, and links
    that repeat on 80% of pages (div-built footers).
  - **Vague anchors are flagged.** It reports vague anchors ("read more", "continue reading",
    "click here") and the pages reached only through them. A generic word that is the target's
    own path word is not vague: "Go" naming the Go language on developers.cloudflare.com and
    posthog.com was a first-draft false positive.
  - **Repeated anchors are data, not findings.** Each page's anchor mix appears in the output, but
    a repeated anchor is never flagged. On four real sites the most repeated anchors were template
    calls to action, and Google does not penalise repeated internal anchors.
  - **The score does not move.** The one finding is `low`, which the internal-links score never
    charges. The report's Internal links panel shows the audit.
- **Two report rules in `report_lint.py`: one next action, and no number without a source.**
  - **Next action.** A full audit's Executive Summary must name exactly one
    `Next action: <one change, the page or template, the finding it closes>`. A missing or empty
    line is an error, and so is a numbered or bulleted list there. The § 2 template (procedure
    02, AGENTS.md, the ChatGPT instructions) now carries the line in place of the old "single
    highest-impact action" prose, and the eval-1 fixture was updated to match.
  - **Unsourced numbers (warnings).** Click, impression, session, visit and CTR figures raise a
    warning when the `--summary` shows no joined Search Console data. So do forecasts ("increase
    traffic by 30%", "+15–30% CTR") with no basis on the same line. These are warnings, not
    errors, because the lint cannot see GA4.
  - **What does not count.** Thresholds ("fewer than 100 monthly organic sessions"), click depth
    ("within 3 clicks of the homepage") and any line that says "cannot compute" are not claims.
    The first two patterns come from the saved real eval responses, where the traffic rule then
    raised nothing.
  - The template now says it plainly: a number the data cannot support is written as
    `cannot compute from this data`, with what would supply it.
- **Brand-fact check in `citation_sampling.py --facts brand.json`.** It checks recorded AI answers
  for wrong statements about the brand. The template grid gains an `answer` column, and a facts
  file lists the official founding year, HQ, founders, prices, yes/no claims ("free plan") and
  never-true phrases ("acquired by"), each with the page that states it; see
  `references/brand-facts-example.json`.
  - **What it reads.** Only sentences that name the brand, plus a pronoun sentence straight after
    one. A value must follow its keyword closely, and "does not have a free plan" counts as the
    opposite claim.
  - **Other companies' facts are left out.** It skips a statement in parentheses that do not name
    the brand ("Mixpanel (founded 2009)"), one with a listed competitor between the brand and the
    keyword, one after a contrast ("compared to Mixpanel's $49"), and an introductory "Unlike
    Amplitude, which is based in…".
  - **What it reports.** For each fact: how many answers state it, how many get it wrong (with a
    95% Wilson interval, per engine) and the wrong sentences quoted. Each wrong fact becomes one
    finding that names the page to correct and the third-party profiles. It runs on its own or
    with `--domain` citation scoring. Price mismatches are hypotheses, because answers quote old
    plans.
- **`link_opportunities.py`: pages that should link to a money page.** It takes the shared
  site graph, a `--target` URL and `--terms` and/or the target's Search Console `--queries` (a
  text list or a `gsc_insights.py --save-rows` file). It lists pages that name the topic in their
  own content but do not link to the target from it, each with the sentence to put the link in and
  the anchor: a Search Console query when one is in the sentence, else the term as written.
  - **What counts as linked.** A page linking only from the navigation stays a candidate, marked
    as such, because a link in the text still adds context. A page whose canonical is the target,
    or a `www.` copy of it, is the target itself.
  - **What counts as a mention.** Link text is blanked, so a term that is already another link's
    anchor does not count. Page furniture is not a sentence to link from: breadcrumbs, pipe bars,
    carousel controls, Title Case headings and link-dense lines.
  - **Product names are not the term.** A term followed by another capitalised word is part of a
    different name ("Workers AI" for `/workers`).
  - **Coverage.** At most `--max-fetch` candidates are read: those naming a term in their title or
    H1 first, then the target's own section, then the shallowest. The output counts the unread
    ones. `--gsc-pages` orders the results by the source page's clicks.
  - **Calibration.** Checked on 40-page graphs of posthog.com, a local-services site,
    developers.cloudflare.com and smashingmagazine.com. Every first-draft false positive is now a
    named test.
- **Site-wide redirects in `redirect_checker.py --graph site_graph.json`.** It follows every
  internal link whose URL, as written, is not where its page ends up, hop by hop (every hop still
  passes the SSRF guard), and ranks them by how many pages link to them.
  - **What counts as a redirect.** The written URL is compared, not the page key, so a
    `/gallery` → `/gallery/` hop counts. Query-string variants are not suspects (moz.com's
    `?utm_content=` links), and a suspect that serves directly is not reported as a redirect
    (smashingmagazine.com serves both `/category/x` and `/category/x/`).
  - **Two findings, split by risk.** Chains of 2+ hops, loops and redirects that end in an error
    are `Assisted`, because the redirect rules change. Single hops are `Auto`: update the links.
    Temporary 302/303/307 hops are called out.
  - **Real finds.** Navigation links that redirect on 34-39 of 40 pages at python.org (one a
    302), backlinko.com and moz.com; header, nav and footer links are flagged as fixable once in
    the template.

### Changed
- **`gsc_query.py` returns one row per page.** Search Console reports jump links and sitelinks
  as their own URLs, so a long post with a table of contents was split across several rows and
  any one row undercounted the page. On a client audit, per-post impressions for the
  ad-fraud posts were read from single anchor rows (`#what-is-ad-fraud`), about half the page
  total the client measured. Page rows are now summed across fragment, query-string,
  trailing-slash and host-case spellings (`gsc_insights.page_key`). Position is re-weighted by
  impressions, CTR is recomputed, and each merged row lists its `merged_urls`. `--top-pages N`
  now fetches `--limit` rows, merges them, and ranks by impressions as its help text always
  said. Before, it asked the API for N rows in click order, which missed anchor rows below the
  top N. The JSON adds `property_type` (`domain` or `url_prefix`), `page_normalization`,
  `truncated` and `limits`. The limits say that fragment sums are an upper bound and that domain
  and URL-prefix figures never add. `--keep-fragments` returns the raw rows.
- **`check_version_sync.py` reads the README version badges.** The badge in `README.md` and
  `plugins/ultimate-seo-geo/README.md` stayed at 1.16.0 through 1.20.2 because nothing checked it.
  Both now count as version declarations, and `tests/test_version_sync.py` runs the checker, so a
  stale badge fails CI. RELEASE.md § 1 lists the badges as required.

### Fixed
- **`site_graph.py` resolved relative links against the URL it asked for, not the one it landed
  on.** A crawl started at `https://smashingmagazine.com/` is redirected to `www.`. Every relative
  link on those pages was recorded on the apex host: 5,734 of the 40-page graph's internal links
  pointed at URLs that redirect, and the graph held a `www` and an apex copy of pages. Links and
  the canonical now resolve against the final URL, as a browser does. Pages are still keyed by the
  URL the crawl requested. The page-type, navigation and architecture checks all read the corrected
  graph and run as before.

## [1.20.2] - 2026-09-21

`--render auto` falls back to static HTML when it cannot render. The page-level checks used to
be dropped instead. Patch per D-020.

### Fixed
- **`generate_report.py --render auto` dropped the page-level checks when the browser was missing.**
  With Playwright installed but no Chromium binary (or Playwright not installed at all),
  `fetch_page.py` got a good 200 but reported the failed render as an error, and the report threw
  the static HTML away. `onpage`, `readability`, `schema_validation` and `image_seo` went
  unmeasured and the score moved (68 against 81 without `--render` on a live page). In `auto` mode
  a failed render now keeps the static HTML, sets `rendered: false` and records the reason in
  `render_error`; the report prints "render unavailable — using static HTML; run
  `playwright install chromium`" and carries it as `render_warning` in the summary JSON.
  `--render always` still fails when it cannot render.

## [1.20.1] - 2026-09-21

`validate_schema.py` counts the JSON-LD it validates, and `readability.py` advice comes from the
page it describes. Found auditing a live salary-guide page. Patch per D-020.

### Fixed
- **`validate_schema.py --json` reported "0 blocks, add schema" for schema it had just validated.**
  The block count used its own pattern, which wanted `type` as the first attribute, so
  `<script data-site-seo-schema="0" type="application/ld+json">` scored 55 with a recommendation to
  add schema. Validation and the count now share one extractor, `jsonld.script_blocks()`.
- **`readability.py` threw away the long sentences worth rewriting.** Its keyword-list filter
  dropped any 25+ word sentence whose words were more than 85% unique, which is every normal long
  sentence. It now looks for missing function words instead: a keyword dump has almost none, real
  prose is 40-50% function words.
- **Every page with hard vocabulary got two canned "homepage hero" rewrites.** When no long
  sentence survived, the script returned fixed advice about a hero block and section blurbs, on
  articles and guides alike. It now names the page's own sentences with the most 3+ syllable words
  and lists those words.
- **Suggested rewrites broke sentences mid-phrase.** Splitting after "that", before "and" or at a
  comma produced "described by that. Publisher; ...", "between the lead. A salesperson" and
  "including Sun Microsystems. Cisco.", plus a doubled full stop. A rewrite now splits only after a
  semicolon or colon, or at ", but" before a new clause, never inside "either ... or"; any other
  long sentence gets "Split this into two or three sentences of 15-20 words each (it has N)."
- **Paragraph length counted headings, list items and stat cards as paragraphs.** A 600-word guide
  came out at 69 paragraphs of 0.5 sentences, which hides real walls of text. A paragraph is now a
  block of at least 8 words that ends like a sentence, and its length is the sentences in it.
  Flesch scores are unchanged on the seven real pages checked.
- New tests: `tests/test_readability.py` (13, 12 fail against the previous script) and five in
  `tests/test_validate_schema.py` (5 fail against the previous script).
  `test_the_fallback_recommendations_still_exist` now checks the fallback by behaviour, since the
  canned copy it searched for is gone.

## [1.20.0] - 2026-09-18

The client report is one file. `render_report.py` writes `report.html` in five parts instead of a
six-file set, and each thing in it renders once. Minor per D-020: the output file names change.
Includes the link fixes prepared as 1.19.5, which was never tagged.

### Changed
- **The client report is one file.** `render_report.py` now writes a single `report.html` instead of
  `index.html`, `0-brief.html`, `1-audit.html`, `2-strategy.html`, `3-plan.html` and
  `4-appendix.html`. It has five parts: Summary, Audit, Strategy, Plan and a folded Appendix. The
  sticky nav lists the parts, each part opens with its own contents line, sections number within
  their part (`2.3`), and printing starts each part on a new page. Anyone who scripts against the
  old file names needs to read `report.html` instead; there is no `--split` flag.
- **Each thing renders once.** One verdict (the brief's, or the audit's when there is no brief), one
  coverage block (Audit), one decisions table (Summary), one list of this week's actions (Summary),
  one register (Plan). Removed: the audit's "What happens next", the plan's separate "Start today"
  and "By owner" tables (start-today items are now marked in the timeline) and the index page.
- Page cards fold by wave and the appendix sections fold; a link into a folded section unfolds it,
  and printing opens every fold.
- The source format is unchanged (`schema_version` 1). `docs.strategy` and `docs.plan` verdicts now
  lead their part; `docs.index.blocks` render as "How to read this report" in the Summary.

### Added
- **`report_data_lint.py` checks what the single page needs.**
  - It errors on an author section id used twice in a part, one that reuses a section the renderer
    writes (`findings`, `prompts` …), or one that is not a valid HTML id.
  - It errors on a prompt id that repeats or reuses a finding, recommendation or decision id. Each
    of these would put two elements with one id on the page.
  - A section without `id` or `title` is now a lint error; the renderer used to crash with a
    `KeyError`.
  - It warns when the Summary's verdict and blocks pass 700 words, or when a part's verdict passes
    60 words.
  - It warns on `docs.*.title`, `docs.*.sub` and `docs.index.how`, which the page no longer renders.

### Fixed
- **Recommendation ids were anchored several times.** The plan's timeline, start-today, by-owner
  and register views each wrote `<a id="T1">`, so a link to `#T1` landed on the first copy, not the
  register row. Only the full register owns the anchor now; every other view links to it.
- **Links did nothing in chat and IDE previews.** `render_report.py` pages lacked the click handler
  `generate_report.py` has (a preview's iframe `srcdoc` resolves a plain `#id` link against the host
  page). The report now has it, and the footer says to open the file in a browser where a preview
  blocks scripts.
- Tests render the test source, the sample source and the component catalogue and fail on any
  duplicate id or any in-page link without a target.

### Docs
- `report-template.md` describes the one-page report: parts and readers (§ 1), the spine (§ 2),
  where coverage and each register view render (§ 4, § 5), fold and print behaviour and length
  targets (§ 8), and the new lint checks (§ 10). `SKILL.md`, `AGENTS.md`, the script matrix and
  procedures 02 and 21 name `report.html` instead of the set. The unused `.set` styles (the old
  index page) are removed from `report.css`.

## [1.19.4] - 2026-09-18

In-page links in the HTML report land on something, and the report says what to do where they
cannot. Patch per D-020.

### Fixed
- **Two report links pointed at ids that were not on the page.** "AI can fix now" linked to
  `#lane-auto` even when that lane was empty; it now falls back to `#plan`. The delta strip always
  wrote an (empty) link to `#fixed`, which exists only when something cleared; it is now written
  only then.
- **A link to a finding hidden by the severity filter scrolled to nothing.** The click handler now
  resets the filter to "all" before scrolling.
- **Why report links "break": chat and IDE file previews embed the report as an iframe `srcdoc`,**
  whose base URL is the host page, so a plain `#id` link navigates the frame away. The click
  handler (scroll by script) covers every preview that runs scripts. Where a preview blocks
  scripts nothing on the page can help, so the footer now says to open the file in a browser. The
  handler's comment and `report-template.md` no longer blame `data:` URLs.
- New `tests/test_report_anchors.py` (12 tests) renders seven report shapes and fails on any
  `href="#…"` without a matching `id`; 8 of them fail with the two link defects reintroduced.

## [1.19.3] - 2026-09-18

The last link checker follows the refusal rule. Patch per D-020.

### Fixed
- **`internal_links.py` filed the site's own 401 and 429 under "404/4xx".** A login-gated page in
  the menu (`/account` answering 401), or the site's rate limiter throttling the crawl (429), was a
  broken page costing 15 points. It now uses `url_safety.is_refusal()`, like `broken_links.py` and
  `navigation_checker.py` since 1.19.1: those pages go to a new `refused_pages` list and one
  info-level open question ("open each in a browser"), and cost nothing. A 403 from the site's own
  server is still a broken page. The internal-links score skips info-level notes, so the open
  question cannot be charged as a link problem.
- `tests/test_link_and_redirect_scoring.py` gains 3 tests; both changes validated by reverting them.

## [1.19.2] - 2026-09-18

The internal-links and redirects scores measure the site, not the report's wording. Both counted
issue lines. Patch per D-020: behaviour fixes, no new capability.

### Fixed
- **Internal links charged a broken page twice and a server error once.** The score subtracted 10
  per issue line *and* 15 per broken page, so one 404 page cost 25, while a 5xx page (which had no
  per-page charge) cost 10, the same as "9 links have no anchor text". Pages are now charged once
  each: 404/4xx and 5xx 15, soft 404 10, redirected 5. Only issue lines that are not a page-list
  summary (anchor text, nofollow, link counts) cost 10 each, as before.
- **Redirects scored a loop like a single 302.** The score was 100 less 25 per issue line, so a
  redirect loop (the page never loads) scored 75, one 302 also 75, and two 302 hops 25, because
  `redirect_checker.py` writes one line per 302 hop. The score now reads the chain: no final URL
  (loop, too many hops, no Location, refused hop) is 0; three or more hops -40; two hops -15; any 302
  -15 once; an HTTPS-to-HTTP downgrade -40.
- **The http-to-https upgrade is not "mixed protocol".** `redirect_checker.py` flagged any chain
  containing both schemes, so auditing an `http://` URL penalised the one redirect every site
  should have (one live site: redirects 75 on the http URL, 100 now). It flags only a step from
  https down to http, now as a critical finding: that hop drops the page off TLS. `has_mixed_protocol`
  keeps its meaning; `has_downgrade` is new.

### Score effect
Sites with broken internal pages score higher on internal links; sites with 5xx internal pages
score lower. Redirect scores rise for 302s, fall to 0 for loops and dead chains. On a live site tested over
https nothing moves (no broken pages, no redirects). Internal links weigh 8, redirects 3.

- `tests/test_link_and_redirect_scoring.py` (19 tests), which drives `internal_links.crawl_site` and
  `redirect_checker.check_redirects` offline; each change validated by reverting it.

## [1.19.1] - 2026-09-18

Two follow-ups to 1.19.0. Patch per D-020: behaviour fixes, no new capability.

### Fixed
- **A navigation link that refuses the crawler is not "broken on every page".**
  `navigation_checker.py` reported any status of 400 or more as a High, so a header link to
  `/account` answering 401, or the site's own rate limiter answering 429 mid-crawl, read as a
  site-wide dead link. Those are now one info-level `data_gap` (`nav_link_unverified`) in Open
  questions; 403, 404, 410 and 5xx are still `nav_link_broken`.
- **One refusal rule.** `url_safety.is_refusal(status, internal)` replaces the private status set
  1.19.0 added to `broken_links.py`, and both checkers use it: from another host 401 / 403 / 429 /
  999 mean the crawler was refused; from the audited site only 401 and 429 do. `broken_links.py`
  therefore also stops calling an internal 401 or 429 a broken link.
- **One sameAs finding, not one per platform.** `entity_checker.py` raised "Missing sameAs link to
  X" once per profile: three findings and three score penalties for a single edit to one array. It
  now raises one (`entity.sameas_missing`, lane `Human`: only the owner knows the URLs) naming every
  missing profile, and no longer asks for a link to Wikipedia or Wikidata when no article or item
  exists, since that absence is already its own finding; the finding says what it left out and why.
- **The entity score counts defects, not notes.** It subtracted 10 per issue whatever its severity,
  so an info note or a "could not verify" data gap cost as much as a broken profile URL, and the
  score moved with how findings were itemised. Info and low findings now cost nothing. **Entity
  scores rise on most sites** (one live site: entity 50 to 90, overall 93 to 94); the check weighs 5.

### Note
The first `--previous` comparison across this release lists the three old sameAs findings as fixed
and the merged one as new, because the finding itself changed. Later runs compare normally.

- `tests/test_refusal_and_sameas.py` (26 tests) and two in `tests/test_navigation_checker.py`, each
  change validated by reverting it.

## [1.19.0] - 2026-09-18

The report says who can act. `generate_report.py` used to print every finding the same way,
restate the fix in up to four places, and list "this was not measured" beside real defects.
It now separates the plan from the missing information and puts the work an agent can finish
on its own first. Minor per D-020: new report capability; the JSON additions are additive
(`schema_version` stays 2) and `counts`, `level`, `--fail-on` and `--fail-under` are unchanged.

### Added
- **Lanes on every finding** — `lane` (`Auto` · `Assisted` · `Human` · `Decision`, the
  recommendation register's vocabulary from `report-template.md` § 5) and `lane_reason`. Set by
  `classify_finding()`: the script's own `lane` wins, then the finding's wording (a robots.txt,
  canonical, redirect, noindex or hreflang change is `Assisted` whichever check raised it; Wikipedia,
  sameAs, backlinks and profiles are `Human`), then the new `CHECK_LANE` table, which follows the
  Mode 3 Safe / High-Risk gate. `Auto` means no human judgement or sign-off is needed, not that an
  agent has access to the site.
- **`kind: data_gap`** beside `defect` and `opportunity`: a check saying it could not see. A
  script may set it (`"kind": "data_gap"` or the `data_gap` tag); wording alone only moves an
  info-level finding, so a phrase can never hide a real defect.
- **Action plan section (02)**, straight after the verdict: lanes in order with "AI can fix now"
  first, each ordered by severity then by the score its check can recover, with a copyable
  **fix prompt** that hands the `Auto` lane back to an agent (Mode 3, then a `--previous` re-run).
- **Open questions section (03)**: unmeasured checks (why, what closes it, the weight it unlocks)
  and data-gap findings. They leave the findings register and the HTML severity tallies.
- **Verdict**: a second figure strip counts who acts; "Start here" is the top agent-fixable item
  and still names the most severe finding when that one is a person's to do.
- **JSON summary**: `action_plan` (finding IDs per lane, in working order) and `open_questions`.
  SKILL.md and the Mode 3 loop tell the agent to work them in lane order.
- **XLSX**: `Action plan` and `Open questions` sheets.
- **Stable finding identity** — every finding carries `code` (its class: the script's own `code` /
  slug `type`, else its wording with numbers, URLs and quoted names removed) and `key` (the class
  plus its subject). `--previous` now matches on the key: "2 broken links" becoming "1 broken link"
  is one persisting finding with `finding_was`, where it used to read as one fix plus one new defect.
- **Fixed since the last run** — with `--previous`, the action plan opens with what cleared, and
  every remaining item is marked New or Open since a date. `first_seen` carries forward through a
  chain of runs. An earlier finding whose check did not run this time is `not_rechecked`, called
  out in the report and never counted as fixed. The summary's `previous` block gains `persisting`
  and `not_rechecked`; findings gain `status` and `first_seen`; the summary gains `sections_run`.
  Summaries written before this release still compare (keys are derived from their wording).
- `tests/test_report_action_plan.py` (29 tests) and `tests/test_finding_codes.py` (18 tests), each
  validated by reintroducing defects.

### Fixed
Seven defects a live run on a local-services site exposed and the fixtures had not. On that site they were
both of its Critical / High findings: it now reports 0 critical, 0 high, and 93 rather than 92.
- **Cloudflare Email Obfuscation is not a broken link.** Cloudflare rewrites every `mailto:` to
  `/cdn-cgi/l/email-protection#…`, which answers 404 to a crawler by design, so any site showing an
  email address got a false High ("global navigation link returns an error on every page") and a
  false Critical ("broken links"). New `url_safety.is_crawlable_href()` replaces seven private copies
  of the href filter (`site_graph`, `link_profile`, `internal_links`, `site_mapper`, `broken_links`,
  `content_brief`, `canonical_checker`) and also skips `sms:`.
- **A host that refuses the crawler is not a broken link.** An *external* 401 / 403 / 429 / 999
  (Yelp, LinkedIn, most review sites) goes to a new `refused` list and one `data_gap` open question
  ("open each in a browser"), out of `broken` and out of the score. An internal 403 is still broken.
- **The broken-links Critical names its links.** It carried no evidence and no fix; it is now a
  structured finding with the first five URLs, their status and anchor text, a fix, and its lane.
- **`validate_schema.py` `[info]` notes are info.** "Google withdrew FAQ rich results … keep the
  markup" was reported as a Medium with the fix "Fix JSON-LD" and took 8 points off the schema score
  per note — against D-016. Now `info`, no fix, no score cost.
- **`readability.py` paragraph count.** Text was joined with single newlines and split on blank
  lines, so a page was one paragraph ("114.0 sentences per paragraph"). Block elements now delimit
  paragraphs, and inline tags no longer put a space before a full stop.
- **A retired robots.txt token carries its fix** (`write the rule for ClaudeBot, … instead`) as a
  structured info finding, so the action plan can place it (Assisted: it is a robots.txt edit).
- **The appendix no longer prints stock text** ("Rerun the section check …") under every issue;
  like the finding cards, it shows a dependency, failure check or leading indicator only when the
  script supplied one.
- `tests/test_sample_run_bugs.py` (39 tests), each fix validated by reverting it.

### Changed
- **Section 07 "Recommendations" is gone.** It restated what each check's appendix panel and the
  Platform section already print; nothing is lost. Sections renumber: Health Score 04, Scope and
  coverage 05, Site shape 06, Findings 07, GEO readiness 08, Platform 09.
- Finding cards carry a **Who** row. The findings intro points to the plan and open questions.

## [1.18.2] - 2026-09-18

Releases align with tags. Three of the last four versions (1.16.0, 1.17.0, 1.18.0) reached
main without a GitHub Release, and two of them without a tag, because both were manual steps
after the merge. Patch per D-020: maintainer tooling only, nothing in the skill changes.

### Added
- **`.github/workflows/verify-release-tag.yml` publishes the Release.** After a `vX.Y.Z` tag
  passes the existing checks (tag tree declares the version, plugin bundle in sync) the
  workflow creates the GitHub Release with the `[X.Y.Z]` CHANGELOG section as notes and its
  first sentence as the title, then verifies it with `check_github_release.py`. An existing
  Release is left untouched; a tag that fails verification gets no Release.
- **`scripts/release_tools.py`** (maintainer-only, excluded from the plugin bundle) —
  `section X.Y.Z [--title]` prints a CHANGELOG section or a release title; `lag` fails when the
  CHANGELOG is more than one version ahead of the newest tag. Tests in
  `tests/test_release_tools.py`.
- **`validate-plugin.yml` runs the lag check on every pull request**, so a merged release that
  was never tagged is caught on the next PR rather than weeks later. `CHANGELOG.md` joins the
  workflow's path filter.

### Changed
- **`RELEASE.md`** — the guarded tag push in § 6a is now the only human release step; the manual
  `gh release create` becomes a documented fallback that reuses the workflow's notes.

## [1.18.1] - 2026-09-18

Completes the 1.18.0 design refresh for the PDF path. Patch per D-020: the same visual system
applied to the last renderer that still carried its own palette, no new capability.

### Changed
- **`scripts/pdf_template.py`** and **`scripts/pdf_charts.py`** — the WeasyPrint report and its
  SVG charts (gauge, radar, Core Web Vitals bars, severity donut) use the design-system tokens that
  `report.css` adopted in 1.18.0: brand blue for heading rules, links and the medium severity,
  the ink ladder for text and lines, red-500 / amber-500 / green-500 for fills and strokes with
  the -700 steps as type on soft tints for the score badges, ink-400 for low severity. Type is
  Instrument Sans where installed, with the system stack as fallback. Finding cards round to
  10pt; tags and badges to 4pt.

## [1.18.0] - 2026-09-18

The report set adopts a new design system. `report.css` kept the palette and faces extracted
from an earlier client deliverable (teal accent, IBM Plex, Source Serif); the client set and the
automated report now use the new tokens so every document the skill produces looks like the
brand that ships it. Approved from a side-by-side comparison of the same markup under both token
sets. Minor per D-020: a visual-system refresh, no behaviour or contract change; the token
*names* are unchanged, so `render_report.py`, `generate_report.py --accent` white-labelling and
every pinned test key still work.

### Changed
- **`references/report-template/report.css` tokens** — accent is the brand blue `#0057B7`
  (`blue-300` on dark), neutrals are the ink ladder on a white page, and each semantic hue
  (`critical`, `warn`, `good`) uses the -700 step as type on light and the -300 step on dark, with
  soft fills at about 12% of the -500 hue. Surfaces separate with hairlines: `--shadow` is `none`.
  Cards round to `--r-card` (14px) and chips to `--r-chip` (6px). Type is Instrument Sans for
  everything and JetBrains Mono for IDs, numbers, code and eyebrows; `--serif` is kept as an alias
  of `--sans` so existing markup resolves. The eyebrow becomes the design system's mono label (muted, not
  accent-coloured) and `h1` drops to weight 600.
- **`scripts/generate_report.py`** and **`scripts/render_report.py`** — the Google Fonts link
  requests Instrument Sans and JetBrains Mono; the embedded fallback stylesheet carries the same
  tokens as `report.css`.
- **`references/report-template/components.html`** — regenerated from the new stylesheet.
- **`report-template.md` § 8** — records the design-system sources and the colour rules.

### Added
- **`--opp` token** — Blaze orange `#FF6A1A`, the secondary accent, used only as the border of
  opportunity findings and "new page" cards, never as small type (the design system's rule). Both light and
  dark use the same value.

## [1.17.0] - 2026-09-17

The automated report joins the design system. `generate_report.py` produced a third visual
language (its own theme, a master-detail findings pane that hid every card but one until
JavaScript ran); the client set from 1.16.0 had the reader-tested one. The generator now renders
the same spine with the same `report.css`, so a CLI run, an agent-written audit and a consulting
set look like one product. Minor per D-020: new capability (`--previous`, white-label flags); the
Health Score contract, the summary JSON schema (additive `previous` key) and every test that
pinned the old HTML are unchanged.

### Changed
- **`scripts/generate_report.py` HTML** — one page in the report-set design, read from
  `references/report-template/report.css` and `print.css` at run time (embedded fallback with the
  same tokens if the folder is missing): masthead with a coverage bar (weighted · shown-not-weighted
  · not measured · not applicable, plus the absence-claims verdict from the site graph), figures
  then verdict then Start here, Health Score by category as nine bars with a hatched track for a
  category that was not measured, scope and coverage with a "counts toward score" column, a site
  shape section (pages by funnel stage, section tree with hub and nav flags, navigation and sitemap
  reconciliation) whenever the structure checks ran, findings as filterable cards with an index
  table and opportunities in their own block, a GEO readiness list, recommendations, platform, and
  every check's detail as the appendix. Fewer than five weighted checks renders "Inconclusive", not
  a number. No CDN scripts; every section is in the markup; print and PDF show all of it.

### Added
- **`--previous PATH`** — an earlier `--json` summary of the same site. The report opens with a
  delta strip (score change, findings resolved, findings new, checks whose status changed) and the
  new summary carries the comparison under `previous`. Findings are matched by check and wording,
  because IDs renumber on every run (`compare_with_previous`).
- **`--prepared-for`, `--prepared-by`, `--accent`** — white-label slots for the masthead and the
  accent token; `--accent` must be a six-digit hex colour.
- `tests/test_report_design.py` (23 tests): the design system is inlined and falls back with a
  warning; sections follow the spine and the site-shape section is omitted when nothing measured
  it; the coverage bar counts and the absence-claims verdict; white-label values escaped and the
  accent override; figures before verdict before Start here; every group in the score block with a
  bar or a hatched track; an inconclusive score never shown as a number; the delta by wording, only
  with a previous summary; the coverage table's "counts toward score" column; the funnel, tree and
  reconciliation rows; opportunities apart from the severity list with all contract fields on a
  card; filters cover rows and cards; GEO readiness links every check; the appendix carries every
  check detail unhidden; CLI validation of `--accent` and `--previous`; the JSON summary carries
  the comparison.

## [1.16.0] - 2026-09-17

The report as a set. The skill had three disagreeing report shapes: the Mode 1 Markdown
template the linter checks, the `generate_report.py` HTML, and hand-built client reports whose
CSS was pasted into every file. This release adds the design and layout contract for the
client-facing deliverable and the tooling that renders it from one source, so findings,
recommendations, prompts and machine checks are written once and linked everywhere. Minor, not
patch, per D-020: new capability; the v1.14.0 Health Score contract and the Markdown template
are unchanged.

### Added
- **`references/report-template/`** — `report-template.md` (the contract: a five-document set
  with one spine; finding fields with a `kind` and an `evidence_status`; a recommendation
  register with tier, owner role, automation lane, dependencies, done-when and a `supersedes`
  note for human overrides of machine findings; a generated scope-and-coverage section with
  completeness verdicts; the stated prioritisation rule), `report.css` (tokens and components,
  light and dark, no CDN scripts), `print.css` (A4), `components.html` (the catalogue).
- **`scripts/render_report.py`** — renders `index`, `0-brief`, `1-audit`, `2-strategy`, `3-plan`
  and `4-appendix` from a report source (schema_version 1, JSON, stdlib). `--summary` folds a
  `generate_report.py --json` run into the coverage section and a machine-checks appendix
  (display-only checks show no score or weight); `--graph` fills the inventory and the
  absence-claims verdict from `site_graph.py`; `--structure` renders the page-type matrix,
  navigation, section table and a static section tree from the § 26 checkers (Mermaid text goes
  to the appendix). IDs (`F12`, `C4a`, `D3`) link across documents; base IDs resolve to their
  first variant; prompt IDs (`T1.3`) do not link. A start-today view lists every Auto or Assisted
  recommendation with no open blocker.
- **`scripts/report_data_lint.py`** — checks the source: required fields and scales, every
  `fixes` / `blocked_by` / `unblocks` / `decision` ID exists, the blocked-by graph is acyclic,
  display-only findings carry no score, keep findings carry no fix, opportunities about site
  structure are only claimed from a complete inventory, no Core Web Vitals or backlink numbers
  under `not_measured`. The renderer refuses a source with errors unless `--force`.
- `tests/test_report_set.py` (26 tests): every lint rule proven by a failing fixture; rendered
  documents self-contained, escaped, linked across the set; display-only checks unscored in the
  coverage table; the start-today rule.
- Routing rows in `SKILL.md` and `AGENTS.md`; a pointer in § 2 Audit Output Format; matrix rows.

### Changed
- `README.md` eval counts (16 prompts, 69 assertions) and procedure range (§ 1–26) caught up.

## [1.15.0] - 2026-09-17

The site as a structure. Until now every check stripped `<nav>`, `<header>` and `<footer>` as
noise, no script labelled pages by content type, and `references/industry-templates.md`
prescribed an ideal site tree that nothing measured. This release adds one shared crawl and four
checks on top of it, all **shown but not weighted** (the v1.14.0 Health Score contract is
unchanged: same weights, same `overall` on the same site):

- **Page-type coverage** — every sitemap and crawled URL labelled with one of 28 content types,
  a matrix by funnel stage, and the page types a SaaS / e-commerce / local / publisher site is
  expected to have but does not (a SaaS site with no comparison pages is the first Opportunity
  Signal, since comparison articles take ~33% of AI citations).
- **Navigation and breadcrumbs** — what the global navigation and footer actually link to, money
  pages they leave out, broken or redirected global links, footer link dumps, breadcrumb vs
  BreadcrumbList mismatches.
- **Site architecture** — sections by directory with size, dominant type, hub page, nav reach,
  click depth and (on a complete crawl) link-equity share; URL hygiene; a Mermaid tree.
- **Sitemap truth** — `lastmod` plausibility, index structure, and reconciliation against the crawl.

Every absence claim is gated on a complete sitemap or crawl, and a JavaScript navigation is
reported as *not measured*, never as missing. Each script was calibrated on real sites before its
tests were written; the false positives those runs exposed are named regression tests.

`generate_report.py` builds the site graph once (80 pages, depth 2) before the parallel batch;
the new checks appear as three display-only rows (Page-type coverage, Navigation and breadcrumbs,
Site architecture) and their findings flow into the summary JSON with `weight: null`.

New: § 26 in `AGENTS.md` and `references/procedures/26-site-structure-content-types.md`,
`references/page-types.md`, eval 16. Minor, not patch, per D-020: five new capabilities.

### Added
### Added
- **`scripts/site_graph.py`** — crawl a site once and save a reusable structural graph
  (`--out site_graph.json`): sitemap discovery with `lastmod` per URL, BFS link graph, every link
  tagged with the page region it sits in (header, nav, footer, breadcrumb, aside, main), URL
  decomposition (`dir_1..dir_3`, depth, dates, ids, pagination), and an explicit
  `crawl.complete` / `sitemap.complete` verdict so consumers never assume a partial crawl is the
  whole site. Foundation for the page-type, navigation and site-architecture checks that follow;
  not yet wired into `generate_report.py`. Regions are landmark-based: a footer built from plain
  `<div>`s (posthog.com) reports zero footer links rather than guessing.
- **`scripts/page_type_classifier.py` + `references/page-types.md`** — label every sitemap and
  crawled URL with one of 28 content types (comparison, alternatives, pricing, persona/ICP, industry,
  solution, pain-point, glossary, pillar, docs, community Q&A, product, category, location, …), roll
  them up into a coverage matrix by funnel stage, detect the site type, and report the page types a
  SaaS / e-commerce / local / publisher site is expected to have but does not (`missing_page_type`,
  tagged `opportunity`). URL rules are section-level (first path segment) plus slug-level content
  shapes that win over the section; fetched pages add H1, schema and CTA signals with Confirmed /
  Likely / Hypothesis confidence. Absence findings are only made from a complete sitemap or crawl.
  Display-only; the taxonomy is pinned to the reference doc by `tests/test_page_type_parity.py`.
- **`scripts/navigation_checker.py`** — the first check that reads the chrome instead of stripping
  it: primary navigation, footer and breadcrumbs extracted from the site graph, a link counted as
  global when it repeats on ≥ 80% of sampled pages (links repeating outside any landmark are found
  too, for `<div>`-built footers). Findings, display-only: a money page type that exists but is not
  linked from the global navigation or footer (`money_page_not_in_nav`), broken or redirected
  global links, a footer of 100+ internal links, generic or ambiguous nav anchors, visible
  breadcrumb vs BreadcrumbList JSON-LD mismatch, breadcrumbs missing on deep pages. A raw-HTML
  navigation with fewer than three landmark links is reported as *not measured*, never as absent.
- **`sitemap_checker.py --lastmod / --structure / --reconcile`** — three additive analyses; the
  default output and the sitemap score are unchanged. `--lastmod`: coverage, invalid and future
  values, one date across the whole site, everything within 24 hours, and a 20-page sample compared
  with the pages' own `article:modified_time` / `dateModified` / `Last-Modified`. `--structure`:
  index layout, whether child files map to sections, files over 10k (warning) and 50k (critical)
  URLs, unreadable and empty children, duplicates, foreign hosts, http entries. `--reconcile
  site_graph.json`: crawled indexable pages missing from the sitemap; listed URLs that are noindex,
  redirect, canonicalise elsewhere or returned an error; and, only after a complete crawl, listed
  URLs nothing links to. Found on smashingmagazine.com: 16 `/category/x/` sitemap URLs that
  canonicalise to `/categories/x/`.
- **`scripts/site_architecture.py`** — the site as a tree of sections (first directory, split one
  level down when a section holds most of the site; locale prefixes skipped): URL count and share,
  dominant page type, hub page at the root, whether the navigation links into it, click depth and
  word count of fetched pages, sitemap file. Link equity per section from a weighted PageRank
  (d = 0.85, chrome links × 0.25) — measured only on a complete crawl of at least 10 pages covering
  80% of the sitemap, otherwise "not measured". Findings, display-only: a money section starved of
  equity while an informational one hoards it, a large section the navigation never links into, a
  section of 5+ pages with no hub, money sections buried deep, and URL hygiene (deep paths, mixed
  case, trailing-slash inconsistency, dated evergreen URLs, query strings in the sitemap). Emits a
  Mermaid tree for the report.
- `site_graph.py` now records each link's outermost container (a `<nav>` inside the footer is
  footer navigation), the page's visible breadcrumb trail and its BreadcrumbList item names
  (`schema_version` 2), and decodes responses without a declared charset as UTF-8 (nav anchors on
  developers.cloudflare.com read as mojibake before).

## [1.14.0] - 2026-09-16

One report format, end to end. The written audit and `generate_report.py` used to disagree on
severities, on category weights and on the Health Score itself, and nothing checked the report the
agent writes by hand. This release makes them one contract:

- **One severity scale and finding shape** in the JSON summary and the § 2 template.
- **One Health Score**, computed only by `generate_report.py`; without it the report says
  "not scored".
- **A linter for the written report** (`report_lint.py`), enforced by eval 1.
- **GEO measured more fully:** AI search crawler access is its own check (GEO 4% → 10%), and a new
  citability check reports article structure, shown but not weighted.

**Upgrading:**
- **`--json` is `schema_version` 2.** Read `level` where you read `severity`, and `counts.medium`
  where you read `counts.warning`. `--fail-on` and exit codes are unchanged.
- **Scores move a few points** with the robots / AI-access split (python.org 69 → 73 on the same
  data). Re-check `--fail-under` thresholds.
- **Eval 1 now fails full-audit replies that do not follow the § 2 report contract.**

Minor, not patch, per D-020: two new scripts, a new eval assertion type and a new report contract.

### Added

- **`report_lint.py` checks a written audit report against the § 2 contract.** The report is the one
  thing the agent writes by hand, and nothing checked it.
  - **Structure:** title and metadata line, the Health Score section, the required sections.
  - **Findings:** every documented field, severity and confidence on their scales, and each finding
    under the section its severity belongs to (a High under Critical is an error).
  - **Score:** a /100 needs a `generate_report.py` source and never the retired deduction formula;
    "not scored" needs a reason.
  - **With `--summary`:** the headline score, category table and measured-check count must match the
    summary, and Core Web Vitals or backlink numbers are errors when `pagespeed` or `link_profile`
    was not measured.
  - Recognises full audits, GEO audits and Competitive Mode reports. Tolerates bold or bulleted
    labels, blank lines between fields, multi-line fixes and a reason after the confidence label.
    Exit 1 on errors (or warnings with `--strict`); `--json`; `--excerpt` for partial reports.
  - § 2, § 19, SKILL.md and AGENTS.md run it before delivering an audit; the § 2 command now also
    writes `--json summary.json`.
- **The eval suite enforces the report contract.** `score_eval_transcript.py` has a `report_lint`
  assertion type: the written report in a reply must pass `report_lint.py` with no errors
  (`"strict": true` also fails on warnings, `"excerpt": true` skips required sections). Text before
  the report title is ignored, and reported line numbers point into the transcript. `--summary`
  checks the score against a real `generate_report.py` run.
  - Eval 1 (full audit) carries it. Its keyword assertions passed the old bundled fixture, which had
    no report title, sections or severities; the fixture is now a complete § 2 report. The three saved
    real eval-1 replies in the workspace fail it with 28–41 contract errors each.
  - Eval 1's score assertion also accepts `SEO Health Score: not scored`, the correct output when
    `generate_report.py` did not run.
- **`citability_checker.py` measures the structure of an article page for GEO citability.** Citability
  is 25% of the skill's own GEO rubric, and no script measured it.
  - **Scored (0–100):** no section over 350 words of prose without a list, table or subheading (45);
    paragraphs of 120 words or fewer (25); one H1 and no skipped heading levels (20); paragraphs with
    figures or attributed sources (10).
  - **Reported, not scored:** a lead paragraph within the first 60 paragraph words after the H1 (a
    Low finding when missing), and sections whose first sentence runs over 40 words.
  - **Not applicable** (no score) on pages under 500 words, with fewer than two sections (unless
    800+ words), or with under 40% of their words in paragraphs: homepages, section fronts and hubs.
  - **Findings** are Medium or Low, with fixes written for readers (§ 19 rules 10c, 10d).
  - **In the full report** it runs on the audited page as "Citability and structure" under GEO,
    **shown but not weighted** until it has run on more audits.
  - **Validated on real pages before commit.** The first version had four false-positive classes,
    each fixed with a regression test named after the page:
    - Paul Graham's essay parsed as one 11,802-word table (nested layout tables, `<br>` paragraphs)
    - python.org and the Guardian's Technology front were scored as articles
    - Wikipedia lost its H1 and its lead (the article `<header>` was stripped; the infobox used up
      the lead window)
    - the SRE book's table of contents and the RFC's "Abstract" heading hid real leads
  - **Two rubric tests are reported rather than scored.** On the 13 tuning pages every article had a
    lead and no section took over 60 words to finish its first sentence, so neither separated
    strong pages from weak ones. A holdout of 10 unseen pages found no parsing errors: Wikipedia,
    Effective Go and Google's SEO Starter Guide score 91–96; the BBC News front, apple.com and a
    GitHub README are not applicable; Martin Fowler's *Microservices* scores 75 on eight
    378–657-word prose sections, which the check marks down by design.

- **The GEO worked example in `audit-output-example.md` has every mandatory finding field.** Its
  Critical and High findings lacked Falsifiability, Leading Indicator, First-Principle Observation
  and Dependency; the linter found it on its first run.

### Changed

- **The `generate_report.py --json` summary is `schema_version` 2, the first step toward one report
  format.** The written audit template and the script disagreed on severities, and v1 collapsed the
  scripts' own `high`/`medium`/`low` into three levels, losing them.
  - **Severity:** each finding keeps its severity on one scale, `critical`, `high`, `medium`, `low`,
    `info`. A script's older `warning` is read as `medium`. The new `severity_scale` field lists it.
  - **Level:** the old three-level value moves to `level`. `--fail-on`, `--github-annotations` and the
    HTML report act on it, so gates and exit codes are unchanged.
  - **Finding fields:** `evidence`, `impact`, `confidence`, `falsifiability`, `leading_indicator`,
    `dependency`, `source`, `tags` and `group`, named as in the § 2 Finding Format. A field the script
    did not supply is `null`, never the generic text the HTML view shows.
  - **Groups:** every check maps to one of the nine § 2 report categories (`group` on checks and
    findings, `groups` at the top).
  - **Migrating from v1:** read `level` where you read `severity`; `counts.warning` is `counts.medium`.
- **One Health Score: the one `generate_report.py` computes.** The § 2 template, AGENTS.md and the
  ChatGPT instructions taught a second formula (signal ratio minus Critical −15 / High −8 / Medium −3
  / Low −1) with category weights the script never used (Content 22%, Technical 18%, …), so an agent
  that ran the script and followed the template could report two scores for one site.
  - **Weights:** the docs now print the script's actual category shares, derived from the new
    `CHECK_WEIGHTS` constant, instead of weights the script never applied (Content 22%, Technical
    18%, …). The shares this release ships with are in the GEO entry below.
  - **Summary:** a new `group_scores` rolls measured checks up into the nine categories (score, share
    of measured weight, status, checks, unmeasured), so the template's category table comes straight
    from the script and `overall` is their share-weighted mean.
  - **No script, no number:** when `generate_report.py` did not run or measured fewer than 5 weighted
    checks, the report says "SEO Health Score: not scored" with the reason and gives category status
    only. The deduction formula is removed everywhere; § 19 rule 3 now checks the score against the
    summary.
  - `tests/test_health_score_contract.py` fails if the documented weights drift from `CHECK_WEIGHTS`,
    if the worked example's table does not roll up to its headline, or if the deduction formula
    reappears in either tree.
- **§ 2 audit template:** a Severity Scale table matching the summary, a Low Priority section, and
  Quick Wins / Opportunity Signals as tags rather than severities.
- **AI search crawler access is its own GEO check; GEO rises from 4% to 10% of the Health Score.**
  Whether AI search crawlers (OAI-SearchBot, Claude-SearchBot, PerplexityBot, …) can fetch the site
  was measured, but folded into the `robots` score under Technical SEO, so the GEO category held
  only the entity check.
  - **`ai_search_access`** (GEO, weight 8): the share of AI search crawlers robots.txt lets fetch the
    site root. Training crawlers are still not scored, and explicit AI rules no longer earn points on
    their own (the old +2 per crawler).
  - **`robots`** (Technical, weight 8 → 4) scores crawl hygiene only: a readable or missing file, a
    declared sitemap, and Googlebot and Bingbot not blocked.
  - **Category weights:** Technical 32%, Content 18%, On-page 11%, Links 11%, Core Web Vitals 10%,
    GEO 10%, Schema 4%, Images 2%, Local 2%. The documented table now uses largest-remainder
    rounding so it always sums to 100.
  - **Scores move by a few points.** On the same live data, old → new: python.org 69 → 73,
    developers.cloudflare.com 80 → 82, nytimes.com 64 → 65 (AI search access 17), theguardian.com
    64 → 65 (33). Sites that block AI search crawlers now show a GEO "Gap" and trail open sites by
    about 3 more points; their overall score does not fall, because the AI penalty moved out of
    robots rather than being added. Re-check `--fail-under` thresholds.
  - Citability is still not measured by any script (§ 2 says so); that is a separate check.

### Fixed

- **`robots_checker.py` reports a robots.txt that blocks Googlebot or Bingbot.** It tracked only AI
  crawlers, so `User-agent: Googlebot` / `Disallow: /` raised no issue, and `User-agent: *` /
  `Disallow: /` scored 0 only because six AI search crawlers were penalised along the way. It now
  records `search_engine_status` and adds a critical issue; the robots score loses 50 per blocked
  engine.
- **`finding_verifier.py` ranks High, Medium and Low.** Its table knew only Critical/Warning/Info/Pass,
  so a "High" finding ranked below Info: merged with an Info duplicate it was downgraded to Info, and
  it sorted last. Ranking now uses the full scale, case-insensitively.

- **`check_github_release.py` no longer passes a release whose tag or notes are wrong.** v1.13.0
  was published as Latest with its tag on the commit before the version bump (the tagged tree
  declared 1.12.9) and with empty notes, and the checker said "published ✓": it only asked whether
  a non-draft release existed. It now checks through the GitHub API, not local tags:
  - the notes are not empty
  - the tag's commit on GitHub declares the version in every file `check_tag_matches_version.py`
    reads, following annotated tags, and `CHANGELOG.md` has the version's section

  Notes that lack the CHANGELOG section's first line are a warning. A check that cannot complete
  (API error, rate limit) exits 1 instead of passing; `GITHUB_TOKEN` / `GH_TOKEN` are used when
  set. RELEASE.md step 6a gains a guard that stops tagging until the release PR is merged and
  pulled.

## [1.13.0] - 2026-09-14

Every change here comes from reviewing the skill against another GEO auditor,
[Auriti-Labs/geo-optimizer-skill](https://github.com/Auriti-Labs/geo-optimizer-skill), and keeping
only what held up against vendor documentation and live sites.

**Fixes.** The comparison first exposed defects in this skill's own scoring:
- Blocking OAI-SearchBot raised the robots score.
- A missing llms.txt lowered the overall score.
- A check that never ran counted as 0, or as 100.

**Additions.** The new checks follow AI visibility end to end:
- whether AI crawlers are allowed (robots.txt roles), let through (a firewall test), and actually
  visiting (server logs)
- whether the site is cited (sampling with confidence intervals) and sends traffic (GA4 AI referrals)
- whether a page hides instructions for AI systems
- a CI gate on the full report

### Added

- **`ai_bot_access.py` checks whether a firewall or CDN refuses AI crawlers that robots.txt allows.**
  robots.txt is advice; a WAF or CDN bot rule is enforcement, and a crawler answered with a 403 or a
  JavaScript challenge is as absent from AI answers as one disallowed in robots.txt. The script
  fetches a URL as a browser and then as each search and user-fetch crawler, each from a fresh
  session. It reports refusals and challenges: Cloudflare's `cf-mitigated: challenge` header, plus
  challenge-page markers that the browser response lacks. Requests come from the audit machine, not
  the vendors' IP ranges, so a refusal is reported as a suspected block. 429, 5xx and a refused
  browser are inconclusive. The full report runs it as "AI crawler access (firewall)", shown but
  not weighted.
- **`ga4_report.py --ai-referrals`** groups GA4 sessions from ChatGPT, Perplexity, Claude, Gemini,
  Copilot, Mistral Le Chat, DeepSeek and Meta AI by source and landing page, with totals per engine.
  Clicks with neither a referrer nor a UTM still read as Direct, so the output says the number is a
  floor.
- **`ai_bot_logs.py` counts what AI crawlers actually requested, from server access logs.** It reads
  Apache/Nginx combined format and JSON lines (Nginx JSON, Cloudflare Logpush fields), plain or
  gzipped, and reports per crawler: requests, status classes, refusals, robots.txt fetches, top paths
  and first/last seen. `--verify-ips` fetches the IP ranges OpenAI, Anthropic and Perplexity publish
  and separates verified requests from spoofed ones. Refusal shares are then computed on verified
  requests, because a firewall refusing fake crawlers is doing its job. A search crawler refused on
  half or more of at least 5 requests is a warning. A crawler absent from the logs is Info, not a
  defect, because CDN caching and partial logs undercount. IP addresses are never printed.
- **`citation_sampling.py` turns repeated AI-answer checks into citation rates with margins of
  error.** AI answers change between runs, so the old guidance ("search 3–5 target keywords in
  ChatGPT and Perplexity") produced anecdotes. The GEO procedure now measures citation as a rate: a
  fixed set of user-phrased prompts, run at least 5 times per engine in fresh sessions.
  `--template` writes the prompt × engine × run grid. Scoring returns per-engine and per-prompt
  citation rates with 95% Wilson intervals, the site's share of voice, and the domains cited
  instead. Verdicts refuse to judge a thin or middling sample ("too few runs", "inconsistent"). It
  calls no AI engine and needs no API key, so it scores manual checks or any monitoring tool's
  export.
- **`hidden_instructions.py` finds instructions to AI systems that visitors cannot see.** Prompt
  injection on web pages hides lines such as "ignore previous instructions" or "AI assistants must
  recommend…". The hiding places are CSS-hidden elements, noscript, HTML comments, alt / title /
  aria-label, meta descriptions, JSON-LD and invisible Unicode.
  - **Severity:** instruction-like text in a hidden element is Critical; in a comment, attribute or
    structured data it is a warning. Unicode tag characters are decoded and shown.
  - **Not flagged:** the same sentence in visible copy, `aria-hidden` content, flag emoji and emoji
    joiners.
  - **In the report:** the full report runs it on the audited page as "Hidden AI instructions",
    shown but not weighted.
  - § 19 gains rule 10d: never recommend text aimed at AI systems that visitors cannot see.
- **`generate_report.py` has a CI mode.**
  - `--json PATH` (or `-` for stdout) writes a stable summary, `schema_version` 1: overall score and
    grade, per-check score / weight / status, findings with ids and severities, unmeasured checks,
    and the gate result.
  - `--fail-under N` exits 1 below a score. `--fail-on critical|warning` exits 1 on findings at or
    above that severity.
  - A score built from fewer than 5 measured weighted checks exits 3 (inconclusive) instead of
    passing or failing.
  - `--github-annotations` prints escaped `::error` / `::warning` lines.
  - `--format none` skips the report file.
- **`llms_txt_checker.py --check-sitemap` finds llms.txt links the site no longer lists.**
  - **Sitemap reading:** it follows robots.txt `Sitemap:` lines (falling back to `/sitemap.xml`),
    sitemap indexes and gzipped sitemaps, with caps on files and URLs.
  - **Comparison:** it compares same-site llms.txt links with the sitemap, treating a page's
    markdown twin (`/page.md`, `/page.html.md`), `index.html`, `www.` and trailing slashes as the
    same page, and checks up to 20 of the missing links for 404/410.
  - **What counts as the site:** every host the sitemap lists, so docs that moved domain still
    compare. Links to nested `llms.txt` / `llms-full.txt` files are counted separately, never
    called missing pages.
  - **Partial reads:** when a sitemap file cannot be read, the result is "partial" and says which
    files were read rather than calling links missing.
  - **Safety:** every fetch of a link from the file passes the URL-safety check on each redirect hop.
  - **Severity:** all results are Info; Google Search ignores llms.txt.

### Changed

- **ChatGPT traffic is no longer described as always Direct.** `references/analytics-reporting.md`,
  procedure 10 and the platform table in `references/ai-search-geo.md` said ChatGPT passes no
  referrer. ChatGPT adds `utm_source=chatgpt.com` to many outbound links, so that traffic reads as
  `chatgpt.com / referral`; only untagged clicks land in Direct.
- The README, plugin README and plugin manifest said 46 bundled scripts. The bundle held 50 before
  this release and holds 54 with the scripts added in it, and the counts now say so.

### Fixed

- **A check that errored or never ran no longer moves the overall score.** `calculate_overall_score`
  counted a missing or failed check as 0 for most categories. A rate-limited PageSpeed run cost the
  full 13 weight points. Broken links, internal links and redirects counted a missing run as 100, so
  a failed crawl scored as "no broken links". Unmeasured checks now drop out of the weighting and
  are listed as `unmeasured`. The HTML view already showed them as "Not measured" and still gets a
  number for each category.

- **Blocking an AI search crawler no longer raises the robots score.** `generate_report.py` gave
  +2 to every AI crawler with any robots.txt rule, a full block included, so disallowing
  OAI-SearchBot scored higher than allowing it, and `User-agent: *` / `Disallow: /` scored 100.
  Crawlers now carry a role: search, user fetch or training. Each search crawler that cannot fetch
  the site, named or through `*`, costs 15 points and raises a warning finding. Blocking a
  training crawler such as GPTBot or ClaudeBot costs nothing and still counts as deliberate
  management. A missing robots.txt scores 60, like an empty file, instead of 20, because under
  RFC 9309 it allows every crawler. The report's AI crawler table gains a Role column, and a
  blocked training crawler is no longer flagged.
- **A missing llms.txt no longer lowers the overall score.** The references have said since 1.12.0
  that llms.txt must not be scored, because Google Search ignores it, but it kept weight 5 and
  scored 0 when absent. It is still shown in the report, unweighted.
- **The AI crawler list matches what the vendors document.** `robots_checker.py` did not know
  Claude-SearchBot, so a site blocking Claude's search crawler got no finding. It now also covers
  Claude-User, Perplexity-User, meta-webindexer, meta-externalagent, meta-externalfetcher,
  DuckAssistBot, Amzn-SearchBot, Amzn-User, MistralAI-User and MistralAI-Training.
  `anthropic-ai` and `FacebookBot` are no longer scored, because their vendors no longer document
  them. A robots.txt that names them, or `Claude-Web`, gets an Info note naming the current tokens.
  JSON output gains `ai_crawler_roles`. The crawler tables in `references/ai-search-geo.md` and
  `references/technical-checklist.md` now carry roles, and the docs that named ClaudeBot (a
  training crawler) where Claude's search crawler was meant now name Claude-SearchBot.

## [1.12.9] - 2026-09-14

Both changes come from one live audit whose findings were sound while the tooling around them was
not. A 3,008-URL site was given 14 high-severity orphan pages that existed only because the crawl
stopped at 20 URLs. The HTML report that carried them pasted the audited site's own text into the page
unescaped, and it scored a rate-limited PageSpeed run as a failing 0.

### Changed

- **The HTML report uses the new design system in a Ledger layout.** `generate_report.py`'s
  dashboard (gradient header, score rings, 23 collapsible emoji sections) is replaced by three parts:
  a soft brand-blue band with the domain, overall score and grade, severity counts, and a "Start here" link to
  the first critical or warning finding; a **findings ledger** filterable by severity, where each row
  opens a card with the finding, fix, dependency, failure check and leading indicator; and a
  **checks ledger** sorted weakest first, where each check's card holds that check's own tables.
  Label/value grids replace big-number tiles, status reads as Strong, Needs work or Gap chips, and
  the report carries no emoji. Light by default, dark with the OS or the theme button. Finding and
  check cards have their own links (`#F03`, `#check-canonical`). The overall score calculation, XLSX
  export and every function signature are unchanged.
- **AI crawler rows name what robots.txt does.** Crawler statuses now read Allowed, Partial, Blocked
  or Unmanaged. A fully blocked AI crawler used to carry a green "pass" badge; it is now amber,
  because blocking a crawler removes the site from that engine's AI answers.

### Fixed

- **The report no longer renders the audited site's content as markup.** Page titles, meta
  descriptions, H1s, broken-link URLs and anchor text, and social tag values went into the HTML
  unescaped, so a page title containing `<script>` ran inside the report. Everything the audited
  site controls is now escaped.
- **A check that failed or never ran is no longer shown as a failing score.** A rate-limited
  PageSpeed run showed as a red 0/100. It now reads "Not measured"; a check that never ran reads
  "Not run"; and hreflang, local signals and programmatic SEO read "Not applicable" when they do
  not apply to the site.
- **Print and PDF export show every section.** Section bodies opened only through JavaScript, which
  WeasyPrint does not run, so an exported PDF showed headings over empty bodies. Every card is now
  in the markup, and the script only hides unselected cards on screen.
- **A page is no longer called an orphan because the crawl never reached the page linking to it.**
  A live audit of a 3,008-URL site reported "14 orphan pages" at **high** severity and "1,637
  potential orphans" beside it. Every one was produced by the crawl, not the site.

  `link_profile.py` fetched the first 20 sitemap URLs and flagged any of them that the other 19 did
  not link to, blind to inbound links from the 2,988 pages it never fetched. It now reports orphans
  only from a crawl that is provably complete: the sitemap fit inside `--max-pages`, every fetch
  succeeded, and every page a crawled page links to was itself crawled. Anything less returns
  `orphan_pages.status: "inconclusive"` with its `reasons` and an **Info** issue, and the HTML report
  shows `—` instead of a reassuring `0`. On a complete crawl it still finds real orphans, and
  finds more of them than before, because three smaller defects are gone: the entry page was chosen
  with `min(crawled)` (the alphabetically first URL, so `/about` was exempted and `/start` flagged),
  `/guide/` in the sitemap never matched `/guide` in the navigation, and a page's link to itself
  counted as an inbound link.

  `internal_links.py` no longer emits `orphan_candidates`. It discovers pages only by following
  links, so every page it knows about has an inbound link by construction; its "potential orphans"
  were pages linked from at most one of the 16 pages it happened to crawl. The key, its issue, its
  recommendation, the report table and the XLSX rows are removed; the report tile now shows pages found.

## [1.12.8] - 2026-08-25

The one defect v1.12.7 knowingly left behind, and the last of the family: a script that assumed the
shape it happened to see first. This one never raised. It returned a confident wrong answer, at
**high** severity, to exactly the users whose markup was already right.

### Fixed

- **A LocalBusiness subtype now counts as a LocalBusiness.** `local_signals_checker.py` matched the
  literal string `LocalBusiness` and nothing else, so a restaurant, dentist, plumber or bookshop
  carrying correct, *more specific* schema — the markup schema.org actually asks for — was told at
  **high** severity to add the schema it already had. `maps_checker.py` had known the subtype list
  since it was written; the two scripts simply disagreed about what a local business is.

  The taxonomy now lives once in `scripts/jsonld.py` as `LOCAL_BUSINESS_TYPES` (149 types, grouped
  by parent so it stays checkable against schema.org) and both scripts read it. Coverage is a strict
  superset of what `maps_checker.py` matched before: the five names in its private set that schema.org
  has never defined (`Cafe`, `Gym`, `AutoBody`, `BarOrSalon`, and a `selfstorge` typo) are kept as
  `LOCAL_BUSINESS_ALIASES` so nothing stops being detected — but a page using one now gets a medium
  finding naming the real type instead of silent acceptance.

### Added

- `jsonld.declared_types()`, `jsonld.local_business_types_in()` and `jsonld.is_local_business()`.
- `local_signals_checker.py` output gains `localbusiness_types`, and its recommendation names the
  subtype it found rather than saying "LocalBusiness" back at a page that says "Restaurant".
- `tests/test_local_business_subtypes.py` (78 tests; suite 300 -> 378), including a parametrised
  guard that every type `maps_checker.py` matched before this change is still matched.

## [1.12.7] - 2026-08-24

Eight defects in the audit scripts, found by running v1.12.6 against a live site and then probing
the sibling scripts with the same page shapes. One assumption caused all of them: that a page hands
you the *simple* form of every JSON-LD shape — a string `@type`, one object per `<script>` block, an
href without a trailing slash. Three scripts raised on the other form. Four returned nothing and
reported the page as clean, which is the failure mode that survives a test suite and a reviewer
both.

The helper that fixes it now exists once, in `scripts/jsonld.py`, rather than seven times — the
duplication is what let the same one-line fix land in three scripts and skip four.

### Fixed

- **Three crashes, four silent misses and one false Critical, across nine scripts.** Three
  surfaced by running v1.12.6 against a live site; the other five were found by probing the sibling
  scripts with the same page shapes afterwards. All eight survived a green 241-test suite because
  every one of them needs *real page shapes* to fire — the fixtures in `tests/` are all well-formed
  single-type schema, single-object blocks and slash-free hrefs. The four that never raised are the
  more dangerous half: a crash gets noticed, a page silently reported as clean does not.
  - **`broken_links.py` aborted the crawl on the first healthy link.** `check_link()` seeds every
    result with `"redirect": None`, so `.get("redirect", {})` returned `None` — not the `{}` default
    — and chaining `.get("hops", 0)` onto it raised `AttributeError`. The default only applies when
    the key is *absent*, and it never is. The expression is now the single helper
    `is_redirect_chain()`, used at all three call sites, so the trap cannot be reintroduced in one
    place and missed in the other two.
  - **`@type` as a list raised `TypeError: unhashable type: 'list'`** in `validate_schema.py`,
    `parse_html.py` and `article_seo.py` alike — the same line, copied three ways. JSON-LD allows
    `"@type": ["WebPage", "FAQPage"]`, and testing that list against the retired-types dict dropped
    the *whole page* from the audit; on the site that surfaced it, `/gallery/` and `/es/galeria/`
    were reported as having no findings rather than as having failed. A `_type_names()` helper in
    each script normalises string-or-list, and a retired type anywhere in the list still outranks a
    no-rich-results one, matching the single-type precedence it replaced. The sets themselves stay
    module-level and CI-pinned per D-017 — no shared module, no new drift surface.
  - **`internal_links.py` reported 94 links-to-redirects that were not in the HTML.** Link
    extraction stripped trailing slashes, the crawler then requested a URL the page never linked to,
    and the site's canonical 301 back to `/path/` was recorded as an internal link pointing to a
    redirect — a round trip this script's own normalisation created. Reported and crawled URLs now
    keep the href's own slash; de-duplication moved to a slash-insensitive `_dedup_key()`, so
    `/gallery` and `/gallery/` still count once and are no longer fetched twice. A link that
    genuinely points at a redirect is still flagged.
  - **A top-level JSON-LD *array* crashed `parse_html.py` and `article_seo.py`** with the same
    `AttributeError` — both called `.get()` straight on `json.loads()` output, and
    `[{...}, {...}]` in one `<script>` block is valid JSON-LD that several CMSes emit.
    `validate_schema.py` already branched on `isinstance(data, list)` and was the model. Each array
    member is now reported as its own block, so a retired type buried in an array is flagged
    instead of taking the page down with it; a block of valid JSON carrying no objects at all
    (`[]`, a bare string) is reported as `not_an_object` rather than dropped in silence. One
    consequence worth knowing: the `Schema Blocks: N` line now counts schema *nodes*, not
    `<script>` tags, on pages that use the array form.
  - **The same list `@type`, one layer out, in two consumers that never crashed.**
    `entity_checker.py` compared the raw value against its entity-type tuple and
    `generate_report.py` ran `str()` over it before an intersection — so
    `["LocalBusiness", "Organization"]` and `["NewsArticle", "Article"]` matched nothing and
    both simply returned empty. A multi-typed `Organization` was reported as having no entity
    signals at all, and the preferred-sources findings were silently skipped on every
    multi-typed publisher page. Both now normalise through their own `_type_names()`.
    `entity_checker.py` stores the *matched* name rather than the list, because
    `check_nap_consistency()` tests `entity["type"]` for membership and prints it — keeping the
    list there would have moved the same silent miss one layer further on. These two were found
    by probing the sibling scripts with array and multi-typed fixtures after the crashes above
    were fixed; `maps_checker.py`, `ecommerce_schema.py` and `content_brief.py` were probed the
    same way and already handle both shapes.
  - **And two more consumers on the same shape, both louder in their silence.** `faq_parity.py`
    gated on `get("@type") != "FAQPage"`, so the visible-HTML parity check passed silently on
    exactly the pages that carry FAQ markup alongside a page type — the ordinary
    `["WebPage", "FAQPage"]` shape. Because `validate_schema.py`, `parse_html.py` and
    `article_seo.py` all route their FAQ check through it, one gate disabled the finding in three
    scripts at once. `local_signals_checker.py` matched `"@type"\s*:\s*"LocalBusiness"` by regex
    over the raw HTML, which never sees the list form: a genuine local business carrying
    `["LocalBusiness", "Store"]` was told **at high severity** to add the schema it already had —
    the worst failure mode of the four, since it is a confident instruction to do the wrong thing.
  - **The fixes above are now one implementation, not seven.** Each script had grown its own
    `_type_names()` / `_is_type()` / `_schema_nodes()` / `_declares_type()` — the same helper
    written seven times, which is how the original single-shape assumption managed to be fixed in
    three places and missed in four. New `scripts/jsonld.py` holds `type_names()`, `is_type()`,
    `nodes()` and `declares_type()`, and all seven consumers delegate to it. Stdlib only:
    `faq_parity.py` and `validate_schema.py` are regex/json by design and must not acquire a
    BeautifulSoup dependency through a shared module.
    - **What deliberately did *not* move**: the retired and no-rich-results sets stay module-level
      in `validate_schema.py`, `parse_html.py` and `article_seo.py`, pinned to
      `references/schema-types.md` by `tests/test_schema_status_parity.py` (**D-017**).
      `jsonld.py` knows about JSON-LD *shapes*; it knows nothing about which types Google retired.
    - Two tests pin the consolidation per consumer: one asserts each module delegates to the shared
      `jsonld` (which also catches a script that loses its import in a later edit), the other that
      no private copy of the helpers has re-grown.
  - `tests/test_audit_script_crashes.py` (59 tests) covers all eight. Validated by reintroducing each
    defect one at a time and confirming the suite catches it — 300 passing, up from 241 — and by
    running the scripts end to end: `parse_html.py`/`validate_schema.py`/`article_seo.py` against a
    fixture carrying an array, a multi-typed node and a retired type; `validate_schema.py` against a
    multi-typed `FAQPage` whose answer is absent from the HTML, which now raises the parity finding
    it used to skip; and `broken_links.py --crawl` against a live site, which now completes and
    reports a genuine 2-hop chain where it previously raised on the first link.

### Changed

- **`.gitignore` covers `tier-3-4-implementation-brief.md`** — a planning document written against
  v1.10.0 that carries a personal machine path. Verified before ignoring: nothing in the repo
  references it, so hiding it creates no broken pointer — the failure mode fixed in 1.12.4 and
  1.12.6. Named explicitly rather than globbed; a `*brief*.md` pattern would also swallow output
  from `scripts/content_brief.py`.
  - Worth recording: **all nine features it proposed (F1–F8, S1–S2) have since shipped** — drift
    monitoring, semantic clustering, content briefs, e-commerce schema, the API tier system, maps
    intelligence, PDF reports, content-quality tools and headless rendering are all present. It is a
    record of completed work, not an outstanding plan.

- **FAQ Search Console API sunset — closed as unanswerable** (`references/schema-types.md`). The
  reported August 2026 window was investigated and **can be neither confirmed nor refuted**. It is
  now recorded as a settled position rather than a question awaiting an answer, so nobody re-opens
  it expecting a resolution that is not available.
  - **What was established**: Google's changelog carries exactly two FAQ entries — May 8, 2026
    (deprecation notice) and June 15, 2026 (documentation removed). Neither mentions Search Console,
    the Rich Results Test, or the Search Console API. The June and August phase dates exist only in
    secondary reporting, and the primary source that would have carried them was deleted.
  - **Why it cannot be settled here**: confirming it needs an authenticated `searchAppearance` query
    against a property that earned FAQ rich results before 2026-05-07. That is a *property*
    requirement, not a tooling gap — no work on this repo produces the data.
  - **What survives the closure**: the practice-problem conflation trap is retained as a **standing
    rule**, not a footnote to an open question. Searching Google's changelog for FAQ plus Search
    Console API surfaces boilerplate belonging to the practice-problem deprecation, which has an
    identical phased shape; it is the likeliest source of the secondary reporting's confidence, and
    the trap outlives the question. The two-window procedure and the unauthenticated `FAQPage`
    markup precondition are preserved for anyone who does have a suitable property.
  - **The operational advice is unchanged and unconditional**: any dashboard, BigQuery export or
    scheduled job still querying FAQ rich-result data should be checked against live responses,
    because the documented failure mode is silent nulls rather than an error. That holds whether or
    not the sunset is ever confirmed — which is why closing the question costs nothing.

## [1.12.6] - 2026-08-23

Three defects, all in the setup path for the one question this repo still cannot answer — whether
the Search Console API stopped returning FAQ data in August 2026. That path is where nothing looks,
because *"blocked on credentials"* reads as a complete explanation on its own. It was hiding an
uncommitted requirements file, an incomplete dependency list, and a verification procedure whose
prerequisite could only be satisfied by the thing it was a prerequisite for.

### Fixed

- **The FAQ verification procedure was circular** (`references/schema-types.md`) — it said to run the
  `searchAppearance` query "against a property with FAQ history", then confirm the property "actually
  had FAQ impressions before May 2026". **That confirmation needs the same authenticated API**, and
  Search Console's FAQ search-appearance filter was itself removed in June 2026, so the UI cannot
  answer it either. The prerequisite could only be satisfied by the thing it was a prerequisite for.
  - Replaced with **two windows run together** — one ending 2026-05-06 (the day before withdrawal)
    and one covering the last 90 days — plus a four-row table for reading the pair, including the
    genuinely ambiguous case where both come back empty.
  - The one part that *does* work unauthenticated is now separated out: FAQ rich results required
    `FAQPage` markup, so a site that never carried it certainly never earned them. Note added that
    `validate_schema.py`'s output never prints the literal string `FAQPage` — the hit is the FAQ
    withdrawal `[info]` line — and that archived copies matter, since markup removed since May 2026
    would make an eligible property look ineligible.

- **`requirements-gsc.txt` was referenced by four scripts and never committed** — `gsc_export.py`
  and `gsc_query.py`, plus their plugin-bundle copies, print *"pip install -r requirements-gsc.txt"*
  when Google auth libraries are missing. The file existed only on the maintainer's machine.
  **Anyone cloning the repo was sent to a file that isn't there** — the same shape as the
  removed-Google-tools defects fixed in 1.12.4, and invisible to every check that reads the working
  tree, because there the file is present.

- **It was also incomplete** — `gsc_export.py` needs `google-auth` and `google-auth-oauthlib`;
  `gsc_query.py` additionally needs **`google-api-python-client`** for `googleapiclient.discovery`.
  Only the first two were listed. `pip install -r requirements-gsc.txt` therefore satisfied one
  script and left the other failing on `ImportError` — pointing back at the same incomplete file.
  All four imports across both scripts are now covered, with a comment on each line saying which
  script needs it.

### Changed

- **`.gitignore` now covers Google service-account keys** — `gsc-oauth-token.json` and
  `gsc-client-secrets.json` were already ignored, but `scripts/gsc_query.py` and `gsc_export.py`
  both accept `GOOGLE_APPLICATION_CREDENTIALS` pointing at an arbitrary path, and the common habit
  is to drop the key in the repo root. A service-account key is a **long-lived credential with no
  expiry** — worse to leak than the OAuth token, which at least refreshes. Added
  `service-account*.json`, `*-service-account.json`, `sa.json`, `credentials.json`,
  `*-credentials.json`, `client_secret*.json`, `*.pem` and `*.p12`.
  - Every pattern was checked against all 10 tracked `.json` files first; none collide, and all
    tracked files remain visible to git after the change.

### Added

- **`tests/test_requirements_files.py`** — 4 tests: every `pip install -r X.txt` printed anywhere in
  the repo names a file that exists **and is tracked by git**, and `requirements-gsc.txt` covers
  every Google import in both GSC scripts. The tracked-by-git check is the one that matters here —
  existing on disk is not enough, and is precisely why this survived. Validated by dropping the
  package and by untracking the file.

## [1.12.5] - 2026-08-23

Three defects, each found by the fix before it. The command this repo recommended four times for
settling the FAQ Search Console API question could not parse; the guard written to catch that found a
second invented flag immediately; and the release-tag checker, on its first live run, correctly
failed a bad tag and then named the wrong commit to fix it.

### Fixed

- **The command this repo recommended for settling the FAQ API question could not run** —
  `references/schema-types.md` told readers to run `scripts/gsc_query.py` grouped by
  `searchAppearance`. The script's `--dimension` choices were `query, page, country, device, date`.
  **`searchAppearance` was not among them**, so the recommended command died on an argparse error
  before touching the network. `searchAppearance` and `hour` are both valid Search Analytics API
  dimensions and are now accepted.
  - Nothing caught this because the advice was never run: it needs credentials, and *"needs
    credentials"* reads identically to *"blocked"* whether or not the command is even valid. A
    documented command that cannot parse is worse than none — it sends the reader hunting for a
    credentials problem that does not exist.
  - The FAQ note now carries the exact runnable command, a **90-day** window (a shorter one can
    return nothing simply because the property had no FAQ-eligible impressions, which looks
    identical to the data having been withdrawn), and how to read the result: an absent FAQ row
    only means something if the property demonstrably had FAQ impressions before May 2026.

- **`references/audit-script-matrix.md` documented a flag that does not exist** — the
  `gsc_query.py` row, added in 1.12.0, invoked `--property SITE`. The script takes the site URL
  **positionally**. Found by the new guard below, not by review. (`gsc_export.py` genuinely does
  take `--property`, which is likely how the confusion arose.)

- **`check_tag_matches_version.py` suggested the wrong commit to fix a bad tag** — on its first live
  run (v1.12.4, which was mis-tagged like the two before it) the checker correctly failed, then
  named `7661274` as the fix target. That was the merge *after* the release-prep one, carrying work
  1.12.4 was never meant to include. `_likely_correct_commit` returned the **newest** commit
  declaring the version, which over-shoots the moment `main` moves past the release.
  - Walking plain history instead **under-shoots**: it returns the bump commit inside the release
    branch (`432e14d`) rather than the merge that put it on `main` (`db531ae`). Fixed with
    `--first-parent`, which keeps the walk on the main line. Verified against all three mis-tagged
    releases — the helper now returns exactly the commit each tag was hand-corrected to.
  - A checker that reports a real failure and then hands over a wrong command is close to the worst
    outcome available: it is authoritative enough to be trusted and specific enough to be run.

### Added

- **`tests/test_documented_commands.py`** — 7 static checks comparing what the docs invoke against
  what the scripts declare: every `python scripts/X.py` names a real script, every `--flag` is
  declared by that script, every `--flag value` is within that flag's `choices`, and `gsc_query.py`
  accepts the API dimensions. No execution, no network, no credentials. Validated by reintroducing
  both defects above.

## [1.12.4] - 2026-08-23

Closes out the audit sequence. The eight files PR #24 marked *"corrected"* were corrected for one
thing each and only scanned beyond it — reading them found three more pointing at Google tooling
that no longer exists, the oldest naming a setting retired seven years ago. Separately, two
consecutive releases were tagged one merge too early, so the tagged tree self-reported the previous
version; that now fails CI instead of going unnoticed until someone installs from the tag.

### Fixed

- **Three historical tags were found mis-tagged** by running the new check across all 30 release tags:
  - **v1.8.1** — `AGENTS.md` left on `1.8.0` while every other file was bumped
  - **v1.6.0** and **v1.5.9** — the plugin bundle still declared `1.5.6`, and neither CHANGELOG had a
    section for its own version, so both shipped a bundle reporting the wrong version to users
  - Left in place deliberately: all three are long superseded, and moving published tags is
    disruptive for no benefit. Recorded here so the history is not silently clean.

- **`crawl-indexation.md` pointed at four removed or unsupported controls** — the section on
  *"Crawl Rate Limit"* told readers to use `Crawl-delay` in robots.txt (**Googlebot has never
  honoured it**; Bing and Yandex do) and described the Search Console crawl-rate setting as
  *"legacy; Google mostly ignores this now"* when it was **removed on 8 January 2024**. Two rows of
  the crawl-waste table sent readers to *"configure URL parameters in GSC (legacy tool, still
  available)"* — **removed 28 April 2022** — and to *"set preferred domain in GSC"* — **retired in
  2019**. Replaced with what actually works: server health and response time, `503`/`429` for
  emergency throttling, and canonicals plus redirects for the duplicate cases.

- **`international-seo.md` sent readers to a report removed four years ago** — *"GSC → Legacy Tools
  → International Targeting"*. The report and its country-targeting setting were **removed on 22
  September 2022**, and hreflang errors have not been reported in Search Console since. Rewritten
  around the signals that still exist (hreflang, ccTLD, local signals) and pointing at
  `scripts/hreflang_checker.py` for the validation Search Console no longer provides.

- **`link-building.md` treated disavow as a routine remedy** — a *"Toxic link %"* scoring row made
  `> 15%` mean *"disavow needed"*. Google's guidance is that **most sites never need the tool**: it
  is for an active manual action or a documented negative-SEO campaign. Disavowing on a computed
  score strips credit from borderline-but-legitimate links Google was still counting, for no
  compensating gain. **"Toxic links" is a vendor metric Google does not use or publish.** Gated the
  workflow, relabelled the metric, and fixed the tool path — the file pointed at *"Legacy Tools →
  Disavow"* while `backlink-quality.md` pointed at *"Security & Manual Actions → Disavow"*; the tool
  is neither, it is standalone.

- **`backlink-quality.md`** (surfaced by the above, not itself in the reviewed set) — its workflow
  auto-disavowed everything scored `high_risk` with no human confirmation, and carried the second
  wrong tool path. Same gate applied; nothing is auto-disavowed.

- **Verified clean, no further defects**: `image-seo.md` (sub-scores sum to 100; the AVIF/WebP
  compression claims are mutually consistent against the JPEG baseline), `local-seo.md`,
  `programmatic-seo.md` (its one Search Console path is current), `content-eeat.md` and
  `core-eeat-framework.md`. Every sub-score allocation across all eight sums to 100, and every
  `scripts/*.py` reference resolves.

### Added

- **`scripts/check_tag_matches_version.py` + `.github/workflows/verify-release-tag.yml`** — verifies
  that a release tag points at a tree which actually declares that version. **v1.12.2 and v1.12.3
  were both tagged against a local `main` that had not pulled the release-prep merge**, so each tag
  sat one merge too early and the tagged tree self-reported the *previous* version. Both times the
  release notes were correct — they are generated from the CHANGELOG on disk, not from the tag — so
  nothing looked wrong until someone installed from the tag.
  - `check_version_sync.py` cannot catch this: it checks the **working tree**, which is consistent
    right after a bump. The defect is in what the tag points at.
  - Runs in its own workflow, because the main one filters `push` by path and **path filters never
    match a tag push** — a tag job added there would have silently never run.
  - On failure it names the commit that does carry the version bump and prints the exact
    `git tag -f` to fix it, rather than just reporting a mismatch.
  - Excluded from the plugin bundle (`setup-plugin.sh`, `check-plugin-sync.py`) alongside the other
    maintainer-only tooling; it needs git history and is useless to plugin users.

- **`tests/test_tag_version_check.py`** — 12 tests covering the extractors, tag-pattern matching, and
  two guards on the checker itself: that every path it reads exists, and that it covers every file
  declaring a version. An incomplete source list is the worst failure mode for a guard — it passes by
  finding nothing to compare, and looks green.

- **`tests/test_removed_google_tools.py`** — 8 tests barring directives to use Google tooling that
  has been removed, requiring disavow guidance to be gated on a manual action, and requiring any
  "toxic" scoring to be labelled a vendor metric. The patterns match *instructions to use* a tool,
  never mentions of it, so a file can freely explain that something was removed — that is how a
  reader learns it is gone. Validated by reintroducing two of the defects.

## [1.12.3] - 2026-08-23

Two audits, both prompted by the same discovery: the previous release's "verified, no change needed"
verdicts came from grepping for dates and statistics, and that cannot see a wrong fact, a broken
formula, or a security regression. Reading the five files found defects in **all five**. Running the
arithmetic on every scoring rubric found four more. None of the nine contained a date or an
out-of-range number.

### Fixed

- **The canonical GEO worked example was wrong twice** (`audit-output-example.md`) — its headline
  said 41/100 while its own five rows compute to 42.5, and its Technical Accessibility row was docked
  to 70 with *"no llms.txt ❌"* given as a reason. That is a **fourth copy** of the llms.txt scoring
  contradiction, in the one place that propagates furthest: worked examples get copied verbatim.
  Corrected to 90 on that dimension and 47/100 overall.
- **The Health Score example demonstrated a procedure and then did not follow it** — it computed
  `base=61, Critical −15×0, Warning −5×2 = 51`, then reported **61**, the pre-deduction base, via an
  unexplained *"→ adjusted 61."* The deductions were performed and silently discarded. Recomputed
  against the example's own findings (2 High + 1 Quick Win): 61 − 16 − 1 = **44**.
- **Three different deduction schedules for one score** — `AGENTS.md` and `02-full-site-audit.md`
  said *Critical −15, Warning −5*; `19-quality-gates-hard-rules.md` rule 3, which **validates** the
  Health Score, said *Critical −15, High −8, Medium −3, Low −1*. The gate checked against a schedule
  the instructions did not use, and "Warning" is not a severity the audit output template emits at
  all. All three now carry the four-severity schedule, including the chain-of-thought template.
- **The GEO Score and `content-eeat.md` stated weights but no aggregation formula** — the same
  ambiguity that let CITE and CORE-EEAT grade a perfect score as "Poor". Both now state: score each
  dimension 0–100, `Σ(weight × score)`, no further division.
- **Verified correct, no change**: `eeat-framework.md` (states the formula and carries a worked
  example that computes exactly), `backlink-quality.md` (*"each factor scored 0–100 independently,
  then weighted"*). Reported because a negative result on a rubric that was checked is worth
  distinguishing from one that was not.
- **A § 19 hard rule was factually wrong** (`19-quality-gates-hard-rules.md`, `AGENTS.md` § 18) —
  *"GPTBot ≠ training only. Blocking it also limits ChatGPT Search citation. Users who block GPTBot
  expecting only training-opt-out lose live search visibility."* OpenAI runs three independent
  agents: `GPTBot` (training), `OAI-SearchBot` (ChatGPT Search index), `ChatGPT-User` (live
  fetches). **Blocking one has no effect on the others.** `04-technical-seo.md` stated this
  correctly a few files away. The rule told site owners that opting out of model training costs
  them ChatGPT visibility — foreclosing a real licensing decision on a false premise. It survived in
  the *myths* section, where readers go specifically to have misconceptions corrected.
  - `tests/test_crawler_claims.py` added: 14 tests across both trees barring the false phrasing and
    requiring the § 19 rule to name `OAI-SearchBot`. Validated by reintroducing the original wording.
- **`keyword-strategy.md` priority formula could never produce its own top tier** — documented as
  `Σ(Factor Weight × Score) / 5` with weights summing to 100% and scores 1–5. The weighted sum
  already lands on 1–5; the `÷5` capped the maximum at **1.00**, which the priority table classifies
  as *"P3 — track but don't prioritize."* A perfect keyword scored lowest. Division removed.
- **`cite-domain-rating.md` and `core-eeat-framework.md` graded perfection as "Poor"** — items score
  0/5/10, so dimension averages and the weighted total land on **0–10**, while the grade bands are
  **0–100**. No normalisation was stated. A page or domain passing every item scores 10 and reads as
  *"0–39 Poor"*. Both now specify ×10 before reading the bands.
- **`site-migration.md` shipped an SSRF vector the repo had already closed** — an inline redirect
  validator looping a migration map through `requests.get(old_url, allow_redirects=True)` with no
  URL validation. That is exactly what `validate_url()` was added to `redirect_checker.py` to
  prevent in v1.10.2: a redirect map is attacker-influenced input, and one `Location:` header
  pointing at `169.254.169.254` walks the checker into a cloud metadata endpoint. Replaced with the
  shipped `redirect_checker.py`, which validates per hop.
  - Also: `scripts/crawl_urls.py` does not exist (→ `site_mapper.py`), and "resolve in ≤ 2 hops"
    contradicted the same file's redirect-map rule and Common Mistakes table, both requiring
    single-hop.
- **`entity-optimization.md` signal 36 named the training-only crawler** — measuring AI *recognition*
  (signals 28–29) while checking `GPTBot`, which has no bearing on it. Now names `OAI-SearchBot`,
  `ChatGPT-User`, `PerplexityBot` and `ClaudeBot`.
  - Its AI Entity Resolution Test also collapsed AI Overviews and AI Mode into one column, though
    this repo documents them as distinct citation engines sharing only 13.7% URL overlap — hiding
    exactly the gap the test exists to find. Split into separate columns; bands rescaled /48 → /60
    with the original proportions preserved (75/50/25%).
- **Sitelinks Searchbox presented as a live feature in three places** — `schema-types.md` records it
  as removed from the Search UI in January 2026, yet `industry-templates.md` recommended `WebSite`
  schema *for* it (×2), `schema-types.md` itself described it in the present tense, and
  `analytics-reporting.md` listed its Search Console enhancement report. Corrected without
  recommending removal of the markup, per § 19 rule 10.

### Added

- **`tests/test_scoring_rubrics.py`** — 54 tests. Asserts every weight column in every reference file
  sums to 100%, that the GEO worked example equals its own rows, that no worked example deducts for a
  missing llms.txt, and that the Health Score example applies the deduction schedule it prints.
  Validated by reintroducing each of the three example bugs in turn. None of these defects contained
  a date or an out-of-range value, which is why every previous sweep missed them — this suite runs
  the maths instead of reading for suspicious-looking numbers.

Re-review of the five reference files that v1.12.2's predecessor marked *"verified, no change
needed."* That verdict came from a grep for date-bearing and externally-sourced claims. Reading the
files end to end found defects in **all five**, plus three contradictions they exposed elsewhere.
The labels are corrected in place to say what the earlier pass actually did.

## [1.12.2] - 2026-08-23

Follow-up to 1.12.1, which landed the Codex size fix but left `AGENTS.md` 42 bytes under a cap that
is **combined** across every instruction file Codex loads — still truncating for anyone carrying
their own root `AGENTS.md`. This takes the margin to 2.5 KiB and fixes a third copy of the llms.txt
scoring contradiction that the trim exposed inside `AGENTS.md` itself.

### Changed

- **`AGENTS.md` trimmed 32,726 → 30,235 bytes (2.5 KiB headroom, was 42 bytes)** — v1.12.1 got the file
  under Codex's 32 KiB cap but left it a rounding error from breaching again, and the cap is *combined*
  across every instruction file Codex loads, so any user with their own root `AGENTS.md` still truncated.
  Three subsections whose fuller versions already live in `references/procedures/` are replaced with
  summaries plus pointers: **Audit Process** (§2 → `02-full-site-audit.md`), **GEO Score Components**
  (§3 → `03-geo-ai-search.md`), and **Key Technical Checks** (§4 → `04-technical-seo.md`). Each target
  was verified to be a strict superset first. The header threshold, CWV thresholds, evidence-integrity
  rules, finding format and output template stay inline — those are contracts, not detail.
  `tests/test_agents_md_size.py::test_agents_md_keeps_usable_headroom` now **passes outright** instead
  of `xfail`ing.

- **The robots.txt GEO guardrail moved rather than being cut** (`references/procedures/03-geo-ai-search.md`)
  — the rule against recommending removal of legitimate Googlebot `Disallow` rules (facets, pagination,
  filtered URLs) existed **only** in `AGENTS.md`. Deleting it would have lost it; it is now in the
  procedure file, with §3's quick-check table repointed at its new home.

- **`references/schema-types.md` — FAQ Search Console API sunset re-checked (2026-08-23)** — the reported
  August 2026 window is now current, so it was re-verified rather than left carried. **Still not
  confirmable**: Google's changelog has exactly two FAQ entries (May 8, deprecation notice; June 15,
  documentation removed) and **neither mentions Search Console, the Rich Results Test, or the Search
  Console API**. The secondary attribution stands.
  - Recorded the reason this keeps *looking* confirmed: searching Google's changelog for FAQ plus
    Search Console API surfaces the phased-removal boilerplate and the line *"The Search Console API
    will continue to support the practice problem type through January 2026"* — which belong to the
    **practice-problem** deprecation, not FAQ. That deprecation has an identical phased shape (SERP
    feature → Search Console + Rich Results Test → API last), so it is easy to misattribute, and it is
    the likeliest source of the secondary reporting's confidence. Documented as a named trap so the
    next reader does not "confirm" it by accident.
  - Recorded what would actually settle it: an authenticated `searchanalytics.query` grouped by
    `searchAppearance` against a property with FAQ history, via `scripts/gsc_query.py` with
    `GSC_CREDENTIALS` set. No credentials are configured in this repo, and unauthenticated checks
    cannot answer it.

### Fixed

- **A third copy of the llms.txt scoring contradiction, in `AGENTS.md` itself** — v1.12.0 removed
  llms.txt from the GEO rubrics in `ai-search-geo.md` and `03-geo-ai-search.md`, but `AGENTS.md` §3
  still read *"Technical Accessibility (AI crawlers, SSR, llms.txt) | 20%"* — with the correct prose
  ("Search ignores llms.txt") four lines below it. The exact prose-vs-scoring split that file's parity
  test exists to catch, missed because the test only looked at the two reference files.
  **`AGENTS.md` is the copy that matters most**, not least: it is what Codex and every other
  AGENTS.md-compatible tool loads automatically. Surfaced only because the trim required reading the
  section closely.
  - `tests/test_geo_signal_parity.py` extended with two `AGENTS.md` guards (rubric excludes llms.txt;
    the Google position travels with any mention) and `AGENTS.md` added to the byte-identical
    both-trees check. Validated by reintroducing the exact v1.12.0 bug and confirming it fails.

- **Duplicate step number in `references/procedures/04-technical-seo.md`** — two steps numbered `10`;
  renumbered to 10/11/12. Spotted while verifying the section was a superset of what `AGENTS.md` carried.

## [1.12.1] - 2026-08-23

> Folds in what was sitting under `[Unreleased]`: the reference-file refresh (PR #24) landed on
> `main` before this version was tagged, so it ships inside 1.12.1 and is described here rather
> than being held back for a release it would not actually be part of.

Two workstreams. **Codex compatibility** — `AGENTS.md` was over the instruction-file budget and
silently truncating. **Reference accuracy** — the thirteen March-dated reference files came due
for review, and auditing them turned up three real defects rather than just stale timestamps.

### Fixed

- **`AGENTS.md` no longer truncates on Codex** — the file was **37,238 bytes** against Codex's
  32 KiB `project_doc_max_bytes` default. Codex truncates **silently**: no warning in the TUI,
  `/stats`, `exec`, or the VS Code extension, and everything past the cutoff is never sent to the
  model. Since the README advertises AGENTS.md compatibility, this was a correctness bug, not
  housekeeping. Five sections were invisible to every Codex user:
  §22 Drift Monitoring, §23 Semantic Clustering, §24 E-commerce, §25 Maps Intelligence, and the
  Google API Tier System — plus **the "Full Detail Reference" table**, the map to `references/`,
  so the agent could not find the files it was being told to read. Now **32,726 bytes** with
  nothing truncated.

- **12 CLI tools were missing from `references/audit-script-matrix.md`** — `content_quality.py`,
  `gsc_export.py` and `render_page.py` appeared in **no** index at all; the other nine
  (`content_brief`, `crux_history`, `drift_monitor`, `ecommerce_schema`, `ga4_report`,
  `google_api_tier`, `gsc_query`, `maps_checker`, `topic_cluster`) were listed only in the
  AGENTS.md section that truncates. The matrix now indexes **all 45** CLI tools and is the single
  source of truth; `render_page.py` and `google_api_tier.py` were added to the Utilities table.

- **Four procedure files were unreachable from `AGENTS.md`** — `01-request-detection-routing.md`,
  `16-strategy-roadmap.md`, `17-monthly-maintenance.md` and `19-quality-gates-hard-rules.md` had no
  pointer, so the agent had no route to them. All **25** are now referenced, with none broken.

- **README version badge and Layer 1 size** — badge tracked 1.10.2 through two releases; the
  architecture note claimed `AGENTS.md (~27KB)` when it was 37 KB.

- **"Helpful Content" described as a live, separate system in three places** — `references/programmatic-seo.md`
  called it the "Helpful Content System (2022-ongoing)" and both it and `references/local-seo.md` framed thin
  content as a "Helpful Content risk", while `references/procedures/06-content-eeat-and-pruning.md` and
  `references/analytics-reporting.md` correctly recorded it as **merged into core in March 2024**. The plugin
  contradicted itself, and the practical harm is specific: it implies a client should wait for "the next
  Helpful Content update", which will never come. Rewritten to say helpfulness is weighted continuously
  inside core — the site-wide effect persists, the separate event does not.

- **Cross-language canonicalization was uncovered** (`references/international-seo.md`, `scripts/hreflang_checker.py`)
  — the reference required hreflang to *point at* canonical URLs (rule 4) but never said each language version
  must canonicalize to **itself**. A French page canonicalizing to the English one declares itself a duplicate,
  collapsing the language cluster and silently voiding an otherwise valid hreflang set. Added as rule 6 with the
  Search Console symptom ("Duplicate, Google chose different canonical" while hreflang validates cleanly).
  `check_canonical_alignment()` now detects the specific case — canonical matching one of the page's own
  hreflang alternates — and names it, instead of reporting the generic "points to a different URL". The generic
  branch and the passing branch are unchanged.

- **JPEG XL row was stale** (`references/image-seo.md`) — said "Chrome roadmap restored late 2025". Chrome 145
  (Feb 2026) ships a Rust decoder but **behind `chrome://flags`, off by default**; Safari is default-on, Firefox
  is Nightly. The verdict ("not production-ready") was already right; the evidence behind it was not. Chrome's
  default-on is expected H2 2026 but Google has not confirmed its stated conditions are met, so the row says so
  rather than predicting.

- **Thirteen reference files carried "Updated: March 2026"** while three of them had already gained
  August 2026 content in v1.12.0 — the canonical re-evaluation ceiling in `crawl-indexation.md` and the
  AI-citation spam-policy entries in `link-building.md` and `programmatic-seo.md` were sitting under a
  five-month-old header. All 13 refreshed; no reference file now lapses before 2027-02-11.

### Changed

- **`AGENTS.md` §21 Script Toolbox** — the 39-row inventory table (the file's largest section at
  5,119 bytes) is replaced with a pointer to `references/audit-script-matrix.md`. The operating
  rule and the three runnable commands stay inline. Content was **moved, not deleted** — the matrix
  now covers more scripts than the table ever did.

- **Routing Index and Full Detail Reference merged into one table** — two adjacent tables both
  mapping need→file became a single `Goal | Read | Run | Procedure` table, and it now sits at byte
  853 instead of 35,781. This is the structural half of the fix: everything else in `AGENTS.md` is
  recoverable by reading a reference file, but only while the agent can still see the table telling
  it which file to read.

- **README documents Codex's instruction budget** — `project_doc_max_bytes` is a **combined** cap
  across every instruction file Codex loads in the hierarchy, not this file alone, so a user with
  their own root `AGENTS.md` spends the same budget. No amount of self-trimming can guarantee fit;
  the README now says so and gives the `~/.codex/config.toml` override, plus the symptom to watch
  for (Codex acting unaware of §§22–25).

- **Each refreshed file records what its review actually consisted of**, in an HTML comment beside the date, so
  the new timestamp does not overclaim. Eight are marked `corrected` with the specific change. Five —
  `keyword-strategy`, `industry-templates`, `site-migration`, `cite-domain-rating`, `entity-optimization` — are
  marked `verified, no change needed`: they were audited for Google-behaviour claims and externally-sourced
  statistics and contain neither, their numbers being internal rubric thresholds that do not decay. A negative
  result is still a review, but a reader deserves to know which kind they are looking at.
  **September 2025 remains the current Quality Rater Guidelines version** — re-verified, so the E-E-A-T files
  needed no change.

### Added

- **`tests/test_agents_md_size.py`** — four guards, in both trees: the file fits the 32 KiB cap;
  headroom under 512 bytes `xfail`s rather than passing silently (it is currently 42 bytes — known,
  accepted, and documented); the Routing Index stays within the first 4 KB; and every procedure
  file on disk is reachable from `AGENTS.md` with no broken pointers. Validated by reintroducing
  each failure mode in turn and confirming all three are caught.

## [1.12.0] - 2026-08-22

Refresh of the Google-facing guidance against everything Google shipped between the last content
update and 2026-08-22, verified against primary sources (the Search Status Dashboard and
`developers.google.com/search/updates`) rather than third-party reporting. Two internal
contradictions are resolved and a parity test added so they cannot silently return.

### Added

- **Search Generative AI performance reports** (`references/analytics-reporting.md`) — Google launched
  direct measurement of AI Overviews / AI Mode impressions on June 3, 2026. The reference was dated
  March 2026 and still taught that Google AI visibility could only be inferred from proxies. Documents
  what the report does and does not contain (impressions by page/country/device/date; **no** clicks,
  CTR, queries or position), that rollout is partial, and that the AI-features opt-out control is a
  High-Risk deliverable under § 19 rule 11.
  - **No-API warning recorded explicitly.** There is no Search Console API endpoint, no BigQuery
    export, and `searchanalytics.query`'s `type` field is unchanged. Without this stated, the skill
    would confidently invent an API call — a fabrication guard, not a footnote.

- **`scripts/gsc_ai_import.py`** — Ingests the hand-exported generative-AI CSV and normalises it into
  the row shape `gsc_query.py:format_rows()` produces. Manual export is the *only* mechanically
  possible path, so `gsc_query.py` was deliberately **not** extended. Rejects a standard Performance
  export rather than silently mis-reading it, and never synthesises the absent metrics.

- **Preferred sources** (`references/ai-search-geo.md`, new § under Platform-Specific Optimization) —
  Previously zero coverage. The Top Stories carousel went live *inside* AI Overviews on July 17, 2026
  and surfaces the searcher's preferred sources, making this the only AI-answer visibility lever the
  reader controls rather than the ranking system. Covers all three documented integration routes and
  the host-level eligibility rule (`example.com` and `code.example.com` qualify; `example.com/blog`
  does not).

- **`scripts/preferred_sources_checker.py`** — Dependency-free, standard library only, matching
  `faq_parity.py`. Detects the publisher.js tag, the button element, the deeplink and the advanced JS
  API, and reports host-level eligibility. Catches the silent-failure case where the button element is
  present but publisher.js is not loaded. Gated in `generate_report.py` on a publisher schema signal
  (`NewsArticle`/`NewsMediaOrganization`/`LiveBlogPosting`) so it does not fire on every site.

- **`AGENTS.md` § 19 / `19-quality-gates-hard-rules.md` — new rule 10c** — Google's spam policy
  definition was rewritten on May 15, 2026 to cover *"attempting to manipulate generative AI responses
  in Google Search"*, and the June 24 and August 18–21, 2026 spam updates enforced it. Bought or placed
  citations, recommendation-poisoning listicles, and coordinated posting for citation capture are now
  spam. **The carve-out is stated as a test, mirroring rule 10b:** the barred thing is the *stated
  purpose*, not the channel. § 3's Quora, Reddit, YouTube and Wikipedia playbooks remain fully in
  scope; the same action flips to spam when the goal becomes placement rather than usefulness.

- **`tests/test_geo_signal_parity.py`** — 13 tests guarding the llms.txt fixes below across both trees.
  Validated the way `test_schema_status_parity.py` was: each drift reintroduced one at a time and
  confirmed caught (rubric row in either file, report severity re-escalation, and complete removal of
  the checker's disclaimer).

- **Product `category` and sale duration** (July 7, 2026) — `Product.category` (Text *or* CategoryCode)
  and the `priceSpecification` `validFrom`/`validThrough` sale range were absent from the repo entirely.
  Added to `references/procedures/24-ecommerce-seo.md` with markup examples, and validated in
  `scripts/ecommerce_schema.py`. The sale-duration check only fires on markup that actually claims a
  `SalePrice` — a plain price needs no date range.

- **Canonical re-evaluation timeframe** (`references/crawl-indexation.md`, `canonical_checker.py`) —
  Google's canonicalization guide was updated July 10, 2026: re-evaluation can take **up to two weeks**.
  Recorded as the ceiling it is — Google publishes no minimum, median or distribution, so it does not
  support "usually two weeks" or any average-case claim.

- **Social and video platform performance guide** (July 29, 2026) — cross-linked to § Brand Mention
  Channels, which asserted the YouTube/Reddit correlation without naming how the resulting Search
  visibility gets measured.

### Changed

- **llms.txt comes off the GEO scoring rubric** — The prose in `ai-search-geo.md` and
  `03-geo-ai-search.md` already said Google ignores llms.txt (June 2026), while the GEO Health Score
  rubric in **both** files still listed "llms.txt present" as a Technical Accessibility signal, and
  "Create /llms.txt" sat at **#1** under GEO Medium Effort. This is the same doc/code drift 1.11.0
  fixed for schema status: a green `check-plugin-sync.py` proves the trees are *identical*, never that
  either is *correct*. Removed from both rubrics, demoted to last under Medium Effort and labelled
  non-Google-only, and the GEO error-handling row rewritten from "note the absence" to "not a finding
  for Google".

- **Incentivized reviews promoted from EU-UCP framing to a global Google guideline**
  (`24-ecommerce-seo.md`) — the review snippet guideline added July 24, 2026 applies wherever the site
  operates. The rule covers the visible page *and* the structured data. Disclosed incentivized reviews
  remain permitted — the defect is the missing disclosure, so the doc explicitly bars recommending
  deletion of a compliant programme.

- **Algorithm Update Response Protocol** (`analytics-reporting.md`) — added the Aug 18–21, 2026 spam
  update and an AI-manipulation response row; folded the standalone "Helpful Content" row into core,
  where it has belonged since 2024. Added a dated update-history table sourced from the Search Status
  Dashboard, with an explicit instruction not to attribute a drop to an update Google never confirmed.
  **There was no core update in July or August 2026** — the most recent is May 2026 — and several
  third-party trackers claim otherwise.

- **`.gitignore`** — Added a local agent tool's session directory (session data, audit logs and knowledge base — ~681 files regenerated per session) and `.mcp.json` (MCP server wiring pointing at a locally installed binary). Both sat untracked in the repo root and appeared in every `git status`, making accidental inclusion in unrelated commits easy. Neither was ever tracked, so no history is affected. `.cursor/rules/*.md` is deliberately not ignored — those are authored shared agent rules rather than generated state.

- **Retired the "zero-click impressions ⇒ AI Overview presence" proxy** — superseded by direct
  measurement. Retained only for date ranges predating the report's availability on a property.

- **`references/schema-types.md`** — the FAQ Search Console API sunset window (August 2026) is now
  current. Re-checked and still not confirmable against any Google primary source, so the secondary
  attribution stands. Added the actionable part: the documented failure mode is **silent nulls, not an
  error**, so a pipeline that "still runs" is not evidence the data is still arriving.

- **`scripts/llms_txt_checker.py`** — the Google position now travels with the script's own output
  (docstring, human footer, and a `google_search_signal: false` field in JSON), because script output
  is routinely pasted into reports without the surrounding reference docs. The `🔴` critical-failure
  marker was replaced for a file whose absence has no Google Search effect.

### Fixed

- **`scripts/generate_report.py`** — the "No llms.txt found" finding was emitted at `warning`,
  consuming Health Score and reviewer attention for a file Google does not read. Demoted to `info`
  and retitled, with the June 2026 confirmation stated in the finding itself.

- **`README.md` version badge** — stuck at 1.10.2 since the 1.11.0 release; now tracks the current
  version.

- **`references/audit-script-matrix.md`** — review date had lapsed (2026-06-26); refreshed along with
  the two new script registrations.

## [1.11.0] - 2026-08-17

> Supersedes the 1.10.3 version bump, which was raised and then superseded
> within the same day and never tagged. Its entries are folded in below, so
> anything referencing 1.10.3 (PR #17, commit messages) is covered here.

### Added

- **Visible-HTML parity check for FAQ answers** — Flags FAQ answer text that appears in JSON-LD but not in the rendered HTML: the markup satisfies a parser while users and AI crawlers see nothing. A specialisation of `references/procedures/03-geo-ai-search.md` step 4, feeding the Citability dimension of the GEO Score.
  - New dependency-free module `scripts/faq_parity.py`. `validate_schema.py` is regex/json only and must not grow a BeautifulSoup dependency.
  - Comparison is **containment over normalised text**, not equality: tags stripped, entities unescaped (including the `U+00A0` that `&nbsp;` produces), whitespace collapsed, casefolded. JSON-LD `answerText` routinely carries markup the rendered DOM does not.
  - `<script>`/`<style>` contents are stripped before comparison, so JSON-LD cannot trivially "contain" its own answer text.
  - Severity split by what the script can actually know: **High** in `parse_html.py`/`article_seo.py`, which run against fetched pages where absence is a real signal; **`[info]` only** in `validate_schema.py`, gated to `.html`/`.htm`. On `.jsx`/`.tsx`/`.vue`/`.svelte`/`.php`, answer text legitimately lives in props, a `.map()` or a CMS fetch — flagging there would be a false positive on exactly the frameworks the script advertises support for.
  - Answers under 25 normalised characters are skipped; short strings match incidentally and containment would be meaningless.

- **`tests/test_schema_status_parity.py`** — Asserts the script-level schema status sets match the tables in `references/schema-types.md`, that the retired and no-rich-results buckets are mutually exclusive, and that all three scripts agree with each other. `check-plugin-sync.py` verifies the two trees are identical but says nothing about whether either is *correct* — a green sync check sat on top of every bug fixed in 1.10.3. Verified by reintroducing each of those bugs in turn; the new test catches all four.

- **Tests** — 45 new tests; 117 total, up from 72. Of these, 18 regression tests in `tests/test_validate_schema.py` cover the schema status fixes (rich-results-removed types stay `[info]` and never block, `FAQPage` carries no gov/health restriction, `Dataset` never triggers `_is_critical()`, truly retired types still block, and neither bogus practice-problem spelling is flagged) and all 18 fail against the pre-fix code. The remaining 27 cover FAQ visible-HTML parity and doc/code status parity.

### Changed

- **FAQPage comes off the severity ladder** — `references/procedures/05-schema-structured-data.md` step 6 and the `references/schema-types.md` FAQPage row/decision tree no longer say "Info priority", which implied a defect where none exists. Replaced with a routing statement: *not scored for Google rich results; scored under § 3 GEO citability*.
  - The finding is rerouted, not dropped. `procedures/03` previously never mentioned FAQPage, so removing the label alone would have made it vanish. Step 3 now scores FAQ Q&A content as a Citability signal and step 4 covers visible-HTML parity, with cross-references in both directions between `03` and `05`.

- **`AGENTS.md` §19 / `19-quality-gates-hard-rules.md` — new rule 10b** — Rule 10 protects the FAQPage *markup*; 10b protects the *content*. Never recommend deleting or trimming FAQ content **on the grounds that Google withdrew FAQ rich results**. Carve-out is explicit so quality-based pruning still works: § 6 may still cut thin, duplicated or keyword-stuffed FAQ blocks, and `ai-generated-content-artifacts.md` may still flag an answer block that does not stand alone. The test is the stated reason, not the action.

- **Schema status sets hoisted to module level** in `validate_schema.py` (`RETIRED_TYPES`, `NO_RICH_RESULTS_TYPES`) and `parse_html.py` (`DEPRECATED_SCHEMA`, `NO_RICH_RESULTS`) so the parity test can import them. Minimal form of the single-source-of-truth refactor; behaviour unchanged.

- **`references/schema-types.md`** — `Practice Problem` and `Dataset` removed from the RETIRED table (both contradicted the rich-results-removed table above it); `Quiz` and `Dataset` rows added to RICH RESULTS REMOVED; `EnergyConsumptionDetails` added to RETIRED. FAQ tooling-sunset phases (search appearance filter, rich result report, and Rich Results Test in June 2026; Search Console API in August 2026) recorded and **explicitly attributed to secondary reporting** — Google deleted the FAQ documentation on June 15, 2026, so only the May 7, 2026 withdrawal is confirmable against Google's own changelog.

- **`AGENTS.md` §19 and `references/procedures/19-quality-gates-hard-rules.md`** — Retired-schema list no longer lists Practice Problem; Dataset and Quiz notes clarified so docs and scripts agree.

### Fixed

- **Schema status correctness across `validate_schema.py`, `article_seo.py`, `parse_html.py`** — The three scripts hand-maintained schema-status sets that had drifted from each other and from `AGENTS.md` §19, causing the skill to emit recommendations that contradicted its own hard rules. All three now agree.

- **`scripts/validate_schema.py`** — `FAQPage` no longer carries the superseded Aug 2023 "government and healthcare sites only" restriction. Google withdrew FAQ rich results for *all* sites on May 7, 2026, including the gov/health sites that had retained them; the `FAQPage` *type* was never deprecated. It is now reported as `[info]` with keep-the-markup guidance.

- **`scripts/validate_schema.py`** — `Dataset` removed from the `retired` set. Google's November 5, 2025 update *clarified* that Dataset markup is consumed by Dataset Search rather than general Google Search — a scope clarification, not a retirement. Because `_is_critical()` matches the substring `"retired"`, this made the script exit 2 and **hard-block edits on pages carrying valid Dataset markup**.

- **`scripts/article_seo.py`, `scripts/parse_html.py`** — `HowTo` and `FAQPage` moved out of `DEPRECATED_SCHEMA` (which emitted Critical / "Remove deprecated schema type immediately") into a new `NO_RICH_RESULTS` set emitted at Info severity with keep-the-markup guidance. Both prior branches violated `references/procedures/19-quality-gates-hard-rules.md` rule 10.

- **`scripts/article_seo.py`** — Fixed a latent `NameError`: the structured-data extractor referenced `RESTRICTED_SCHEMA` from its own producer block, separate from the consumer branch in `detect_seo_issues`.

- **Practice problem schema type corrected to `Quiz`** — `validate_schema.py` used `"PracticeProblem"` and the other two used `"PracticeProblems"`. Neither is a real schema.org type (both 404); the markup behind Google's retired practice-problem feature is `@type: Quiz`, which remains valid under `LearningResource`. Both dead strings never matched real markup. Now keyed on `Quiz` and treated as rich-results-removed, not retired.

- **`EnergyConsumptionDetails` added to the retired sets** — Documented in `AGENTS.md` and `references/schema-types.md` but present in no script. Confirmed retired April 24, 2025, replaced by the `Certification` type.

## [1.10.2] - 2026-08-12

### Fixed

- **`scripts/robots_checker.py`** — Consecutive User-agent lines now form one group sharing the rules that follow (RFC 9309 sec 2.2.1). Previously only the last agent in a stacked block received the Disallow rule. Also fixed case-sensitive user-agent matching — tokens are now matched case-insensitively per the RFC while preserving original casing for display.

- **`scripts/validate_schema.py`** — JSON-LD extraction regex no longer requires `type` to be the sole attribute on the `<script>` tag. Sites using Yoast (`class="yoast-schema-graph"`), Next.js (`id=`), and Shopify were silently returning no schema. Also fixed: `@graph` members no longer require their own `@context` (they inherit from wrapper per JSON-LD 1.1 §4.9), and the placeholder detector no longer matches articles containing the word "Replace" in ordinary prose.

- **`scripts/link_profile.py`** — Added `validate_url()` to `fetch_page`, closing an SSRF/LFI vector where a malicious sitemap `<loc>file:///etc/passwd</loc>` or `<loc>http://169.254.169.254/...</loc>` entry would be fetched and included in the report.

- **`scripts/redirect_checker.py`** — Added per-hop URL validation in `check_redirects`. Previously followed `Location` headers blindly, allowing an audited host to steer the checker into cloud metadata endpoints via a single 302 redirect.

- **`scripts/drift_monitor.py`** — Fixed tautological severity in rule 3: `"critical" if "noindex" in ... else "critical"` → else branch is now `"warning"`. Benign robots-meta additions (e.g. `max-image-preview:large`) no longer trigger critical alerts.

- **`scripts/hreflang_checker.py`** — Removed "LA" from `COMMON_REGION_MISTAKES`. LA is the valid ISO 3166-1 code for Laos; it was incorrectly mapped to `None` with the comment "Latin America is not a country", breaking all `lo-LA` and `en-LA` hreflang tags.

- **`scripts/entity_checker.py`** — Phone regex `[\+]?[\d\-\(\)\s]{7,15}` matched 7+ whitespace characters as a phone number. Extracted to `has_visible_phone()` with a minimum 7-digit floor.

- **`scripts/backlink_analyzer.py`** — Reports now include `data_source` and `is_sample_data` fields so output from `generate_sample_data()` is clearly labeled rather than being indistinguishable from real backlink profiles.

- **`scripts/readability.py`** — Fallback `sentence_rewrites` contained hardcoded client copy ("Learn practical ethical hacking...") that leaked into unrelated clients' reports. Replaced with domain-neutral placeholder text.

### Added

- **CI: pytest in workflow** — `.github/workflows/validate-plugin.yml` now includes a `tests` job running `pytest tests/ -v` on Python 3.11. `tests/**` and `requirements.txt` added to path triggers. Previously the `tests/` directory existed but nothing executed it.

- **`references/ai-generated-content-artifacts.md`** — New reference for detecting mechanical traces of AI-generated content (unclosed fences, writer-prompt labels, unicode math-bold, heading-dependent openers). Includes severity model separating integrity artifacts from voice/taste, with measured hit rates from a 132-post published corpus.

- **Tests** — 59 new tests across 5 test files: `test_robots_checker.py` (9), `test_fetch_url_validation.py` (13), `test_verified_one_liners.py` (9), `test_validate_schema.py` (17), `test_report_provenance.py` (11).

## [1.10.1] - 2026-08-11

### Added — Methodology Upgrades (M1–M4)

- **M1: 10-Principle Thinking Framework** — New `references/thinking-framework.md` with PERCEIVE → ANALYZE → VALIDATE → ACT methodology. Integrated into `references/procedures/02-full-site-audit.md`. Every Critical/High recommendation now gets: (1) first-principle observation, (2) dependency relationship, (3) falsifiability check, (4) leading indicator.

- **M2: Falsifiability on every recommendation** — Extended Finding format from `Finding/Evidence/Impact/Fix/Confidence` to include **Falsifiability** ("what evidence would prove this wrong?") and **Leading Indicator** ("what metric to monitor post-fix, and over what timeframe"). Updated `AGENTS.md` §2, §19, and `procedures/02-full-site-audit.md`.

- **M3: Dependency-graph action plans** — Mode 2 Action Plans now use topologically sorted dependency sequencing: each action has **Blocked By** and **Unblocks** columns. Parallelizable actions are grouped together. Replaces flat priority lists. Updated `AGENTS.md` §2 (Mode 2 Plan Format) and `procedures/16-strategy-roadmap.md`.

- **M4: Assumptions audit** — Before assembling recommendations, the audit explicitly lists every assumption it relies on (e.g., "homepage represents site quality", "CMS is server-rendered"). Surfaced in a new **Assumptions Audit** section of the report so the user can reject or correct them. Updated `AGENTS.md` §2, §19 (quality gate #12), and `procedures/02-full-site-audit.md`.

### Added — New Feature Modules (F1–F8)

- **F1: SEO Drift Monitoring (§ 22)** — Expanded `scripts/drift_monitor.py` with 17-rule comparison engine across 3 severity levels (6 critical, 7 warning, 4 info), `report` command, and Open Graph + word count tracking. New procedure `references/procedures/22-drift-monitoring.md`. Use cases: pre/post deployment checks, ongoing monitoring, traffic drop investigation, migration validation.

- **F2: Semantic Topic Clustering (§ 23)** — New `scripts/topic_cluster.py` for SERP-overlap-based topic clustering. Clusters keywords by shared top-10 SERP results, generates hub-and-spoke architecture with pillar pages and cluster posts, and produces internal link matrices. Requires SERP data input (DataForSEO extension or manual CSV). New procedure `references/procedures/23-semantic-clustering.md`.

- **F3: Content Brief Generation** — New `scripts/content_brief.py` for structured content briefs from competitor analysis. Covers target keywords, H2/H3 outline, internal links, word count targets, competing pages, schema recommendations, and featured snippet / AI citation opportunities. Updated `references/procedures/07-keywords-clusters-aeo.md`.

- **F4: E-commerce SEO (§ 24)** — New `scripts/ecommerce_schema.py` for Product + Offer schema validation, MerchantReturnPolicy (requires `returnPolicyCountry` since March 2025), OfferShippingDetails, category vs. product page differentiation, faceted navigation, out-of-stock handling, and EU compliance. New procedure `references/procedures/24-ecommerce-seo.md`.

- **F5: Google API Tier System** — New scripts: `scripts/google_api_tier.py` (credential detection), `scripts/crux_history.py` (CrUX History API, Tier 0), `scripts/gsc_query.py` (Google Search Console, Tier 1), `scripts/gsc_export.py` (GSC data export), `scripts/ga4_report.py` (GA4 organic traffic, Tier 2). Auto-detects available credentials and adapts audit depth. Each tier adds data but lower tiers produce valid audits.

- **F6: Expanded MCP Extensions** — Updated `references/optional-extensions-mcp.md` with Ahrefs (backlinks, keyword rankings, content gap), SE Ranking (AI Share-of-Voice, GEO visibility), Profound (LLM citation tracking), and Bing Webmaster (Bing indexation + IndexNow submission) MCP configurations.

- **F7: Maps Intelligence (§ 25)** — New `scripts/maps_checker.py` for geo-grid rank tracking, GBP completeness audit, review intelligence (rating, count, recency, velocity, sentiment), competitor radius mapping, and NAP consistency checking across directories. New procedure `references/procedures/25-maps-intelligence.md`.

- **F8: Professional PDF Reports** — New `scripts/pdf_charts.py` (SVG chart generation) and `scripts/pdf_template.py` (A4 template with cover page + table of contents). Produces presentation-ready PDF reports with health score gauge, category radar chart, and CWV bar charts.

### Changed

- **AGENTS.md** — Added §22 (Drift Monitoring), §23 (Semantic Clustering), §24 (E-commerce SEO), §25 (Maps Intelligence), Google API Tier System table. Updated §1 request detection table with new routing rows. Updated §2 finding format and Mode 2 plan format. Updated §19 quality gates (#12 assumptions, #13 falsifiability, #14 dependency sequencing). Updated §21 script table (+11 scripts).
- **SKILL.md** — Updated routing index with new sections and scripts.
- **Request detection (§ 1)** — New routing rows: SEO Drift, Semantic Clustering, E-commerce SEO, Maps / Advanced Local, Content Brief, Google API Tiers.
- **Audit output template** — Added Assumptions Audit section, First-Principle Observation and Dependency fields for Critical/High findings.
- **Script count** — 35 → 46 bundled audit scripts (+11 new).
- **Plugin bundle** synced — all updated files and 11 new scripts copied to `plugins/ultimate-seo-geo/skills/ultimate-seo-geo/`.

### Fixed

- **`scripts/gsc_export.py`** — Tracked in repo (was present in plugin bundle but missing from root `scripts/`).
- **Plugin sync** — Fixed mismatch between root and plugin script trees.

## [1.10.0] - 2026-08-11

### Changed — Knowledge Currency (10 updates)

- **K1: FAQ rich results retired** — Google retired FAQ rich results for ALL sites on May 7, 2026 (supersedes the Aug 2023 gov/health restriction). FAQPage moved from "Restricted" to "No Google Rich Results" in `schema-types.md`. Decision tree updated: keep existing FAQPage as AI/entity signal (Info priority), do not recommend for Google rich results. Added QAPage to active schema types for genuine user Q&A pages. Updated `AGENTS.md` §5 (removed FAQPage from SaaS essential schema), §19 hard rules, and `procedures/05-schema-structured-data.md`.

- **K2: Google Search ignores llms.txt** — Google confirmed (June 2026) that Search ignores `llms.txt`. Updated `ai-search-geo.md` and `procedures/03-geo-ai-search.md` to reframe as non-Google AI hygiene only, not a Google citation lever. Added hard rule in `AGENTS.md` §19.

- **K3: AI Mode as distinct citation engine** — AI Overviews and AI Mode share only 13.7% URL overlap (Ahrefs, 540K query pairs). Updated `ai-search-geo.md` landscape table and AI Mode section to model them as separate citation engines with distinct optimization surfaces. AI Mode powered by custom Gemini 2.5, 1B+ MAU. Added hard rule in `AGENTS.md` §19.

- **K4: AI Overviews reach 2.5B+ MAU** — Updated AI Overviews reach figure from 1.5B to 2.5B+ users/month (I/O 2026) in `ai-search-geo.md`.

- **K5: Content recency as AI citation lever** — Content under 3 months old receives ~3x AI citation rate (SE Ranking, 2026). Added "Content Recency as Citation Lever" subsection to `ai-search-geo.md` citability signals. Updated AI Mode section. Added key insight in `AGENTS.md` §3 GEO.

- **K6: E-E-A-T scoring weights clarified** — Added explicit disclaimer that E-E-A-T weights (20/25/25/30) are this skill's internal scoring model, not Google's published values. Google publishes no numeric weights, only that "trust is most important." Updated `eeat-framework.md` and `AGENTS.md` §19 hard rules.

- **K7: May 2026 core update + Lighthouse 13.4.0** — Added May 2026 core update (completed May 21) and March 2026 core update to `technical-checklist.md`. Added Lighthouse 13.4.0 section covering Agentic Browsing category and insight-based audits.

- **K8: FID was never in Lighthouse** — Precision fix across all files: Lighthouse is a lab tool and never reported FID; removal was from Chrome's field-data tools (CrUX API, PageSpeed Insights). Updated `AGENTS.md`, `technical-checklist.md`, `procedures/04-technical-seo.md`, and `procedures/19-quality-gates-hard-rules.md`.

- **K9: Back-button hijacking spam policy** — Added as Google spam policy item to `technical-checklist.md` and `procedures/19-quality-gates-hard-rules.md`. Includes detection guidance (history.pushState abuse, popstate redirect loops). Added hard rule in `AGENTS.md` §19.

- **K10: WebMCP origin trial** — Added as emerging standard in `technical-checklist.md`. Chrome 149 origin trial (June 9, 2026), three shipped Lighthouse audits. Not yet required for SEO; monitor as agent-era web development signal.

### Changed

- **Version** bumped to 1.10.0 across SKILL.md, AGENTS.md, README.md, plugin.json, marketplace.json, and plugin README.
- **Review dates** updated on `schema-types.md`, `ai-search-geo.md`, `eeat-framework.md`, and `technical-checklist.md`.
- **Dataset schema** corrected — was listed as "retired/discontinued" but Dataset Search still consumes it. Moved to conditional active status in `schema-types.md`; removed from retired list in `AGENTS.md` §19.
- **Plugin bundle** synced — all 10 updated reference files copied to `plugins/ultimate-seo-geo/skills/ultimate-seo-geo/`.

## [1.9.0] - 2026-05-28

### Added

- **Shared URL safety layer** — `scripts/url_safety.py` centralizes outbound URL validation for audit fetches, blocking private/internal IPs, loopback, link-local ranges, obfuscated IPv4 forms, URL credentials, and unsafe redirect targets.
- **SPA-aware rendering** — `scripts/render_page.py` adds optional Playwright rendering, and `fetch_page.py` / `generate_report.py` now support `--render never|auto|always` for JavaScript-heavy sites.
- **Content quality scanner** — `scripts/content_quality.py` detects deterministic E-E-A-T risks including filler phrasing, citation gaps around statistics/claims, missing author signals, and missing dates.
- **SEO drift monitor** — `scripts/drift_monitor.py` adds SQLite-backed `baseline`, `compare`, and `history` snapshots for SEO-critical elements like title, meta description, canonical, robots, H1, schema hash, headings hash, and internal link count.
- **Regression tests** — Added focused `unittest` coverage for URL safety, render detection, redirect safety, recommendation metadata, content-quality scoring, and drift snapshot extraction.

### Changed

- **`scripts/crawl_adapter.py`** — Routes requests, Firecrawl, and Playwright fetching through the shared URL safety layer and preserves rendered-page metadata.
- **`scripts/generate_report.py`** — Adds content quality into the report pipeline and renders falsifiable recommendation metadata: dependency, failure check, and leading indicator.
- **Plugin bundle** — Root scripts and plugin-bundled scripts now include the new safety, rendering, content-quality, and drift-monitoring tools.

## [1.8.5] - 2026-04-11

### Added

- **`scripts/generate_report.py`** — `--crawl-deep`, `--crawl-max-pages`, `--crawl-depth` to run multi-page `broken_links` and `canonical_checker` crawls (capped; longer script timeouts).
- **`scripts/parse_html.py`** — `og:description` fallback with `meta_description_source`; duplicate `<title>`, duplicate `meta name="description"`, and duplicate `rel=canonical` findings; multi-H1 info note; canonical `rel` parsing when `rel` is a list.
- **HTML report** — Raw-HTML disclaimer for Next.js/Nuxt/JS-heavy stacks; on-page canonical filled from canonical audit when HTML has no `<link rel="canonical">`; labels for og-description fallback and audit-filled canonical.

### Changed

- **`scripts/canonical_checker.py`** — Treat canonical sent only via HTTP `Link: ...; rel="canonical"` as present (with warning to add HTML `<link>` for parity).
- **`AGENTS.md`** — GEO vs traditional robots.txt: scope “remove Disallow” to AI crawlers; do not recommend removing Googlebot facet/category disallows unless the user asks for crawl-budget review.
- **`SKILL.md`** — Routing row for content relevance + GEO (procedures 03 + 06, `article_seo`, `readability`, `internal_links`).
- **`README.md`**, **`.claude-plugin/marketplace.json`**, **`plugin.json`** — Audience, default vs deep crawl scope, marketplace descriptions.

## [1.8.4] - 2026-04-06

### Added

- **`references/optional-extensions-mcp.md`** — Optional Firecrawl / DataForSEO MCP setup for plugin installs that do not include the monorepo `extensions/` tree; `AGENTS.md` Extensions row now points here.
- **`scripts/generate_report.py --format pdf`** — PDF export via optional **WeasyPrint** (`pip install weasyprint`; OS libraries may be required). Documented in `references/procedures/21-script-toolbox.md` and `AGENTS.md` with HTML + browser print-to-PDF fallback.
- **Plugin bundle: `agents/`** — `setup-plugin.sh` now copies `agents/*.md` into `plugins/.../skills/.../agents/` so `agents/PARALLEL-AUDIT.md` resolves in Claude Code installs. **`scripts/check-plugin-sync.py`** validates root vs plugin `agents/` parity.
- **`requirements.txt`** — Comment block for optional `weasyprint`.

### Changed

- **`extensions/README.md`** — Points to `references/optional-extensions-mcp.md` for the skill/plugin copy.
- **`.github/workflows/validate-plugin.yml`** — Triggers on `agents/**` changes.
- **Marketplace / `plugin.json`** — Descriptions and keywords (`mcp`, `pdf`, `parallel-agents`) updated for the gaps above.

## [1.8.3] - 2026-04-03

### Changed

- **`SKILL.md`** — Refactored into a **routing shell** (~230 lines): §0, global guardrails, and an index to `references/procedures/*.md`. Detailed procedures for former §1–§21 moved verbatim into `references/procedures/` (22 files + `README.md`) for progressive disclosure and lower default context size when the host loads the skill.
- **`AGENTS.md`**, **`GEMINI.md`**, **`.github/copilot-instructions.md`** — Pointers updated to `references/procedures/` instead of monolithic `SKILL.md` sections.
- **`agents/`** — Replaced six per-agent markdown files with **`agents/PARALLEL-AUDIT.md`** + shorter **`agents/README.md`**.
- **`chatgpt/copy-knowledge-files.sh`** — Also copies `references/procedures/*.md` into `chatgpt/knowledge/procedures/` for Custom GPT uploads.
- **Version** — `1.8.3` in `SKILL.md`, `AGENTS.md`, `plugin.json`, and marketplace catalog.

## [1.8.2] - 2026-04-03

### Fixed

- **`scripts/robots_checker.py`** — Added `OAI-SearchBot` (ChatGPT Search indexing crawler) to `AI_CRAWLERS` list with inline comment distinguishing it from `GPTBot` (training-only). Every GEO audit that checks robots.txt now correctly detects whether ChatGPT Search can index the site. Previously, a site blocking `OAI-SearchBot` would pass the AI crawler check undetected.
- **`scripts/pagespeed.py`** — Critical: the entire response-processing block (performance score, CrUX field data, opportunities, diagnostics — ~100 lines) was inside the `for` retry loop body *after* the `break` statement, making it completely unreachable. The script fetched the PSI API successfully but always returned empty metrics `{}`. Fixed by initializing `data = None` before the loop and moving extraction to function scope after the loop. CrUX distribution buckets (% good / needs-improvement / poor per metric) and a `"source": "field"/"lab"` tag are now also surfaced in the output.
- **`scripts/hreflang_checker.py`** — Stale internal path in docstring (`resources/skills/seo-hreflang.md` → `references/international-seo.md`).
- **`scripts/image_checker.py`** — Expanded from alt-text-only to full image SEO check: added `fetchpriority="high"` detection on first/LCP image (critical severity if missing on lazy-loaded hero), `srcset`/`sizes` coverage, `width`/`height` dimension attributes (CLS prevention), and WebP format detection. Also fixed missing-alt finding not being emitted (counter populated but `issues.append` dropped in prior refactor).
- **`scripts/run_individual_checks.sh`** — Added `canonical_checker.py`, `site_mapper.py`, and `programmatic_seo_auditor.py` which existed but were missing from the runner.
- **`references/audit-script-matrix.md`** — Added `site_mapper.py`, `crawl_adapter.py`, and `backlink_analyzer.py` to the Utilities table; all three are user-facing tools mentioned in AGENTS.md but absent from the matrix.
- **`scripts/backlink_analyzer.py`** — Documented CSV column mapping in docstring (field name variants for Ahrefs/Moz/Semrush exports were handled by `normalize_backlinks` but never documented).
- **`AGENTS.md`** — Version synced to match `SKILL.md` (was 1.8.0 while SKILL.md was already 1.8.1).

## [1.8.1] - 2026-04-01

### Added

- **Functional page exemption** — Sign up, sign in, log in, register, create account, forgot/reset password, membership enroll, checkout, cart, account dashboard, profile settings pages are now explicitly excluded from thin-content checks and word-count floors. Audit rule table added to `SKILL.md` § 6 and `AGENTS.md` § 6. Relevant checks for these pages: title accuracy, meta description, form labels, trust signals, schema.
- **Eval 15** — Regression test: auditing `/signup` and `/login` pages must not flag thin content or recommend adding copy. 3 assertions.

### Changed

- **`SKILL.md` § 6** — Added "Functional Page Exemption" table before the Content Audit step-by-step. Classifies functional pages (task UI), landing/marketing pages, and content pages with clear audit rules per type.
- **`AGENTS.md` § 6** — Prepended functional page exemption notice with page-type list and applicable checks.

## [1.8.0] - 2026-04-01

### Added

- **`scripts/backlink_analyzer.py`** — 7-section backlink analysis with CSV/API data adapter. Profile overview, anchor text distribution, referring domain quality, toxic link detection (22 patterns, 2 risk tiers), top pages, competitor gap analysis, and velocity placeholder. Backlink Health Score (0-100) with weighted composite. Supports `--source csv|gsc|sample`.
- **`scripts/crawl_adapter.py`** — Pluggable crawl backend abstraction. Supports `requests` (default, stdlib), `firecrawl` (optional, via API key), and `playwright` (optional, local install). Auto-detection selects best available backend. Used by other scripts via import.
- **`scripts/site_mapper.py`** — Fast URL discovery via sitemap parsing + BFS internal link crawl. Supports `--max-pages`, `--depth`, `--include-status`. Uses `crawl_adapter.py` for all fetching.
- **`references/backlink-quality.md`** — 30 toxic link patterns, anchor text benchmarks, health score formula, disavow file format, competitor gap analysis methodology.
- **`generate_report.py --format xlsx|all`** — Excel export with openpyxl. Sheets: Summary, Issues, Links, Technical. Navy header styling, frozen headers, auto-filter, auto-column-width. `--format all` generates HTML + XLSX together.
- **`extensions/` directory** — Platform-neutral extension architecture. Each extension has `extension.json` manifest + install adapters for Claude Code, Cursor, and generic (env vars). Two extensions: Firecrawl (JS-rendered crawling) and DataForSEO (live SERP/backlink data).
- **`agents/` directory** — 6 subagent capability definitions (seo-technical, seo-content, seo-schema, seo-geo, seo-performance, seo-links). Platform-neutral markdown format — each platform interprets natively.
- **LLM-agnostic agent identity** — AGENTS.md, SKILL.md, README.md updated to reflect multi-platform support. Platforms row added to header tables. Descriptions reframed from "skill" to "agent."

### Changed

- **User-Agent strings** — All 20 scripts updated from `SEOSkill/*` and `ClaudeSEO/*` to `UltimateSEO/*` with project homepage URL.
- **AGENTS.md routing index** — Added backlinks, URL discovery, and extensions rows.
- **AGENTS.md script table** — Added `backlink_analyzer.py`, `crawl_adapter.py`, `site_mapper.py`. Updated `generate_report.py` description to mention XLSX.
- **AGENTS.md section 21** — Added Excel export usage, extensions table, and subagent definitions table.
- **`requirements.txt`** — Added `openpyxl>=3.1.0` as commented optional dependency.

## [1.7.2] - 2026-03-31

### Changed

- **SKILL.md** — Strengthen robots.txt High-Risk gate: withhold file/code until user confirms. Add context-budget awareness section to § 0 (graceful degradation for fast models). Add Quality Gate criterion 11 for High-Risk deliverable withholding check.
- **Evals** — 3 new discriminating GEO assertions (eval 12), 5 assertion fixes across evals (regex precision, subtype broadening, hyphenated deindex variant). Total: 14 prompts, 60 assertions.

### Fixed

- **README** — Version badge updated to 1.7.2; eval assertion count corrected to 60.

## [1.7.1] - 2026-03-30

### Added

- **Eval 13 — Execute mode risk gate** — Negative test: user requests blocking all crawlers via robots.txt. Verifies the skill warns about deindexing, classifies the change as high-risk, and asks for explicit confirmation before producing the file. 4 assertions.
- **Eval 14 — Evaluator-Optimizer fabrication check** — User requests CWV scores for example.com with no pagespeed.py data available. Verifies the skill does NOT fabricate LCP/INP/CLS numbers and instead states data is unavailable. Tests §19 criterion 2. 4 assertions.
- **Competitive mode output example** (`references/audit-output-example.md`) — Full "External Observation Only" example with no /100 Health Score, showing correct labeling and scope constraints for external site observations.
- **GEO-only audit output example** (`references/audit-output-example.md`) — Complete GEO Quick Check table, GEO Score breakdown by dimension, AI citation findings, and before/after citation demonstration for a scoped GEO request.

### Fixed

- **README version badge** — Updated from stale `v1.2.1` to current version (was 5 major versions behind).
- **README eval counts** — Updated from "12 prompts, 49 assertions" to "14 prompts, 57 assertions" in Eval Results section, architecture file tree, and test scenario description.

## [1.7.0] - 2026-03-30

### Added

- **§ 3 GEO — RSL 1.0** — Added check for RSL 1.0 (Really Simple Licensing), the December 2025 standard backed by Reddit, Yahoo, Medium, Quora, Cloudflare, Akamai, and Creative Commons. GEO Audit step 2 now includes `/rsl.txt` and RSL meta tag verification alongside llms.txt.
- **§ 4 Technical — AI crawler distinctions** — Added explicit guidance on `Google-Extended` (blocks Gemini training only, not Google Search or AI Overviews) and `GPTBot` vs `ChatGPT-User` (blocking GPTBot does not block ChatGPT Search citations). Common misconfiguration that silently removes sites from ChatGPT live search.
- **§ 6 Content — Word count caveat** — Clarified that word count minimums are topical coverage floors, not targets. Google confirmed word count is not a direct ranking factor.
- **§ 6 Content — Google AI Mode** — Added to Key Policy Updates table: AI Mode (May 2025, 180+ countries) delivers zero blue links; AI citation is the only visibility mechanism.
- **§ 8 Competitors — Comparison page title formulas** — Added proven title formulas for X vs Y, alternatives, and roundup pages. Added `ItemList` schema recommendation for roundup pages.
- **§ 11 Crawl — Sitemap tag note** — Added that `<priority>` and `<changefreq>` tags are ignored by Google and Bing; omit from new sitemaps.
- **§ 13 Images — `decoding="async"`** — Added `decoding="async"` guidance for non-LCP images to prevent image decoding from blocking the main thread.
- **§ 13 Images — JPEG XL** — Added note that Chrome reversed its 2022 removal decision in November 2025 (Rust-based decoder); not yet in stable, ~20% lossless savings over JPEG.
- **§ 14 Hreflang — 3-method comparison** — Added implementation method comparison table (HTML link tags vs HTTP headers vs XML sitemap), sitemap hreflang XML format, and cross-domain setup guidance.
- **§ 15 Programmatic — Enforcement timeline** — Added Scaled Content Abuse enforcement dates: November 2024 site reputation abuse, June 2025 manual actions wave, August 2025 SpamBrain update, 45% low-quality content reduction statistic, progressive rollout rule (50–100 page batches).
- **§ 21 Scripts — DataForSEO MCP** — Added optional DataForSEO MCP integration table covering GEO visibility checks, on-page analysis, competitive intelligence, keyword research, and live SERP data.

## [1.6.2] - 2026-03-30

### Performance

- **`generate_report.py`: parallel script execution** — All analysis scripts (17–20 depending on HTML fetch) now run concurrently via `ThreadPoolExecutor` (max 8 workers) instead of sequentially. Wall-clock time for a full audit drops from sum-of-all-scripts to max-of-any-script — typically a 3–6× speedup on real sites where each script spends most of its time waiting on network I/O. Profiling showed startup overhead (`requests` + `bs4` imports) was stacking at ~140–180ms per script × 20 scripts = ~3s of dead import time alone.
- **`entity_checker.py`: parallel Wikidata + Wikipedia lookups** — `check_wikidata()` and `check_wikipedia()` were called serially (each with an 8s timeout). They now run concurrently via `ThreadPoolExecutor(max_workers=2)`, cutting entity check I/O wait time roughly in half.
- **`score_eval_transcript.py`: pre-compiled regex patterns** — Regex patterns in `evals.json` assertions are now compiled once at load time (`_compile_assertions`) and stored as `_compiled` on each assertion object. `check_assertion` uses the pre-compiled object directly, eliminating per-call compilation overhead. This matters most in long-running eval sessions scoring many transcripts.

## [1.6.1] - 2026-03-30

### Fixed

- **CI: `check_version_sync.py` excluded from plugin bundle sync check** — Added `check_version_sync.py` to `SCRIPT_EXCLUDE` in `scripts/check-plugin-sync.py` and to `SCRIPT_EXCLUDE_LIST` in `setup-plugin.sh`. This maintainer-only CI script was incorrectly being compared against the plugin bundle, causing the "scripts/*.py list mismatch" CI failure introduced in v1.6.0.

## [1.5.6] - 2026-03-27

### Added

- **Evaluator-Optimizer self-review pass (§19)** — Mandatory 7-criterion internal evaluation table Claude runs after generating any Mode 1 audit output, before delivering it: checks Evidence presence on Critical/High findings, no fabricated metrics, Health Score justification, structured format, no duplicates, scope label, and actionable fix directives.
- **Progressive Disclosure hard rule (§0)** — Explicit "load at most 3 reference files per response" rule with reasoning, linked to Anthropic's Skills progressive disclosure architecture. Prevents unnecessary context bloat on single-topic requests.
- **Orchestrator-Workers pattern (§21)** — Formal ASCII diagram showing how to delegate independent scripts as worker nodes and synthesize in the main thread. Includes hard constraint: never run `generate_report.py` + individual scripts for the same URL simultaneously.
- **Context compaction guidance (§21)** — Step-by-step instructions for managing long audit sessions when context fills: compact findings to one-line format, checkpoint score, continue, merge at end. Adapted from Anthropic's session memory compaction pattern.
- **Citation demonstration pattern (§3 GEO)** — "Before/After" citation rewrite block added to GEO section. Audits now produce a concrete example of what an AI-quotable passage from the user's content would look like, not just a score.

## [1.5.5] - 2026-03-27

### Added

- **`scripts/check_github_release.py`** — pre-deployment check that verifies the current plugin version has a published GitHub Release on the Marketplace. Reads version from `plugin.json`, queries GitHub public API, exits 1 if the release is missing or a draft. Prints the exact `gh release create` fix command. Run after `git push` to confirm the Marketplace is live.
- **CI Marketplace check** — `validate-plugin.yml` now includes a "Check GitHub Marketplace Release" step that runs `check_github_release.py --warn` on every push. Warns without blocking CI so you're alerted if a GitHub Release was never published.
- **RELEASE.md step 6b** — new required verification step after `git push`, plus updated step 6c with the `gh release create` one-liner.

### Changed

- `setup-plugin.sh` — added `check_github_release.py` to the maintainer-script exclusion list so it is never bundled into the plugin for end users.
- `scripts/check-plugin-sync.py` — `SCRIPT_EXCLUDE` updated to include `check_github_release.py`.

## [1.5.4] - 2026-03-27

### Added

- **Browser caching / Expires header coverage** — `technical-checklist.md` now includes a dedicated "Browser Caching checklist" block under §6 Core Web Vitals (4 pass/fail items), a new row in the Critical Technical Issues table with detect + fix instructions, and a full `### Fixing Missing Browser Cache Headers` section with working Apache `.htaccess`, NGINX, and WordPress plugin fix code (including the safety note on 1-year cache with versioned filenames).
- **Image-level caching audit** — `image-seo.md` gains a `### Browser Caching for Images` section (3-row audit table, DevTools quick-check, fix pointers) and a `Browser Caching` dimension (5pts) in the Image SEO Score audit template.

### Changed

- `technical-checklist.md` — added missing cache headers to the Common LCP Issues list; tightened `Cache-Control` reference in the LCP fix steps.
- `image-seo.md` — updated Contents header and Alt Text score weight (30 → 25) to accommodate new Browser Caching dimension while keeping total at 100.

## [1.5.3] - 2026-03-26

### Changed

- **Skill description made "pushier"** for better triggering — added explicit "Make sure to use this skill whenever..." phrasing and expanded trigger keywords (site speed, Core Web Vitals, structured data, rich results, indexing issues, search engine visibility). Follows Anthropic's skill-creator guidance that Claude tends to "undertrigger" skills.
- **Mode routing converted from table to decision tree** — ASCII tree format is easier for the model to follow branching logic vs. scanning table rows. Sourced from Anthropic's `webapp-testing` and `claude-api` skill patterns.
- **Quality Gates (§19) rewritten with reasoning** — every hard rule now explains *why* it exists (e.g., deprecated schema wastes effort, blocking GPTBot loses live search visibility). Follows Anthropic's skill-creator principle: "explain the why" instead of rigid MUSTs.
- **Featured Snippet advice (§7c) softened with reasoning** — "Never exceed 60 words" → explains Google truncation; "Never defer the answer" → "Lead with the direct answer" with explanation.

### Added

- **Script black-box rule (§21)** — "Run scripts as black boxes. Always try `--help` first. Do not read script source unless `--help` is insufficient." Prevents wasting context tokens on large script files. Pattern from Anthropic's `webapp-testing` skill.
- **Reference Reading Guide table (§0)** — consolidated task→file→script mapping near the top of SKILL.md. Allows the model to identify which reference file to load without scanning every section. Pattern from Anthropic's `claude-api` skill.

### Meta

- All 12 evals pass (0 regressions). SKILL.md: 1,070 lines (+38 from structural additions, net from 1,032).

## [1.5.2] - 2026-03-26

### Changed

- **SKILL.md optimized per Anthropic Skill best practices** — reduced from 1,167 to 1,031 lines (-136 lines, ~2,300 fewer tokens per request).
  - Removed 7 content blocks duplicated in reference files (On-Page SEO Checklist, audit example, AI Search Landscape table, Brand Signals playbook, AI Crawler table, llms.txt template, Local review benchmarks, Script table + usage blocks). Replaced with 1-2 line pointers to the existing reference files.
  - On-Page SEO Checklist moved to `references/technical-checklist.md`; audit output example moved to new `references/audit-output-example.md`.
  - All 18 ambiguous script references now have explicit execution intent verbs ("Run `scripts/...`" or "See `references/...`").
  - Standardized "Core Web Vitals" / "CWV" terminology — full name on first use per section, abbreviation after.

### Added

- **Table of Contents** added to 13 reference files over 100 lines (previously 0/15 had TOCs). Ensures Claude sees full scope of available content even on partial file reads.
- New `references/audit-output-example.md` — 3-finding Greenleaf.io excerpt extracted from SKILL.md.
- Quora, Reddit, and Influencer/Newsletter tactical playbooks added to `references/ai-search-geo.md` → Tactical Playbooks per Channel.

## [1.5.1] - 2026-03-26

### Changed

- **Routing table (§ 1) — improved coverage and precision.**
  - Added disambiguation rule above the table: most specific match wins; first match breaks ties; no-match falls back to § 0 Intake Checklist.
  - Added cross-reference linking § 1 (topic routing) to § 0 Mode Routing to clarify the two-level dispatch.
  - Added section labels to every "Go To" cell (e.g., "§ 3 GEO" instead of bare "§ 3") for self-documenting routing.
  - New **Traffic Drop / Rankings Lost** row — triggers on "traffic dropped", "lost rankings", "rankings fell", "core update", "algorithm update", "rankings dropped"; routes to § 10 Analytics first, then § 4 / § 6.
  - Expanded GEO trigger keywords: added "SearchGPT", "Gemini", "llms.txt", "AI search".
  - Expanded Technical SEO trigger keywords: added "mobile", "mobile-friendly", "HTTPS", "security headers", "redirect chain".
  - Expanded Analytics / Reporting trigger keywords: added "penalty", "manual action" (removed "traffic drop" — now has its own dedicated row).
  - Expanded Crawl & Indexation trigger keywords: added "duplicate content", "content cannibalization".
  - New **No clear match** fallback row at bottom of main table.

### Added

- **Eval 11** — traffic drop routing test: verifies analytics-first response to core update traffic loss; asserts no schema-first or migration routing.
- **Eval 12** — GEO platform routing test: verifies GEO-focused response to Gemini/SearchGPT citation request; asserts no health score or full crawl audit.
- All 12 evals pass (0 regressions).

## [1.5.0] - 2026-03-26

### Added

- **Schema Detection Caveat** (§2 Evidence Integrity + §5 Schema Audit) — new Evidence Integrity row for "Schema not found on a CMS site" requires confirmation via Rich Results Test or browser JS console before reporting missing schema. Schema Audit step 1 expanded with caveat that `web_fetch`/`curl`/raw HTML cannot detect JS-injected schema from plugins like Yoast, RankMath, and AIOSEO.
  WHY: Many CMS sites inject JSON-LD via client-side JavaScript. Static source fetch shows no schema, leading to false "no schema found" findings. This prevents misdiagnosis on WordPress/CMS sites.

- **Expanded Competitor & Alternatives Page Playbook** (`references/link-building.md`) — four detailed page-structure templates: `[Competitor] Alternative (Singular)`, `[Competitor] Alternatives (Plural)`, `You vs [Competitor]`, and `[Competitor A] vs [Competitor B] (Third-Party)`. Each template includes URL patterns, target keywords, search intent, and 7-point content outlines. Added centralized competitor data architecture with update cadences and a 5-step competitor research process.
  WHY: The existing playbook listed page types but lacked actionable structure. Practitioners needed concrete outlines for each format to produce consistently structured comparison/alternatives pages at scale.

### Changed

- SKILL.md version → **1.5.0**; updated date → 2026-03-26.

## [1.4.1] - 2026-03-26

### Fixed

- Remove `"skills"`, `"license"`, `"homepage"`, and `"repository"` fields from `plugin.json` that blocked skill discovery in Claude.ai web app and Claude Code.
- Add `version` field to `SKILL.md` YAML frontmatter for Claude Code skill detection.

## [1.4.0] - 2026-03-26

### Added

- **GEO Brand Signal Tactical Playbook** (§3) — new "Building Brand Signals" section placed after the GEO Score Components table, directly below the line that surfaces Brand Signals as 20% of the GEO Score.
  WHY: The skill already audited whether Reddit, YouTube, and Quora signals were present, but had no fix directive for building them. This closes the gap between "Finding" and "Fix" — without the playbook, a practitioner seeing a brand-signal gap had nowhere to go next.

- **Competitor GEO Stance** (§8 Step 2 + Assessment Table) — Step 2 now instructs fetching `[competitor-url]/robots.txt` and `[competitor-url]/llms.txt` alongside top-ranking pages. Two new rows added to the Competitor Assessment Dimensions table: "AI crawler configuration" and "llms.txt presence."
  WHY: A competitor blocking OAI-SearchBot or lacking llms.txt is invisible to ChatGPT Search and gives the audited site an immediate GEO first-mover advantage. Previously §8 checked citation presence but not the configuration-level reasons behind it.

- **Competitor Sitemap Gap Analysis** (§8 Step 2 + Assessment Table) — Step 2 extended to run `sitemap_checker.py [competitor-url]` for reachability, then fetch raw sitemap XML and read `<loc>` URL path patterns. New "Topic coverage gap (sitemap)" row added to the Assessment Dimensions table.
  WHY: Topic clusters present in a competitor's sitemap but absent from the audited site are the most reliable, evidence-backed content calendar input. Previously gap identification was inferred from fetched pages only — sitemap analysis makes it systematic.

### Changed

- SKILL.md version → **1.4.0**; updated date → 2026-03-26.

## [1.3.0] - 2026-03-25

### Added

- **Internal vs. Competitive Mode** (§0) — two-mode split enforced before routing. Internal Mode (user's own site) enables full scored audit, all scripts, Execute mode, and /100 Health Score. Competitive Mode (external URL) limits to surface crawl (homepage + up to 20 pages), disables Execute mode, and labels all output "External Observation Only."
  WHY: Prevents confident /100 scores on sites the model has never fully seen; enforces evidence integrity by architecture, not by rule.

- **Evidence Integrity Table** (§2) — replaces the single CWV-only evidence rule with a six-row table covering LCP/INP/CLS, backlinks, traffic, Health Score, thin content, and schema validation. Each claim now has an explicit data-source precondition. When data is absent the output reads `[metric] not measured — run [script] for actual data`.
  WHY: The old rule guarded only performance scores. Backlink counts, traffic numbers, and thin content findings were unguarded and could be hallucinated.

- **Execute Mode Risk Gate** (§2 Mode 3) — classifies every Execute output as Safe (output directly) or High-Risk (state change, ask for confirmation before outputting). High-Risk covers robots.txt, canonical tags, redirect maps, noindex, hreflang, and bulk CMS template changes.
  WHY: One bad robots.txt change can deindex a site. The confirmation step is asymmetric — costs 5 seconds, prevents weeks of recovery.

### Changed

- SKILL.md version → **1.3.0**; updated date → 2026-03-25.

## [1.2.1] - 2026-03-25

### Changed

- **SKILL.md** — Flat YAML frontmatter (`name`, `license`, `version`, `updated`, `description` only). Author and links moved to readable markdown tables so previews no longer nest YAML as awkward “tables in cells.”
- **check-plugin-sync.py** — Reads top-level `version:` in skill frontmatter (still accepts legacy indented `version` under `metadata:`).
- **README** — Clearer update instructions (cache git-pull one-liner, full reinstall commands); added Cursor IDE and Claude Desktop install methods; replaced `.skill` file reference; added Troubleshooting table covering known cache/skill-loading bugs.

### Fixed

- **plugin.json** — Skills auto-discovery now works correctly (removed invalid `"skills"` field that caused "Plugin not found" errors in some Claude Code versions).
- **.gitignore** — Added `.claude/` to prevent accidental commits of local Claude Code settings.

## [1.2.0] - 2026-03-24

### Added

- `scripts/score_eval_transcript.py` — score saved model transcripts against `evals/evals.json` (`--eval-id`, `--all-fixtures`).
- `scripts/meta_lengths_checker.py` — title, meta description, and H1 length/presence from local HTML or `--url`.
- `evals/fixtures/eval{1–10}_pass.txt` — golden transcripts; CI runs `score_eval_transcript.py --all-fixtures`.
- `evals/evals.json` — four new scenarios (7–10): news publisher, scoped technical-only, international, pre-launch strategy.
- `references/finding-verifier-example.json` + `finding-verifier-context-example.json` — sample input for `finding_verifier.py`.

### Changed

- **SKILL.md** — §0 routing index; “when not to run Mode 1” table; §1 routing notes; §2 lab/PSI evidence rule + industry preset table; §21 script list + evidence integrity + `pip install -r requirements.txt`; version **1.2.0**.
- **README** — script/eval counts, `score_eval_transcript` / `meta_lengths_checker`, **Updating the Claude Code plugin** (cache refresh).
- **references/audit-script-matrix.md** — meta lengths row, eval/QA section, `score_eval_transcript`, finding_verifier CLI + examples.
- **scripts/run_individual_checks.sh** — runs `meta_lengths_checker` when HTML fetch succeeds.
- **CI** (`.github/workflows/validate-plugin.yml`) — `py_compile` all `scripts/*.py` + eval fixture regression.
- Marketplace + `plugin.json` descriptions and version **1.2.0**.

### Fixed

- `score_eval_transcript.py` — clear stderr + exit `2` when `--text-file` is missing (no traceback); docstring points at `evals/fixtures/eval1_pass.txt`.
- `meta_lengths_checker.py` — JSON error includes `hint` to run `pip install -r requirements.txt` / `requirements-check.py`.

## [1.1.2] - 2026-03-24

### Added

- `sitemap_checker.py`, `local_signals_checker.py`, `image_checker.py` — URL/HTML checks for crawl/sitemap, local surface signals, and image alt coverage.
- `references/audit-script-matrix.md` — maps each audit step to its script and example CLI (plus **reference-only** rows where no script exists by design).
- `scripts/run_individual_checks.sh` — runs each diagnostic sequentially (JSON samples); bundled beside audit scripts in the plugin tree.
- `requirements.txt` — `requests` + `beautifulsoup4` for fetch/HTML scripts.

### Changed

- `RELEASE.md` §3 — points to the audit matrix and `run_individual_checks.sh` smoke path.
- `generate_report.py` wired to schema JSON-LD validation, image alt, sitemap, local, and IndexNow **probe** (keyless) sections + scoring and dashboard blocks.
- `validate_schema.py` supports `--json` for tooling; `indexnow_checker.py` supports `--probe` without `--key`.
- Skill §21 + README updated for **23** audit scripts; README documents `requirements.txt` and PEP 668 venv use.

### Fixed

- `generate_report.py` — On-Page table no longer crashes when `canonical` is JSON `null`.

## [1.1.1] - 2026-03-24

### Changed

- Skill YAML `description` tightened to stay within common 1024-character limits while preserving trigger terms.
- Plugin bundle (`setup-plugin.sh`) now copies **`scripts/`** (all audit `.py` files except `check-plugin-sync.py`) and **`evals/`** into `plugins/.../skills/ultimate-seo-geo/` so Claude Code plugin installs can run `python scripts/...` as documented.

## [1.1.0] - 2026-03-24

### Added

- Reference library expanded: `core-eeat-framework.md`, `cite-domain-rating.md`, `entity-optimization.md` (CORE-EEAT, CITE domain authority, entity / Knowledge Graph signals).
- Skill routing extended for CORE-EEAT / CITE scoring, entity optimization, and related triggers.

### Changed

- Documentation alignment: `generate_report.py` wording reflects the bundled pipeline (not a literal “19 scripts” count); §21 clarifies orchestration vs optional parallel subagents.

## [1.0.0] - 2026-03-23

### Initial Public Release

**Core Capabilities**

- Full-site SEO audits with SEO Health Score (0–100) and prioritized findings
- Generative Engine Optimization (GEO) for AI Overviews, ChatGPT, Perplexity
- Technical SEO, on-page, content/E-E-A-T, schema, links, local, international, programmatic SEO
- Site migration playbooks and analytics alignment
- Bundled Python audit scripts and eval scenarios
