> **Progressive disclosure:** Load this file only when the current task maps to this section (see `SKILL.md` §0). Do not load all procedure files for narrow tasks.

## 10. Analytics & Reporting

### Setup — Step by Step

1. **Confirm GA4** — `gtag.js` in page source. Missing → install and configure organic reporting.
2. **Confirm Search Console verified** — If not → verify and submit sitemap.
3. **Confirm rank tracking** — Weekly position tracking for primary keywords (mobile + desktop separately).
4. **Run PageSpeed Insights** on homepage + 2 key pages.

### Minimum Stack

| Tool | Purpose |
|---|---|
| **Google Search Console** | Indexation, Performance, Core Web Vitals (field data) |
| **GA4** | Organic sessions, engagement, conversions |
| **PageSpeed Insights** | Core Web Vitals field + lab data |
| **Rank tracker** | Weekly position tracking |

### Traffic Drop Diagnostic

1. **GSC impressions dropped** → Ranking issue. Check algorithm update calendar. Identify pages + dates.
2. **Impressions stable, clicks fell** → SERP feature change (AI Overview absorbing clicks). Optimize for AI citation (§ 3) and featured snippet (§ 7c).
3. **Segment by page type** → Isolate which category is affected.

### Search Console Opportunities (Tier 1)

Run `python scripts/gsc_insights.py sc-domain:example.com --all --json` before advising on titles, refreshes or cannibalisation. It reads query x page data for the last 28 days and reports:

| Analysis | Rule | Default action |
|---|---|---|
| Striking distance | Average position 8–15, ≥200 impressions (`--min-impressions` for small sites) | Put the query's words in the title, H1 and opening paragraph; add one internal link with the query as anchor |
| Low CTR | Position ≤10, ≥100 impressions, CTR below **half this property's own median CTR** at that rounded position | Rewrite title and meta description, unless a SERP feature sits above the result |
| Cannibalisation | Query with ≥50 impressions where a second URL holds ≥10% of them (fragment URLs merged first) | Pick the winner; merge with a 301 (high-risk, confirm first) or re-target the other page |
| Decay | Clicks down ≥20% in the latest window **and** down in the one before, ≥30 clicks; tagged seasonal when the same windows fell last year | Refresh non-seasonal pages: find the lost queries, compare with the pages now outranking them |
| Serve map | `--serve-map targets.csv` (query,url) vs the page with the most impressions | Strengthen the intended page, or update the map |
| Topic spikes | Queries at 20+ impressions and 5× the previous window, grouped by shared terms; each topic is **machine-suspect** (80%+ already machine, or fewer clicks than a human floor allows), **real interest** (clicks doubled, reached 10, and reached the floor expectation) or **unclear** | Machine-suspect: read trends on the human basis, decide whether the topic belongs. Real interest: answer the rising queries on the page that already ranks |
| Human basis | Blended vs human-only impressions, CTR and position, now and vs the previous window; the queries set aside, why, and the pages mostly shown to them | Quote trends on the human basis; decide whether pages shown mostly to machines belong on the site |
| Change points | `--change-points`: dates in the last 120 days where daily clicks or impressions moved to a new level: a shift of 5+ noise units and 10%+, 14+ days on each side, and a real jump at the date (a slow ramp is a trend, not a step) | A clicks drop: read `known_events` first (a Google-logged measurement change = reporting artefact), then check what shipped the week before (releases, redirects, robots.txt, a holiday) and compare page clicks either side |
| Branded split | `--branded`: branded vs non-branded clicks and impressions from Google's own `brandedClassification`, now and vs the previous window, with the unclassified rest. Data from 2026-02-21, top-level properties with enough volume only; otherwise "not measured" | A non-branded fall of 20%+ (from 50+ clicks) is a finding: run decay and striking distance on the non-branded queries before changing pages |

**Windows end on the last settled day.** Search Console finishes each day's data two to four days late, and a final-data request returns nothing for an unfinished day, so a window ending on one reads low with no error. Both `gsc_insights.py` and `gsc_query.py` read that day from the API (`metadata.firstIncompleteDate`) and end there unless `--end-date` says otherwise; the output's `settled` names it, and `warnings` carries `PARTIAL_DAYS` when `--end-date` reaches past it or `SETTLED_UNKNOWN` when it could not be read (then the window ends 3 days ago).

**Quote totals, not summed rows.** Query rows never carry every click: Search Console drops anonymised queries, and row caps cut the tail. Both scripts read the window's totals with the same filter and report `coverage`: the share of clicks and impressions the rows carry. Quote site figures from `coverage.totals.by_property` (`gsc_insights.py`) or `totals` (`gsc_query.py`). Below 90% the output says so in `limits`. The by-page total is the denominator for the row shares; its impressions run higher than the by-property total because it counts every URL shown in one result.

Every figure comes from the API. The CTR benchmark is the property's own; a position bucket with fewer than 5 qualifying rows reads "cannot compute", never an industry number. Upside estimates name the bucket they came from. Output lists its limits (anonymised queries, row caps). Without credentials, `--replay rows.json` analyses rows saved earlier with `--save-rows`.

