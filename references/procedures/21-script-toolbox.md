> **Progressive disclosure:** Load this file only when the current task maps to this section (see `SKILL.md` §0). Do not load all procedure files for narrow tasks.

## 21. Script Toolbox — Automated Checks

**Run scripts as black boxes.** Always try `python scripts/<name>.py --help` first to see usage and options. Do not read the script source code unless `--help` is insufficient and you need to customize behavior — script files are large and reading them wastes context tokens. They are designed to be invoked directly, not ingested.

There are **27** Python **diagnostic** scripts for URL/HTML checks, plus **`requirements-check.py`** (dependency preflight) and **`score_eval_transcript.py`** (regression scoring for `evals/evals.json`). **`render_report.py`** and **`report_data_lint.py`** render and lint the client report, one `report.html` (`references/report-template/report-template.md`). **`check-plugin-sync.py`** is maintainers/CI only and is **not** copied into the plugin bundle. **Every major audit step maps to a script** — see `references/audit-script-matrix.md`. **Merge duplicate findings** with `finding_verifier.py` using `references/finding-verifier-example.json` as the JSON shape reference (optional `references/finding-verifier-context-example.json` for context).

They are **not** invoked via subagents in this skill file: the default path is **one shell process** — either `generate_report.py` (bundled pipeline, runs the URL + HTML checks below) or targeted `python scripts/... --json` calls. **Optional:** In clients that expose a Task/subagent tool, you may delegate **independent** script runs in parallel **only when** you are **not** already running `generate_report.py` for the same URL (avoid duplicate work). Merge subagent outputs in the main thread before scoring.

**Run all individual URL checks in sequence (bash):** `bash scripts/run_individual_checks.sh https://example.com` (prints JSON from each tool; for a single HTML report use `generate_report.py` instead).

### Context Management for Long Audit Sessions

Full-site audits across many pages can fill the context window. When this happens:

1. **Compact findings** — Before context fills, summarize completed findings into the compact format: `[Section] Finding | Severity | Fix` — one line per finding. This preserves all actionable information in minimal tokens.
2. **Checkpoint the score** — Record the running Health Score and findings count before compacting.
3. **Continue with fresh context** — Resume from the checkpoint; load only the reference file for the next section being audited.
4. **Final merge** — At the end, merge all compacted finding lines back into the full Finding/Evidence/Impact/Fix/Confidence format for delivery.

This is a session memory compaction pattern: background compaction plus prompt caching to manage long-running agent conversations.

### Orchestrator-Workers: Parallel Script Execution

When the client exposes a Task/subagent tool (e.g., Cursor agents, Claude Code with parallel tool calls), scripts can be delegated as independent workers. The orchestrator (this skill) delegates, waits for all workers to complete, then synthesizes:

```
Orchestrator (this skill)
├── Worker A: python scripts/robots_checker.py   → JSON findings
├── Worker B: python scripts/sitemap_checker.py  → JSON findings
├── Worker C: python scripts/security_headers.py → JSON findings
└── Synthesize: merge all JSON → run finding_verifier.py → write report (not scored unless generate_report.py ran) → report_lint.py
```

**Hard constraints:** Never delegate `generate_report.py` and individual script workers for the same URL simultaneously — they overlap and produce duplicate findings. Use one or the other.

### DataForSEO MCP (Optional)

If DataForSEO MCP tools are available, they can enrich audits with live data beyond what the bundled scripts provide:

| Tool | Purpose |
|---|---|
| `ai_optimization_chat_gpt_scraper` | Check actual ChatGPT web search results for target queries (real GEO visibility check) |
| `ai_opt_llm_ment_search` + `ai_opt_llm_ment_top_domains` | LLM mention tracking across AI platforms |
| `on_page_instant_pages` | Real page analysis — status codes, page timing, broken links, on-page checks |
| `on_page_lighthouse` | Lighthouse audit — performance, accessibility, SEO scores |
| `dataforseo_labs_google_competitors_domain` + `domain_intersection` | Real competitive intelligence |
| `kw_data_google_ads_search_volume` + `dataforseo_labs_bulk_keyword_difficulty` | Keyword volume and difficulty |
| `serp_organic_live_advanced` | Live SERP positions and SERP feature analysis |
| `backlinks_summary` | Backlink data with spam scores |
| `business_data_business_listings_search` | Local business data for Local SEO |

### Environment Note

