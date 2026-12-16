# Ultimate SEO + GEO — LLM-Agnostic SEO Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![AGENTS.md](https://img.shields.io/badge/AGENTS.md-compatible-blue)](https://agents.md)
[![Version](https://img.shields.io/badge/version-1.37.0-green.svg)](CHANGELOG.md)
[![LLM-Agnostic](https://img.shields.io/badge/LLM--Agnostic-7%2B%20platforms-purple.svg)](#platform-compatibility)
[![GitHub Marketplace](https://img.shields.io/badge/Marketplace-Ultimate%20SEO%20%2B%20GEO%20audit-blue?logo=github)](https://github.com/marketplace/actions/ultimate-seo-geo-audit)

The definitive SEO and Generative Engine Optimization agent for AI coding tools. LLM-agnostic — works on any platform that reads `AGENTS.md`. Runs full site audits with scored findings, generates ready-to-deploy fixes, and optimizes content for both Google Search and AI search (GEO, also called AEO: Google AI Overviews, AI Mode, ChatGPT Search, Perplexity). Exports HTML, Excel, and PDF reports.

Works with **any AGENTS.md-compatible tool**: Claude Code, Cursor, OpenAI Codex, Gemini CLI, GitHub Copilot, Windsurf, Cline, Aider, Devin, and more.

**Author:** [Myk Pono](https://mykpono.com) · [Lab](https://lab.mykpono.com) · [LinkedIn](https://www.linkedin.com/in/mykolaponomarenko/)

---

## What It Does

Give it a URL and it returns a scored audit, prioritized action plan, and executable fixes — not vague advice.

**Three modes, one skill:**

| Mode | What It Does | Output |
|---|---|---|
| **Audit** | Fetches site, runs all checks, scores findings | SEO Health Score (0–100) + prioritized findings |
| **Plan** | Converts findings into phased roadmap | Implementation table with effort/impact/owner |
| **Execute** | Produces the actual fixes + verifies them | JSON-LD, meta rewrites, redirect maps, robots.txt |

Most requests run all three in sequence. Skip to Mode 2 if you already have audit findings; skip to Mode 3 if you know exactly what to fix.

### Who it’s for and what the bundled report does

Built for **developers, founders, and marketers using AI coding agents** who want scripted checks plus guided fixes. `python scripts/generate_report.py <url>` aggregates many diagnostics in one HTML/Excel export; **by default** several checks use the **seed URL and modest crawl limits** (not a full-site Screaming Frog–style crawl). For broader link and canonical coverage, use `--crawl-deep` (capped depth/pages; slower and more load on the target host). For JS-rendered sites or very large audits, optional extensions (Firecrawl, DataForSEO) are documented in `references/optional-extensions-mcp.md`. Setup: `pip install -r requirements.txt` (optional API keys for PageSpeed and extensions).

---

## Coverage

### SEO (25 Modules)

- **Technical SEO** — Core Web Vitals (LCP/INP/CLS), crawlability, indexability, JavaScript rendering, security headers, mobile-first
- **On-Page SEO** — Title tags, meta descriptions, H1s, URLs, canonicals
- **Content & E-E-A-T** — Content quality scoring, author credentials, experience signals, readability, thin content detection, content pruning/refresh
- **Schema Markup** — All active Schema.org types, deprecation-aware (HowTo, SpecialAnnouncement removed), JSON-LD generation and validation
- **Keywords & Content Strategy** — Keyword research, topic clusters, content gaps, funnel mapping (TOFU/MOFU/BOFU), content brief generation
- **Link Building** — Internal link audit, orphan page detection, anchor text analysis, external link quality hierarchy
- **Local SEO** — Google Business Profile, NAP consistency, review strategy, LocalBusiness schema, citation building
- **Maps Intelligence** — Geo-grid rank tracking, GBP completeness audit, review intelligence, competitor radius mapping, NAP consistency checking
- **International SEO** — Hreflang audit, language code validation, bidirectional return tags
- **Programmatic SEO** — Quality gates for pages at scale, thin content safeguards, template optimization
- **E-commerce SEO** — Product + Offer schema validation, MerchantReturnPolicy, OfferShippingDetails, faceted navigation, EU compliance
- **Site Migrations** — Pre/during/post migration checklists, redirect map validation, Change of Address tool
- **SEO Drift Monitoring** — Baseline snapshots, 17-rule comparison engine (3 severity levels), history tracking, deployment checks
- **Semantic Topic Clustering** — SERP-overlap clustering, hub-and-spoke architecture, internal link matrices
- **Analytics & Reporting** — GA4/GSC setup, traffic drop diagnostics, CTR benchmarks, monthly maintenance, Google API tier system (Tier 0–2)

### GEO / AEO (AI Search Optimization)

- **Platform Coverage** — Google AI Overviews, Google AI Mode, ChatGPT Search, Perplexity, Bing Copilot
- **Citability Scoring** — Passage-level optimization (134–167 word answer blocks), answer placement in first 60 words
- **Brand Mention Strategy** — YouTube/Reddit/Wikipedia/LinkedIn correlation data, Wikidata entity setup
- **AI Crawler Management** — robots.txt checks by crawler role: search (OAI-SearchBot, Claude-SearchBot, PerplexityBot), user fetch, and training (GPTBot, ClaudeBot)
- **llms.txt** — Template generation for the emerging AI content standard
- **RSL 1.0** — Machine-readable AI licensing (December 2025 standard)

---

## Platform Compatibility

| Platform | How It Loads Instructions | Script Execution | Setup |
|---|---|---|---|
| **OpenAI Codex** | `AGENTS.md` auto-loaded (32 KiB limit) | Full (shell access) | Clone repo, start coding |
| **Google Gemini CLI** | `GEMINI.md` → imports `AGENTS.md` | Full (shell access) | Clone repo, start coding |
| **Claude Code** | Plugin marketplace + `SKILL.md` | Full (shell access) | `/plugin install` (see below) |
| **Cursor IDE** | `AGENTS.md` + `.cursor/rules/` + skill auto-discovery | Full (shell access) | Clone repo or install skill |
| **GitHub Copilot** | `AGENTS.md` + `.github/copilot-instructions.md` | Full (agent mode) | Clone repo, start coding |
| **Windsurf** | `AGENTS.md` auto-loaded | Full (shell access) | Clone repo, start coding |
| **Cline** | `AGENTS.md` auto-loaded | Full (shell access) | Clone repo, start coding |
| **Aider / Devin / Goose / Amp** | `AGENTS.md` auto-loaded | Full (shell access) | Clone repo, start coding |
| **ChatGPT Custom GPT** | Uploaded instructions + knowledge files | Limited (no scripts) | See `chatgpt/README.md` |
| **Claude Desktop (claude.ai)** | Upload `SKILL.md` to Project Knowledge | No shell access | Manual upload |

`AGENTS.md` is the [cross-tool standard](https://agents.md) (Linux Foundation, 20+ tools). One file covers all AGENTS.md-compatible platforms.

> **Codex users — instruction budget.** Codex loads instruction files up to `project_doc_max_bytes`
> (**32 KiB** by default) and **truncates silently** past that point: no warning in the TUI, `/stats`,
> `exec`, or the VS Code extension, and everything after the cutoff is never sent to the model.
>
> That budget is **combined across every instruction file Codex loads in the directory hierarchy** —
> this repo's `AGENTS.md` *plus* any `AGENTS.md` of your own further up the tree. `AGENTS.md` here is
> kept under the default on its own, and a test (`tests/test_agents_md_size.py`) enforces it, but if
> you also carry your own instruction files you may still hit the cap. Raise it in `~/.codex/config.toml`:
>
> ```toml
> project_doc_max_bytes = 65536
> ```
>
> Symptom to watch for: Codex behaving as though it has never heard of §§22–25 (drift monitoring,
> semantic clustering, e-commerce, maps) — those sit at the end of the file and truncate first.

## Installation

### Any AGENTS.md-Compatible Tool (Codex, Gemini CLI, Copilot, Windsurf, Cline, Aider, etc.)

Clone the repo into your project or working directory. The tool auto-discovers `AGENTS.md`:

```bash
git clone https://github.com/mykpono/ultimate-seo-geo.git
cd ultimate-seo-geo
pip install -r requirements.txt
```

That's it. Open the folder in your tool and start asking for SEO audits.

### Claude Code — Plugin Marketplace

**Use [Claude Code](https://code.claude.com/)** (the terminal-based Claude product). The lines below are **slash commands** you type in the **Claude Code chat**, not in macOS Terminal or zsh.

In Claude Code, run:

```text
/plugin marketplace add mykpono/ultimate-seo-geo
/plugin install ultimate-seo-geo@ultimate-seo-geo
```

Or install directly without adding the marketplace first:

```text
/plugin install https://github.com/mykpono/ultimate-seo-geo.git
```

#### Updating the plugin after a GitHub release

Claude Code caches the marketplace clone locally — it does **not** auto-pull new commits. Pick one approach:

**Option A — Update the cache (fastest):**

```bash
cd ~/.claude/plugins/marketplaces/ultimate-seo-geo && git pull
```

Then restart your Claude session (or run `/reload-plugins` in Claude Code).

**Option B — Full reinstall:**

```text
/plugin uninstall ultimate-seo-geo
/plugin marketplace add mykpono/ultimate-seo-geo
/plugin install ultimate-seo-geo@ultimate-seo-geo
```

**For maintainers** — before pushing a release, verify plugin sync:

```bash
python3 scripts/check-plugin-sync.py
```

### Claude Code — Manual skill install (global)

```bash
cp -r ultimate-seo-geo ~/.claude/skills/
```

### Cursor IDE

Cursor reads `AGENTS.md` automatically from the repo root. For the full skill experience with progressive disclosure, install to the skills directory:

```bash
rsync -a --delete --exclude='.git/' --exclude='__pycache__/' --exclude='*.pyc' --exclude='.venv/' \
  /path/to/ultimate-seo-geo/ ~/.claude/skills/seo/
```

### ChatGPT Custom GPT

ChatGPT Custom GPTs cannot read repo files — they need uploaded knowledge files. See [`chatgpt/README.md`](chatgpt/README.md) for step-by-step setup.

### Claude Desktop App (claude.ai)

The Claude desktop app does not load skills from `~/.claude/skills/`. Instead:

1. Open a **Project** in claude.ai
2. Go to **Project Knowledge**
3. Upload `SKILL.md` as a file, or paste its contents into custom instructions

---

## Usage Examples

**Full site audit:**
> "Audit mysite.com — we've seen a traffic drop over the past 3 months"

**Schema generation:**
> "Generate the complete schema markup for my SaaS product page at app.example.com"

**Local SEO:**
> "I run a plumbing company in Austin, TX. We're not showing up for 'plumber near me'. What's wrong?"

**GEO optimization:**
> "How do I get cited by ChatGPT and Perplexity for our core product keywords?"

**Site migration:**
> "We're moving from Magento to Shopify — 3,000 product pages. What do we need for SEO?"

---

## What an Audit Returns

The audit script also runs without an agent. A quick check of the homepage takes a few seconds and prints the digest that the agent reads first:

```bash
python3 scripts/generate_report.py https://example.com --quick
```

Excerpt of the output for example.com (IANA's reserved example domain), 2026-11-25:

```
Quick check: 58/100 from 13 homepage checks. This is NOT a Health Score: never report it as one.

## Groups
- Technical SEO: 56 · Needs work · 39.1% of score
- On-page SEO: 43 · Gap · 21.7% of score
- AI search readiness (GEO): 73 · Needs work · 18.8% of score

## Findings
Counts: critical 6, high 2, medium 6, low 0, info 4
- F06 [critical · Human · defect] entity: No Organization/Person entity found in JSON-LD. Fix: Add Organization or Person schema …
- F07 [high · Assisted · defect] canonical: No canonical URL in HTML or HTTP Link header. Fix: Add <link rel="canonical" …>
- F08 [high · Assisted · defect] sitemap: No Sitemap: lines in robots.txt and no fallback sitemap.xml …
```

Each finding carries a severity, a lane (Auto: safe to apply without sign-off; Assisted: applied after approval; Human or Decision: needs a person's facts or choice) and the fix. The full audit drops `--quick`, crawls the site, and gives a Health Score with an HTML report.

## GitHub Action and Scheduled Monitoring

The repository is also a GitHub Action, [listed on the GitHub Marketplace](https://github.com/marketplace/actions/ultimate-seo-geo-audit). It runs the audit, writes the digest to the job summary, prints findings as annotations, and fails the build on a score threshold or on critical findings:

```yaml
- uses: mykpono/ultimate-seo-geo@v1.37.0
  with:
    url: https://staging.example.com/
    fail-on: critical      # or warning
    fail-under: 70         # optional Health Score threshold
```

`@v1` follows the newest verified 1.x release; pin an exact version (as above) to upgrade only when you choose.

| Input | What it does |
|---|---|
| `url` | Page or site to audit (required) |
| `fail-under` / `fail-on` | Gate on the Health Score, or on findings at or above `critical` or `warning` |
| `inconclusive` | `warn` (default) or `fail` when fewer than 5 checks could be measured or the site answered HTTP 429 |
| `quick` | Homepage checks only; its number is not a Health Score, so it cannot be used with `fail-under` |
| `polite`, `delay` | For sites that rate-limit: one request at a time, with a crawl delay |
| `previous` | Last run's `summary.json`; the digest then shows what changed |
| `report` | Also write `<site>-report.html` (e.g. `example-com-report.html`) |
| `mobile-view` | `true` (default) installs Playwright so the mobile view check runs: it drives the runner's Google Chrome, or downloads Chromium where there is none. `false` skips the install. Skipped with `quick` |

Outputs: `score`, `result` (pass, fail, inconclusive, not set), `summary-path`, `digest-path`, `report-path`, `exit-code`. Two ready-to-copy workflows:

- [`examples/github-actions/seo-gate.yml`](examples/github-actions/seo-gate.yml): fail a pull request when the staging site gains critical findings.
- [`examples/github-actions/seo-monitor.yml`](examples/github-actions/seo-monitor.yml): a weekly audit of the live site that compares with last week's summary, keeps the HTML report as an artifact, and opens an issue when the gate fails.

---

## Architecture

```
ultimate-seo-geo/
├── AGENTS.md             ← Universal entrypoint (~27KB, under 32KB Codex limit)
│                           Auto-loaded by Codex, Gemini, Copilot, Windsurf, Cline, etc.
├── GEMINI.md             ← Gemini CLI entrypoint (imports AGENTS.md)
├── SKILL.md              ← Routing shell (~230 lines): §0, guardrails, procedure index
│
├── .github/
│   └── copilot-instructions.md  ← GitHub Copilot supplementary context
│
├── chatgpt/              ← ChatGPT Custom GPT bundle
│   ├── instructions.txt     Condensed instructions (under 8K chars)
│   ├── README.md            Setup guide
│   └── copy-knowledge-files.sh  Copies SKILL + references/ + references/procedures/
│
├── references/            ← Domain knowledge + procedures (load on demand)
│   ├── procedures/        ← Step-by-step §1–§26 (split from former monolithic SKILL.md)
│   │   ├── 22-drift-monitoring.md       SEO drift baseline/compare/history
│   │   ├── 23-semantic-clustering.md    SERP-overlap topic clustering
│   │   ├── 24-ecommerce-seo.md          E-commerce schema + faceted nav
│   │   └── 25-maps-intelligence.md      Geo-grid + GBP + review intel
│   ├── thinking-framework.md  PERCEIVE → ANALYZE → VALIDATE → ACT methodology
│   ├── ai-search-geo.md     GEO signals, platform data, brand strategy
│   ├── technical-checklist.md  CWV fixes, JS SEO, IndexNow
│   ├── schema-types.md       All Schema.org types + templates
│   ├── eeat-framework.md     E-E-A-T scoring, spam categories
│   ├── core-eeat-framework.md  80-item CORE-EEAT content benchmark
│   ├── cite-domain-rating.md   40-item CITE domain authority
│   ├── entity-optimization.md  Entity / Knowledge Graph checklist
│   ├── ...and 14 more topical files
│
├── scripts/               ← bundled Python scripts
│   ├── generate_report.py    Full-site HTML/XLSX/PDF report (runs all scripts)
│   ├── validate_schema.py    JSON-LD validation
│   ├── robots_checker.py     AI crawler access check
│   ├── drift_monitor.py      SEO drift baseline, compare, history, report
│   ├── topic_cluster.py      SERP-overlap topic clustering
│   ├── content_brief.py      Content brief generation
│   ├── ecommerce_schema.py   E-commerce schema validation
│   ├── google_api_tier.py    Google API credential detection (Tier 0–2)
│   ├── google_auth.py        Search Console sign-in: setup, login, status, logout
│   ├── maps_checker.py       Advanced local SEO / GBP audit
│   ├── pdf_charts.py         SVG chart generation for PDF reports
│   ├── pdf_template.py       Professional A4 PDF template
│   ├── ...and 43 more
│
└── evals/                 ← 17 scenarios, 74 assertions + golden fixtures
    ├── evals.json
    └── fixtures/
```

**Progressive disclosure for cross-platform support:**
- **Layer 1** — `AGENTS.md` (~32KB, held under Codex's 32 KiB default): auto-loaded by AGENTS.md-compatible tools. Routing index, condensed procedures, quality gates. The full script index lives in `references/audit-script-matrix.md`.
- **Layer 2** — `SKILL.md` (routing shell) + `references/procedures/*.md` (detailed steps per §, now §1–§26) + topical `references/*.md` + `scripts/`: load only what the task needs.

For Claude Code and Cursor, `SKILL.md` is loaded natively as a skill (small shell); hosts pull `references/procedures/` when a section’s detail is required. Other platforms use `AGENTS.md` plus explicit reads of procedure files as needed.

**Claude Code plugin install:** `bash setup-plugin.sh` mirrors `SKILL.md`, `AGENTS.md`, `GEMINI.md`, `references/`, `scripts/` (audit scripts only), and `evals/` into `plugins/.../skills/ultimate-seo-geo/` so `python scripts/...` paths work after marketplace install.

### Claude Code: why two `.claude-plugin/` folders?

Do **not** merge them into one directory. This repo follows the layout Claude Code expects for a **GitHub marketplace** plus an **installable plugin**:

| Location | File | Role |
|----------|------|------|
| **Repo root** | `.claude-plugin/marketplace.json` | **Marketplace catalog** — lists plugins, owner metadata, and each plugin’s `source` path (here: `./plugins/ultimate-seo-geo`). |
| **Under that path** | `plugins/ultimate-seo-geo/.claude-plugin/plugin.json` | **Plugin manifest** for the package at `source` — name, version, keywords, repository URL, etc. |

When someone runs `/plugin marketplace add mykpono/ultimate-seo-geo`, the tool reads the **root** catalog, then resolves **`source`** and loads **that folder’s** `plugin.json`. Putting both JSON files in a single `.claude-plugin/` would break that resolution. A repo that is **only** a plugin (no marketplace) can use a single plugin manifest at the root, but then you typically would **not** use the marketplace flow for that repo.

---

## Scripts

**Bundled in the plugin:** every diagnostic script in `references/audit-script-matrix.md`. **`check-plugin-sync.py`**, **`check_github_release.py`**, and **`check_version_sync.py`** are repo-only for CI and are not included in the bundle. Python 3.8+; install dependencies with:

```bash
pip install -r requirements.txt
```

On **PEP 668**–managed Python (e.g. Homebrew), use a venv first: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`, then run scripts with `.venv/bin/python`.

Preflight (optional): `python scripts/requirements-check.py` or `python scripts/requirements-check.py --json` — exits non-zero if `requests` / `beautifulsoup4` are missing.

**Eval regression (optional):** save a model reply to `transcript.txt`, then `python scripts/score_eval_transcript.py --eval-id 1 --text-file transcript.txt`. CI runs `python scripts/score_eval_transcript.py --all-fixtures` against `evals/fixtures/`.

Eval 1 also lints the written report against the § 2 contract (`report_lint.py`). Add `--summary summary.json` to check its score against a `generate_report.py` run.

Run the full-site report to start any audit:

```bash
python scripts/generate_report.py https://example.com   # writes example-com-seo-report.html
```

In CI, `--format none --json seo-summary.json --fail-under 70 --fail-on critical` writes a machine-readable summary and fails the build on a regression. Checks that could not run are left out of the score rather than failing it. Exit codes and a GitHub Actions step: `references/procedures/21-script-toolbox.md` → CI Gate on the Full Report.

| Script | Purpose |
|---|---|
| `generate_report.py` | Full-site HTML report in the report-set design (`--previous` for the delta since the last run; `--prepared-for`, `--prepared-by`, `--accent` for white-label) — bundled analysis pipeline |
| `requirements-check.py` | Preflight: `requests` + `beautifulsoup4` installed (`--json`) |
| `score_eval_transcript.py` | Score replies vs `evals/evals.json` (`--eval-id` or `--all-fixtures`) |
| `meta_lengths_checker.py` | Title / meta description / H1 lengths (`--url` or local HTML) |
| `validate_schema.py` | Validates JSON-LD blocks (pure stdlib) |
| `robots_checker.py` | robots.txt rules + AI crawler allow/block status |
| `ai_bot_access.py` | Suspected firewall / CDN blocks: fetches a URL as a browser and as each AI crawler |
| `ai_bot_logs.py` | AI crawler requests in server access logs, verified against published IP ranges |
| `citation_sampling.py` | AI citation rates with 95% intervals from repeated, recorded runs (no API calls) |
| `hidden_instructions.py` | Instructions to AI systems hidden from visitors (CSS-hidden text, comments, attributes, invisible Unicode) |
| `pagespeed.py` | Core Web Vitals via PageSpeed Insights API, plus Lighthouse accessibility and best-practices from the same call |
| `snippet_controls.py` | Robots directives that keep pages out of snippets and AI answers (`nosnippet`, `max-snippet`, `data-nosnippet`, `noarchive`, `X-Robots-Tag`) |
| `agent_readability.py` | Buttons, links and form fields AI agents and screen readers cannot identify |
| `tech_detect.py` | CMS, framework, analytics, tag manager, hosting and CDN, so fixes name the platform |
| `mobile_view.py` | The page in a phone-sized browser: viewport tag, sideways scroll, small crowded tap targets, small text, and what the mobile version lacks against desktop, on the audited page plus one page from each of the largest page types; shown, not scored (needs Playwright) |
| `main_content_attributes.py` | Evidence for Google's four main-content attributes (effort, originality, talent or skill, accuracy) on one page; shown, not scored |
| `hreflang_checker.py` | All 8 hreflang rules + bidirectional return tags |
| `internal_links.py` | Link graph, orphan pages, anchor text, crawl depth |
| `broken_links.py` | 4xx/5xx broken links + redirect counts |
| `redirect_checker.py` | Full redirect chain analysis — loops and mixed HTTP/HTTPS |
| `security_headers.py` | HSTS, CSP, X-Frame-Options — weighted score |
| `entity_checker.py` | Wikidata, Wikipedia, sameAs entity signals |
| `page_entities.py` | Checks Wikidata/Wikipedia links in sameAs, about and mentions; proposes about/mentions entities for a page |
| `decision_content.py` | Decision content on category, product, comparison and best-of pages: named picks, how to choose, pros and cons, who it suits; shown, not scored |
| `llms_txt_checker.py` | llms.txt presence + format validation |
| `indexnow_checker.py` | IndexNow key file validation + ping |
| `social_meta.py` | Open Graph + Twitter Card validation |
| `readability.py` | Flesch-Kincaid grade + sentence stats |
| `duplicate_content.py` | Near-duplicate detection |
| `article_seo.py` | CMS-aware article structure + keyword analysis |
| `link_profile.py` | Link equity distribution |
| `finding_verifier.py` | Deduplicates findings across a full audit |
| `fetch_page.py` | Fetch and save raw HTML (utility) |
| `parse_html.py` | Extract titles, H1s, meta, canonical, schema (utility) |
| `sitemap_checker.py` | Sitemap discovery via robots.txt + first sitemap sanity |
| `local_signals_checker.py` | LocalBusiness / tel / address signals on a URL |
| `image_checker.py` | Image alt coverage from saved HTML |
| `canonical_checker.py` | Canonical tag validation |
| `content_quality.py` | E-E-A-T risk detection (filler, citation gaps, missing author) |
| `content_brief.py` | Content brief generation from competitor analysis |
| `drift_monitor.py` | SEO drift baseline, compare, history, report (17 rules) |
| `topic_cluster.py` | SERP-overlap topic clustering (CSV input) |
| `ecommerce_schema.py` | E-commerce schema validation (Product, Offer, Return, Shipping) |
| `maps_checker.py` | Advanced local SEO / GBP schema audit |
| `google_api_tier.py` | Detect available Google API credentials (Tier 0–2) |
| `google_auth.py` | Sign in to Search Console once per user (browser, read-only); every copy of the skill reads the token |
| `crux_history.py` | CrUX History API — historical CWV data (Tier 0) |
| `gsc_query.py` | Google Search Console queries (Tier 1, OAuth) |
| `link_opportunities.py` | Pages that name a target's topic but do not link to it: the sentence and the anchor |
| `index_coverage_diff.py` | GSC Page indexing week over week from two exports: what moved, why, one reason to investigate |
| `gsc_insights.py` | GSC opportunities: striking distance, low CTR vs the site's own curve, cannibalisation, decay, serve map, daily level changes, branded split; windows end on the last settled day and report how much of the totals the rows carry (Tier 1) |
| `gsc_export.py` | GSC data export (Tier 1, OAuth) |
| `ga4_report.py` | GA4 organic and AI-assistant referral traffic (Tier 2, OAuth) |
| `page_network.py` | What rendered pages call: first-party write endpoints any website can call without a key, llms.txt endpoints, tracking vendors per page |
| `ga4_audit.py` | GA4 conversion event audit: test hosts, bursts, repeat firing, tracking steps, (not set) landing pages (Tier 2) |
| `conversion_reconcile.py` | Form conversions on two rulers: GA4 events vs distinct clean CRM people, with tests, preview hosts, bursts and repeats set aside |
| `pdf_charts.py` | SVG chart generation for PDF reports (module) |
| `pdf_template.py` | Professional A4 PDF template with cover + TOC (module) |
| `render_page.py` | SPA-aware rendering (Playwright optional) |
| `url_safety.py` | Outbound URL validation (SSRF prevention) |
| `crawl_adapter.py` | Pluggable crawl backend (requests/firecrawl/playwright) |
| `site_mapper.py` | URL discovery via sitemap + crawl |
| `backlink_analyzer.py` | 7-section backlink audit (CSV/API data) |
| `programmatic_seo_auditor.py` | Quality gates for pages at scale |

---

## Eval Results

Benchmarked against baseline (no skill) across multiple scenarios (see `evals/evals.json`; **17** prompts, **74** assertions):

| Metric | With Skill | Without Skill | Delta |
|---|---|---|---|
| Pass rate | **100%** | 87% | **+13 pts** |
| Avg time | 103s | 54s | +49s |
| Avg tokens | 83K | 64K | +19K |

The skill adds ~50 seconds and ~19K tokens per task, but achieves 100% on structured output requirements (finding format, correct schema types, health scoring) where the baseline misses.

**Test scenarios include:** YMYL publisher audit, local HVAC + schema, SaaS schema, migration plan, recipe content (no URL), negative PPC, news/paywall, scoped robots+sitemap-only, international hreflang, pre-launch strategy (no live site), traffic drop routing, GEO platform routing, execute mode risk gate (robots.txt), evaluator-optimizer fabrication check, wrong brand facts in AI answers (facts page, segment prices). **Automated check:** `python scripts/score_eval_transcript.py --all-fixtures`.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| "This plugin doesn't have any skills or agents" | Marketplace not cloned to local cache | Run `/plugin marketplace add mykpono/ultimate-seo-geo` then `/plugin install ultimate-seo-geo@ultimate-seo-geo`, or manually clone: `git clone https://github.com/mykpono/ultimate-seo-geo.git ~/.claude/plugins/marketplaces/ultimate-seo-geo` |
| "Could not load skill files" | Stale cache after a GitHub update | `cd ~/.claude/plugins/marketplaces/ultimate-seo-geo && git pull`, then restart session |
| Plugin enabled but skill not appearing | Known Claude Code bug — `/reload-plugins` sometimes misses new skills ([#35641](https://github.com/anthropics/claude-code/issues/35641)) | Fully restart your Claude session |
| `zsh: no such file or directory: /plugin` | `/plugin` is a Claude Code slash command, not a shell command | Run `claude` first to start a Claude Code session, then type the `/plugin` commands inside it |
| Only some skills downloaded | Incomplete cache clone ([#35989](https://github.com/anthropics/claude-code/issues/35989)) | Delete `~/.claude/plugins/marketplaces/ultimate-seo-geo` and re-clone |

---

## What It Doesn't Do

This skill focuses on organic search and AI search visibility. It does not cover:

- PPC / Google Ads / paid advertising
- Social media management or posting
- General marketing strategy
- Web design or UX (beyond SEO-relevant elements)
- Content writing (it generates briefs and meta tags, not full articles)

---

## Author

Built and maintained by **Myk Pono** — [LinkedIn](https://www.linkedin.com/in/mykolaponomarenko/) · [mykpono.com](https://mykpono.com) · [Lab](https://lab.mykpono.com)

---

## Maintainers

Releases, version alignment, and syncing the plugin skill tree: [RELEASE.md](RELEASE.md).

---

## License

[MIT](LICENSE) — use it, modify it, ship it.