**Topic spikes see what one query cannot.** A bot or scraper fleet spreads over dozens of queries, each below the per-query evidence threshold. Grouped, they fail it. With `--topic-spikes` or `--human-basis`, the queries of a machine-suspect topic are set aside too (reason `spike_topic`). On a B2B SaaS client (Aug 18–31 vs Sep 2–15 2026), the ad-fraud topic was 36 queries growing 1,836 → 1,052,907 impressions with 1 click. A news topic ('astra / claude fable', 0 → 13,089 impressions, 268 clicks) was real interest that no report had named. Both come with the pages Google showed.

**Machine queries are set aside before any analysis.** Search Console has no user agent, so rank trackers, scrapers and agents show up as queries. A query is **machine** when its text is machine-shaped (search operators, URLs, quoted-phrase templates such as `"roku" data governance strategy`, scraper syntax) or when its clicks are impossible for people: on positions 1–20 with 500+ impressions, fewer clicks than a floor CTR of 0.2% (positions 1–3), 0.1% (4–10) or 0.05% (11–20) allows at Poisson P < 1e-6. The floor sits well below AI Overview citation CTRs. A query of 12+ words is **agent-like**. Both are left out of striking distance, low CTR and cannibalisation, so no title rewrite is proposed for a query no person typed; `--include-machine` keeps them. The site's own CTR curve cannot find this contamination when it dominates the site (one client's median CTR was 0% at every position), which is why the floor is fixed. Quote site-level trends from `human_basis.current.human` and name the basis. On that client, Sep 2–15 2026: 41% of impressions were machine or agent-like (8 clicks), and 56% of the position gain since Aug 18–31 was a change in who searched.

### GA4 Conversion Audit (Tier 2)

Before quoting any GA4 conversion figure, run `python scripts/ga4_audit.py --property 123456789 --event generate_lead --production-host example.com --save-monthly ga4-monthly.csv --json`. It checks the event five ways:
- **hosts:** events fired on localhost, preview or staging builds, or any non-production host;
- **bursts:** the same burst rule the CRM side uses;
- **repeats:** events per user by month, where 2 or more means retries, double-firing tags or testing;
- **steps:** a month where events per 1,000 sessions rise by half or fall to two thirds while sessions hold. That is the signature of a tag, form or consent change: check the tag manager history for that month before quoting any trend across it;
- **(not set):** the share of organic sessions whose landing page is `(not set)`.

`--save-monthly` writes the clean monthly series by channel for `conversion_reconcile.py --ga4`. The Data API has no visitor ID, so naming the visitors behind a repeat needs the BigQuery export.

### Conversions on Two Rulers

Before quoting a demo-request or lead trend, run `python scripts/conversion_reconcile.py --crm submissions.csv --ga4 ga4-monthly.csv --production-host example.com --internal-domain example.com --compare 2025-06:2025-08,2026-06:2026-08 --json` (`--business-only` for B2B). GA4 counts form events; the CRM counts submissions and the people behind them. The script sets aside the team's own tests (internal addresses), developer and preview hosts (localhost, `*.amplifyapp.com`, staging, anything not a `--production-host`), bot bursts with their decaying tail, and free mail with `--business-only`. It then counts distinct people per month, organic and qualified where the CRM has those columns. `--compare` sets every ruler side by side and flags when they point different ways. Quote **distinct clean people** as the demand figure and name the ruler with every number. A GA4 channel figure is not a demand figure until GA4 is joined to the CRM. On a client audit, GA4 organic demo events fell 44% while clean business people rose 7%.

**Quoting a page's Search Console figures:** use `gsc_query.py --dimension page` (it sums `#fragment` jump-link rows into their page) or `gsc_insights.py`. Never quote a single row from the Performance UI or a raw export for a page with a table of contents: its anchor rows are separate URLs there. State the property with the number (`sc-domain:` and URL-prefix figures never add), and say that fragment sums are an upper bound.

**In the full report:** `generate_report.py URL --gsc-property sc-domain:example.com` runs these as the display-only *Search performance* check and adds each finding's Search Console clicks ("Traffic at stake"). `--gsc-pages Pages.csv` (the Performance report's Pages export) adds the clicks without API access.

### CTR Benchmarks

Industry ranges for orientation only. For a verified property, judge CTR against the property's own curve (`gsc_insights.py --low-ctr`), not this table.

| Position | Expected CTR | Action |
|---|---|---|
| 1 | 27–39% | Rewrite title; test question format |
| 3 | 10–14% | Improve meta description; add rich result schema |
| 5 | 5–7% | Rewrite title + meta; optimize for featured snippet |
| 10 | 2–3% | Major content upgrade to push to top 5 |

**AI traffic**: `python scripts/ga4_report.py --property ID --ai-referrals --json` groups GA4 sessions from ChatGPT (`chatgpt.com`, including its `utm_source=chatgpt.com` links), Perplexity, Claude, Gemini, Copilot and others by source and landing page. Clicks with neither a referrer nor a UTM still read as Direct, so the number is a floor. GA4 access is opt-in: sign in once with `python3 scripts/google_auth.py login --ga4` (the plain `login` covers Search Console only).

→ See `references/analytics-reporting.md`