> Scripts require outbound network access. In sandboxed or proxy-restricted environments:
> - `pagespeed.py` will fail (calls googleapis.com) → fallback: pagespeed.web.dev manually
> - All other scripts only access the target site directly and should work normally
> - If any script fails with `ProxyError`, use the manual checklist in the corresponding reference file

**Evidence integrity:** If `pagespeed.py` did not return JSON scores, **do not** invent PSI/CrUX/LCP/CLS/INP numbers in the narrative (same rule as § 2).

### Setup (one-time)

```bash
pip install -r requirements.txt
```

### Full-Site Report — Start Here

```bash
python scripts/generate_report.py https://example.com   # writes example-com-seo-report.html
```

Runs the bundled analysis pipeline (see §2): URL-based scripts, homepage HTML for `validate_schema` + `image_checker`, plus dashboard sections for schema, images, sitemaps, local signals, and IndexNow probe. Use at the start of any Mode 1 full audit.

**Layout:** the HTML follows the report design in `references/report-template/report-template.md` (one page, the same `report.css` as the client report): masthead with a coverage bar, verdict and figures, Health Score by category, scope and coverage, site shape, findings by kind (opportunities apart), GEO readiness, recommendations, platform, and every check's detail as an appendix. Nothing is hidden behind JavaScript.

**Previous run:** `python scripts/generate_report.py https://example.com --json summary.json --previous last-month.json` opens the report with what changed since the earlier `--json` summary (score delta, findings resolved and new, checks that changed status) and writes the same comparison under `"previous"` in the new summary. Findings are matched by `key` (below), not by ID or wording, so "2 broken links" becoming "1 broken link" is one `persisting` finding (with `finding_was`), not a fix plus a new defect. `previous` holds `resolved`, `new`, `persisting` (each with `first_seen`, and `severity_was` when it moved) and `not_rechecked`: earlier findings whose check did not run this time. **Never report a `not_rechecked` finding as fixed.** A summary written before 1.19.0 has no keys; they are derived from its wording, so old baselines still compare. The action plan opens with "Fixed since the … run" and marks each item New or Open since a date.

**Rate-limited sites (HTTP 429):** a site that answers 429 (Too Many Requests) mid-run poisons the checks that hit it: their findings describe the refusal, not the site, and the score moves (a live audit read 85/100 throttled and 93 re-run politely). The report now discards every check whose output reports a 429 from the audited site: status fields equal to 429, or "HTTP 429" / "Too Many Requests" in its messages, counted once per record. Checks that read the shared site graph (`internal_links`, `sitemap` and the structure checks) inherit the graph's 429s. A discarded check is unmeasured, out of the score, its findings dropped, and listed under `"throttled"` in the summary; the digest opens with a `⚠ THROTTLED` line, the console warns, the checks are one open question (`Q-throttled`), and a `--fail-under` gate is `inconclusive` (exit 3), never a fail (`--fail-on` still fails on real findings). PageSpeed and Search Console quota errors are Google's, not the site's, and are not counted. **To re-run:** wait 1–2 minutes, then add `--polite`: one check at a time, one worker for `site_graph.py`, `broken_links.py` and `canonical_checker.py`, and `--delay` seconds (default 2) between `site_graph.py` requests. `--delay S` alone implies `--polite`. Never run two crawls of the same site at once.

**Quick snapshot:** `python scripts/generate_report.py https://example.com --quick` runs only the checks that read the homepage or a site file: robots.txt, AI crawler access, headers, social tags, redirects, llms.txt, entity, hreflang, content quality, sitemap, canonical, local signals, IndexNow, on-page, readability, schema, images, hidden instructions and citability. It skips every crawl (`broken_links`, `internal_links`, site structure), `pagespeed`, `link_profile`, `duplicate_content`, `programmatic_seo` and `article`. With no `--json` or `--digest` it prints the digest to stdout. The summary carries `"scope": "quick"` and `"skipped"`; the skipped checks are one open question, `Q-quick`. **Its number is not a Health Score** and is not comparable with a full run: write "not scored" in any report (`report_lint.py` errors with `quick-score` otherwise). It writes no HTML/XLSX/PDF and refuses `--fail-under` and `--crawl-deep`; `--fail-on` still works.

**Digest:** `python scripts/generate_report.py https://example.com --format none --json example-com-summary.json --digest example-com-digest.md` also writes a short Markdown digest of the summary: the Health Score (or "not scored" below 5 measured checks), group scores, counts, one line per non-info finding (ID, severity, lane, kind, fix, traffic), info findings by ID, the action plan by lane, the open questions and the change since `--previous`. It is derived from the summary, never re-scored, and runs 3–6 KB where the JSON runs 30–50 KB, so an agent reads it first and opens the JSON only for one finding's `evidence`, `impact` or `falsifiability`. `--digest-max-findings N` (default 15) caps the full lines; the rest are listed by ID. `--digest -` prints it to stdout and sends progress to stderr (not with `--json -` or `--github-annotations`).

**Search Console:** `python scripts/generate_report.py https://example.com --gsc-property sc-domain:example.com` runs `gsc_insights.py` as the display-only *Search performance* check (striking distance, low CTR, cannibalisation, decay, level changes, branded split; never weighted) and joins page clicks to every finding. Without API access, `--gsc-pages Pages.csv` joins the Pages export of the Performance report (or `gsc_query.py --dimension page --json` output); it wins over the property's own totals when both are given. A finding that names URLs of the audited site is charged their clicks; one from a check that audits only the report's page is charged that page; one from a site-level check (robots.txt, headers, sitemaps) is marked site-wide with no figure; anything else, and every data gap, gets none. The score and the findings do not change; inside each severity the action plan puts site-wide findings first, then the most clicks.

**Fix with AI:** `--fix-prompt fix.md` (or `-`) writes one Markdown brief for a coding agent: the Auto lane to fix and re-check, the Assisted lane to draft for approval, the rest for context. The HTML masthead links to the same Auto-lane prompt.

**Shown, not scored (1.27.0):** five display-only checks run in the same pass and never move the Health Score: *Usable in AI answers* (`snippet_controls.py`), *Readable by AI agents* (`agent_readability.py`), *Accessibility* and *Best practices* (Lighthouse categories from the `pagespeed.py` call; unmeasured when PageSpeed fails) and *Technologies* (`tech_detect.py`; its host or CDN is named in header fixes, e.g. `vercel.json`). The report also shows a letter grade and "N of M checks measured" per category, and an *Issues found* strip: findings per check that ran, zeros included. Since 1.29.0 a sixth, *Main content* (`main_content_attributes.py`), counts evidence for Google's four rater attributes on the audited page; a homepage or thin page reads Not applicable. Since 1.30.0 a seventh, *Mobile view* (`mobile_view.py`), renders the audited page at a phone viewport and reports the viewport tag, sideways scroll, small crowded tap targets, small text and mobile/desktop parity, with a phone screenshot in the HTML report; without Playwright it reads Not measured, and `--quick` skips it. The GitHub Action installs Playwright itself since 1.31.0 (`mobile-view: false` to skip). Since 1.32.0 two more findings are shown without moving the score: the TLS certificate (`security_headers.py`: rejected by browsers, or renewal overdue) and images that fail to load (`broken_links.py`, `images` block).

**White-label:** `--prepared-for "Client"`, `--prepared-by "Agency"` fill the masthead; `--accent "#B83F00"` sets the accent colour. Nothing else in the design changes per brand.

**Excel:** `python scripts/generate_report.py https://example.com --format xlsx --output report.xlsx` (requires `openpyxl`).

**PDF:** `python scripts/generate_report.py https://example.com --format pdf --output report.pdf` — optional **`weasyprint`** (`pip install weasyprint`; [system dependencies](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#installation) may apply). If WeasyPrint is unavailable or rendering fails, generate HTML and use the browser **Print → Save as PDF**.

**Both HTML + XLSX:** `--format all --output example-com-seo-report` → writes `example-com-seo-report.html` and `.xlsx`. Without `--output`, every format is named `<site>-seo-report.<ext>`.

### CI Gate on the Full Report

Fail a build when the audited site regresses:

```bash
python scripts/generate_report.py https://staging.example.com --format none --json seo-summary.json --fail-under 70 --fail-on critical --github-annotations
```

| Exit code | Meaning |
|---|---|
| 0 | Gates passed, or none set |
| 1 | Gate failed: overall score below `--fail-under`, or a finding at or above `--fail-on` |
| 2 | Usage error |
| 3 | Inconclusive: fewer than 5 weighted checks were measured, so the score is not judged. A critical finding still fails with `--fail-on`. |

- **Summary file:** `--json` writes a stable summary (`schema_version` 2). `--json -` writes it to stdout and sends progress to stderr. It holds:
  - `overall`, `grade`, `measured_categories`, `unmeasured` (checks left out of the score) and `gate`
  - `severity_scale`: `["critical", "high", "medium", "low", "info"]`, strongest first
  - `groups`: the nine report categories of § 2 (`content`, `technical`, `on_page`, `links`, `schema`, `performance`, `geo`, `images`, `local`)
  - `categories`: per check, `label`, `group`, `score` (`null` when unmeasured or not applicable), `weight` and `status`
  - `group_scores`: per report category, `score` (weighted mean of its measured checks, `null` if none), `share` (percent of the measured weight, so `overall` is the share-weighted mean of the group scores, to within a point of rounding), `status` (Strong / Needs work / Gap / Not measured / Not applicable), `grade` (the letter for `score`, `null` if none), `checks`, `measured_checks` and `unmeasured`. This is the category table of the § 2 audit template
  - `counts`: findings per severity on the full scale
  - `issue_counts`: findings that name work, per check that ran (0 = looked, found nothing; a check that did not run or does not apply is absent)
  - `findings`, strongest first. Each has the same fields the § 2 Finding Format uses, so agent-written findings can share the shape:

    | Field | Meaning |
    |---|---|
    | `id` | `F01`, `F02`, … in severity order; matches the HTML report |
    | `severity` | On `severity_scale`. A script's older `warning` is read as `medium`. A display-only check (`page_types`, `navigation`, `architecture`, `search_performance`, `ai_snippets`, `agent_readability`, `accessibility`, `best_practices`, `technologies`, `main_content`, `mobile_view`) is capped at `medium`, so an unweighted check never reaches the `critical` level a CI gate acts on |
    | `severity_capped_from` | The script's own severity when that cap lowered it (`critical` or `high`), else `null` |
    | `level` | `critical` / `warning` / `info`: the bucket `--fail-on`, annotations and the HTML use. `high` → `critical`, `medium` → `warning`, `low` → `info` |
    | `section`, `group` | The check that raised it, and its report category |
    | `finding`, `fix` | What is wrong and what to do (`fix` may be empty) |
    | `evidence`, `impact`, `falsifiability`, `leading_indicator`, `dependency` | As supplied by the script, else `null`. Never filled with generic text |
    | `confidence` | `Confirmed` / `Likely` / `Hypothesis`, or `null` when the script gave none of these |
    | `source` | `script:<section>` |
    | `tags` | e.g. `quick_win`; `[]` when none |
    | `kind` | `defect` · `opportunity` (a page to create) · `data_gap` (the check could not see; listed under `open_questions`, never a defect). A script may set it; wording alone only moves an `info` finding to `data_gap` |
    | `lane`, `lane_reason` | Who acts: `Auto` (safe change, an agent can finish it) · `Assisted` (high-risk change class: agent drafts, a person confirms) · `Human` (needs a fact, account or off-site work) · `Decision` (a page to create). `null` on a `data_gap`. The scale is the recommendation register's (`references/report-template/report-template.md` § 5). A script may set both; otherwise the finding's wording, then `CHECK_LANE`, decides |

    | `code`, `key` | Identity across runs. `code` is the finding's class: the script's own `code` (or slug-shaped `type`), else its wording with numbers, URLs and quoted names removed, prefixed with the check (`broken_links.broken-link-s-found`). `key` adds the subject back (`…#https://…`), so two pages with one defect stay two findings. A script that wants a stable identity through rewording should emit `code` |
    | `status`, `first_seen` | `null` without `--previous`. With it: `new` or `persisting`, and the timestamp of the first run in the chain that saw it |
    | `traffic_at_stake` | `null` without `--gsc-property`/`--gsc-pages`, for data gaps, and for findings no URL ties to a page. Else `{"scope": "site"}` (site-level check, no figure) or `{"scope": "pages", "clicks", "impressions", "urls_named", "urls_matched", "basis"}`; both carry `source` and `window` |
    | `reach`, `reach_hint` | `sitewide`: on at least 80% of the pages the check read (3 or more), or in the header/footer, so it lives in a shared layout or the server setup and one fix clears every page. `whole_site`: the check reads one site-wide setting (headers, robots.txt, sitemap, redirects). `null`: one page, or not known. A script sets it with `scope: "sitewide"` or `pages_affected` / `pages_checked` |
    | `learn_more` | A documentation link for the finding, or `null`: the script's own `learn_more` when it is an `https://` link (each Lighthouse audit carries one, read from its description), else the check's entry in `SECTION_LEARN_MORE`. Shown as "Learn more" on the finding card |

  - `sections_run`: the checks that returned a result this run; what `--previous` uses to tell fixed from not re-checked
  - `render_warning`: `null`, or why `--render auto` could not render and audited the static HTML instead (Playwright or its browser missing). The page-level checks still ran, on the static HTML
  - `search_console`: `null`, or the page traffic joined to findings: `source`, `window`, `total_clicks`, `total_impressions`, `pages` (count)
  - `action_plan`: finding IDs per lane, `Auto` first, each lane in the order to work it (severity, then Search Console clicks at stake when joined, then the score its check can recover). Info notes with no `fix` and data gaps are left out. **Mode 3 reads this**: work `Auto`, confirm each `Assisted` item with the user before producing it, hand `Human` and `Decision` to the user
  - `open_questions`: what the run could not see. Unmeasured checks first (`id` `Q-<check>`, with `why`, `close` and the weight it `unlocks`), then `data_gap` findings by their `F` ID. Additive in `schema_version` 2: `counts`, `level` and the gates still see every finding

  **Migrating from `schema_version` 1:** v1 `severity` is v2 `level`. Counts are keyed by the full scale, so `counts.warning` is now `counts.medium`. Gate behaviour and exit codes are unchanged.
- **Unmeasured checks don't count.** A check that errors or never runs (a rate-limited PageSpeed call, a timeout) is left out of the overall score and listed as unmeasured, so it cannot fail the gate on its own.
- **Target a URL the job controls,** such as a staging or preview URL. The run fetches the target from the CI runner, so rate limits and bot protection on the target can leave checks unmeasured. Treat exit 3 as "rerun", not as a pass.
- **Annotations:** `--github-annotations` prints `::error` / `::warning` lines for critical and warning findings. Site text is escaped so it cannot inject workflow commands.

GitHub Actions step:

```yaml
- name: SEO gate
  run: |
    pip install -r requirements.txt
    python scripts/generate_report.py "$PREVIEW_URL" --format none --json seo-summary.json --fail-under 70 --fail-on critical --github-annotations
```

### Script Quick Reference

For the complete script-to-section mapping (every script with its purpose and audit section), see `references/audit-script-matrix.md`.

### Targeted Usage

**Short output for any one script:** `python scripts/brief.py internal_links.py https://example.com --json` runs the named script from `scripts/`, saves its full stdout (default `SCRIPT.full.out` in the current directory, or `--save PATH`) and prints a short view: lists cut to 8 items (`--max-items`), strings to 300 characters (`--max-chars`), maps keyed by URL or path cut like lists, nesting folded below 6 levels (`--max-depth`). Every cut names what it left out, and the script's exit code passes through. On a 30-page crawl of a live site `site_graph.py --json` printed 3.4 MB and its short view 26 KB; `internal_links.py` went from 10.9 KB to 5.6 KB. Open the saved file only for the detail a finding needs.

```bash
# Validate schema after generating it
python scripts/validate_schema.py page.html --json

# Headings, alt text and JSON-LD vs the page on up to 3 pages per page type (needs a site_graph.py crawl)
python scripts/page_sample.py https://example.com --graph graph.json --json

# Check Wikidata/Wikipedia links in schema; propose about/mentions entities (review every match)
python scripts/page_entities.py https://example.com/page --json
python scripts/page_entities.py https://example.com/page --check-only --json   # links only, no proposals

# Decision content on a category, product, comparison or best-of page (display-only)
python scripts/decision_content.py https://example.com/collections/blenders --json

# Check AI crawler access
python scripts/robots_checker.py https://example.com

# Check whether a firewall or CDN refuses AI crawlers that robots.txt allows (suspected, not proven)
python scripts/ai_bot_access.py https://example.com

# What AI crawlers actually requested, from server access logs (IPs verified, never printed)
python scripts/ai_bot_logs.py access.log --verify-ips --json

# AI citation presence as a rate: write a prompt x engine x run grid, fill it in, then score it
python scripts/citation_sampling.py --template --prompts prompts.txt --engines chatgpt,perplexity --runs 5 --output runs.csv

# Check the recorded answers for wrong brand facts (answer column + a facts file)
python scripts/citation_sampling.py runs.csv --facts references/brand-facts-example.json --json
python scripts/citation_sampling.py runs.csv --domain example.com --json

# Instructions to AI systems hidden from visitors (prompt injection, invisible Unicode)
python scripts/hidden_instructions.py https://example.com --json

# AI assistant referral sessions in GA4 (Tier 2; a floor, untagged clicks read as Direct)
python scripts/ga4_report.py --property 123456789 --ai-referrals --json  # or --google-ai-uk

# Check llms.txt (non-Google engines only — Google Search ignores it)
python scripts/llms_txt_checker.py https://example.com

# llms.txt links the sitemap no longer lists, and which of them are dead (informational)
python scripts/llms_txt_checker.py https://example.com --check-sitemap --json

# Check the preferred sources opt-in (news/publisher sites)
python scripts/preferred_sources_checker.py https://example.com

# Page indexing week over week, from two GSC exports (the report is not in the API)
python scripts/index_coverage_diff.py last-week.zip this-week.zip --shipped shipped.txt --json

# Requests a rendered page makes: open first-party write endpoints, llms.txt endpoints, tag load (Playwright)
python scripts/page_network.py https://example.com/ https://example.com/pricing --llms-txt --json

# GA4 conversion event audit before quoting it: test hosts, bursts, repeats, tracking steps (Tier 2)
python scripts/ga4_audit.py --property 123456789 --event generate_lead --production-host example.com --save-monthly ga4-monthly.csv --json

# Demo requests on two rulers: GA4 events vs clean CRM people (CRM export, no API)
python scripts/conversion_reconcile.py --crm submissions.csv --ga4 ga4-monthly.csv --production-host example.com --compare 2025-06:2025-08,2026-06:2026-08 --json

# Robots directives that keep pages out of snippets and AI answers (meta tags + X-Robots-Tag)
python scripts/snippet_controls.py https://example.com --graph site_graph.json --json

# Buttons, links and form fields AI agents cannot identify; site technologies
python scripts/agent_readability.py page.html --url https://example.com --json
python scripts/tech_detect.py https://example.com --json

# The page in a phone-sized browser, compared with desktop (needs Playwright)
python scripts/mobile_view.py https://example.com --json
python scripts/mobile_view.py https://example.com --graph site_graph.json --json   # plus one page per page type

# Evidence for Google's four main-content attributes on one article, guide, review or tool page
python scripts/main_content_attributes.py page.html --url https://example.com/guide --json

# Every value the site states for one claim (connector count, compliance wording, prices)
python scripts/claim_values.py https://example.com --urls https://example.com/integrations --facts brand.json

# Before a report goes out: does each finding still hold on the live site? (exit 1 = correct the copy)
python scripts/finding_reprobe.py summary.json
python scripts/finding_reprobe.py report-source.json --max-age-days 3

# Search Console sign-in, once per user (browser, read-only; all GSC scripts read the token)
python3 scripts/google_auth.py setup     # first time: installs the Google libraries in the skill's venv
python3 scripts/google_auth.py login
python3 scripts/google_auth.py status

# Every internal link that redirects, followed hop by hop, ranked by linking pages
python scripts/redirect_checker.py --graph site_graph.json --json

# Pages that name a money page's topic but do not link to it (sentence + anchor)
python scripts/link_opportunities.py --graph site_graph.json --target https://example.com/pricing --terms "pricing" --json

# Search Console opportunities: striking distance, low CTR, cannibalisation, decay, level changes, branded split (Tier 1)
python scripts/gsc_insights.py sc-domain:example.com --all --json

# GSC generative-AI performance (AI Overviews, AI Mode, Discover AI): clicks, impressions, CTR; no queries or position
python scripts/gsc_query.py sc-domain:example.com --generative-ai --top-pages 20 --json

# Same data from a CSV exported in Search Console, when there is no API sign-in
python scripts/gsc_ai_import.py ai-performance-export.csv --json

# Totals per search type, with the AI subset
python scripts/gsc_query.py sc-domain:example.com --by-search-type --json

# Google updates and Search Console measurement events near a date (a step there may not be the site)
python scripts/gsc_events.py --near 2026-12-06 --json

# Regression: score a transcript against eval fixtures
python scripts/score_eval_transcript.py --all-fixtures
```
