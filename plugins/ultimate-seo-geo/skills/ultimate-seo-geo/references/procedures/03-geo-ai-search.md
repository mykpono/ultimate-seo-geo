> **Progressive disclosure:** Load this file only when the current task maps to this section (see `SKILL.md` §0). Do not load all procedure files for narrow tasks.

## 3. GEO — AI Search Visibility

GEO = getting content cited by AI engines: Google AI Overviews, AI Mode, ChatGPT Search, Perplexity.

**Primary source for Google:** Google's own guide says optimizing for AI features is still SEO and needs no llms.txt, special schema or chunking (`references/ai-search-geo.md` → Google's Own Guidance). Cite it rather than third-party claims.

### GEO Quick Check (run first — 5 yes/no questions)

| # | Question | If No → Action |
|---|---|---|
| 1 | Are AI crawlers (OAI-SearchBot, PerplexityBot) allowed in robots.txt? | Remove Disallow rules immediately |
| 2 | Does the page answer its target query in the first 60 words? | Move key answer to opening paragraph |
| 3 | Is page content present in raw HTML (not JS-rendered only)? | Implement SSR or pre-rendering |
| 4 | Does the page have a named author with credentials and a publication date? | Add author bio + date to every key page |
| 5 | Do the brand's own pages state its facts, prices and specs in crawlable text? | Add them: brand-scoped fan-out queries look for the official page first |

Any "No" = fix before deeper analysis. All "Yes" → proceed to full GEO Score.

For 2026 platform reach and traffic signal data, see `references/ai-search-geo.md`.

### GEO Audit — Step by Step

1. **Check AI crawler access** — Fetch `/robots.txt`. Confirm the search crawlers OAI-SearchBot, Claude-SearchBot and PerplexityBot are not Disallowed; they build the indexes that AI answers cite. GPTBot and ClaudeBot are training crawlers, so blocking them is a licensing choice, not a visibility defect. Then run `scripts/ai_bot_access.py` on the URL: a firewall or CDN bot rule can refuse a crawler that robots.txt allows. The test cannot use the vendor's IP ranges, so report a refusal as a suspected block and confirm it in the firewall logs before recommending a rule change. Where the site owner can share access logs, run `scripts/ai_bot_logs.py` with `--verify-ips`: logs are the only record of what the real crawlers requested and what the server answered (see `references/crawl-indexation.md` → AI Crawlers in Logs).
2. **Check llms.txt** — Fetch `/llms.txt`. **Google confirmed (June 2026) that Search ignores llms.txt entirely** — it neither helps nor hurts, including in AI Overviews and AI Mode. Absence is **not a finding** and must not be scored; do not claim any Google SEO or Google AI citation benefit. Offer the template in `references/ai-search-geo.md` only if the user has named a non-Google AI engine as a target. Also check for **RSL 1.0 (Really Simple Licensing)** — December 2025 standard backed by Reddit, Yahoo, Medium, Quora, Cloudflare, Akamai, and Creative Commons. Check for a `/rsl.txt` file or RSL `<meta>` tag on key pages. Absence is not a penalty but early adoption signals AI-friendly intent.
3. **Score citability** — For each key page: does the first 40–60 words answer the target query? Self-contained 134–167 word answer blocks? Question-format headings? Pages already optimized for Featured Snippets (§ 7c) have a structural head-start on AI citation.
   - **Measure the structure** with `python scripts/citability_checker.py --url https://example.com/guide --json` (the full report runs it on the audited page). It scores prose walls over 350 words, paragraphs over 120 words, the heading outline and specific figures, and reports whether a lead paragraph starts within the first 60 words. It cannot tell whether a passage answers the query: judge that yourself. Homepages, section fronts and hubs are "not applicable"; run it on article, guide and docs URLs. Its score is shown in the report but not weighted.
   - **Write fixes for readers.** Lead with the answer and split walls because it makes the page clearer; never add text aimed at AI systems (§ 19 rules 10c, 10d).
   - **FAQPage markup routes here.** Since Google withdrew FAQ rich results (May 7, 2026), FAQPage is no longer scored as a Google rich-result opportunity in § 5 — it is scored here, as a Citability signal. Q&A pairs are self-contained question-and-answer blocks, which is the shape AI engines cite. Assess the *content*: does each answer stand alone and directly answer its question? Do not assess the markup for SERP benefit. See § 5 step 6.
   - **Commercial pages need decision content first.** On category, product, comparison and best-of pages, named picks, how-to-choose criteria, pros and cons and who-it-suits come before an FAQ block. Check with `python scripts/decision_content.py URL --json` (display-only); see `references/decision-content.md`.
4. **Check JavaScript rendering** — Fetch raw page source. Key content absent from raw HTML = invisible to AI bots.
   - **Visible-HTML parity for FAQ answers.** Answer text present in JSON-LD but absent from the rendered HTML is a specific instance of this: the markup satisfies a parser while the user and the AI crawler see nothing. `scripts/parse_html.py` and `scripts/article_seo.py` flag this at High on fetched pages. Treat it as a Citability deduction, not a schema error.
   - **Snippet controls.** `scripts/snippet_controls.py` (in the full report as *Usable in AI answers*): `nosnippet`, `max-snippet:0` or `data-nosnippet` keep text out of Google snippets, AI Overviews and AI Mode; `noarchive` keeps a page out of Bing Copilot answers. A crawlable, indexed page can still be unquotable. Removing one is a High-Risk change: confirm it was not set on purpose (licensing, paywall).
   - **Readable by AI agents.** `scripts/agent_readability.py`: buttons, links and form fields with no accessible name cannot be operated by browsing agents or screen readers. Read from raw HTML, so Confidence is Likely.
   - **Hidden instructions to AI systems.** Run `scripts/hidden_instructions.py` on key pages; the full report runs it on the audited page. Instruction-like text hidden from visitors is Critical. It is either a compromise to clean up or spam under Google's policy on manipulating generative AI responses. See `references/ai-search-geo.md` → Hidden Instructions to AI Systems.
5. **Check preferred sources (publisher sites only)** — Run `scripts/preferred_sources_checker.py`. Since the Top Stories carousel went live inside AI Overviews (July 17, 2026), a reader's preferred sources can surface in AI answers on developing-news queries — the only AI-visibility lever the reader controls. Selection is **host-level**: a publication in a subdirectory is structurally ineligible. Report at Info; **skip entirely** on sites that publish no dated news-style content. See `references/ai-search-geo.md` → Preferred Sources.
6. **Map query fan-out** — For the priority queries, list the likely sub-queries (price, specs, comparisons, "official", how-to) and check that a page on the site answers each in its text. Gaps are content to add to existing pages, never one new page per sub-query (scaled content abuse). See `references/ai-search-geo.md` → Query Fan-Out.
7. **Audit brand signals** — Search the brand on YouTube, Reddit, Wikipedia and review sites. ChatGPT's Reddit and Wikipedia citations fell sharply in 2026 while official sources rose, so a missing platform is a target, not automatically the top priority. See `references/ai-search-geo.md` for the data and Wikipedia/Wikidata setup.
8. **Test AI citation presence** — Measure it as a rate, not a single search: AI answers change between runs. Build the prompt set from real buyer questions: the two Search Console query regexes (conversational and question searches), Bing Webmaster AI Performance, customer emails and tickets, competitor reviews, plus the five brand-check prompts (`references/geo-aeo-playbook.md`, which also holds the citation-map process and field tactics, each marked Tested or Reported). Run a fixed set of 10–30 user-phrased prompts at least 5 times per engine, in fresh sessions. Record whether the site was cited and which domains were, then score the runs with `scripts/citation_sampling.py` (95% Wilson intervals). Report an "inconsistent" result as needing more runs, and never call a change real when the intervals overlap. With the answers pasted into the `answer` column, `--facts brand.json` also checks them for wrong brand facts (founding year, HQ, founders, prices, claims) and names the page to correct. Before blaming the engines, check the site agrees with itself: `scripts/claim_values.py URL` lists every number the site's own pages and llms.txt state for one claim (connectors, customers, countries), conflicting compliance wording ("SOC 2 certified") and stray prices. Method: `references/ai-search-geo.md` → Measuring AI Citation Presence.
9. **Output GEO Score** using component weights below.

### GEO Score Components

| Dimension | Weight | Key Checks |
|---|---|---|
| **Citability** | 25% | Answer in first 40–60 words; 134–167 word self-contained blocks; specific stats |
| **Structural Readability** | 20% | H1→H2→H3 hierarchy; question-based headings; tables |
| **Authority & Brand Signals** | 20% | Author bio + credentials; publication date; Wikipedia/Reddit/YouTube presence |
| **Technical Accessibility** | 20% | AI crawlers allowed; SSR; key content in raw HTML |
| **Multi-Modal Content** | 15% | Text + images + video = 78% of cited sources |

**Key insight**: 44.2% of AI citations come from the *first 30%* of content. Restructuring alone can 2× citation rate.

For the Quora, Reddit, influencer, and newsletter outreach playbooks, see `references/ai-search-geo.md` → Tactical Playbooks per Channel.

For Google AI Mode–specific optimization (zero blue links, follow-up queries, Related Questions sections), see `references/ai-search-geo.md` → Platform-Specific Optimization.

For the AI crawler allow/block table, with search / user / training roles (OAI-SearchBot, Claude-SearchBot, PerplexityBot, GPTBot, ClaudeBot, Google-Extended and more), and the llms.txt quick template, see `references/ai-search-geo.md`.

### robots.txt: GEO vs traditional crawl directives

- **GEO guidance applies to AI-named crawlers** (e.g. OAI-SearchBot, Claude-SearchBot, PerplexityBot, GPTBot, ClaudeBot) and to `User-agent: *` rules that effectively block them from important content.
- **Do not** recommend removing **Googlebot/Bingbot** `Disallow` rules used for facets (`/*?`), filtered URLs, pagination, category/author paths, or other intentional crawl hygiene **unless** the user explicitly asks for a crawl-budget or indexation review of those rules.
- `robots_checker.py` focuses on AI crawler status; it does **not** flag facet or low-value-path disallows as errors — do not over-generalize GEO fixes into “remove all Disallow.”

### GEO Finding Example

```
Finding: Key answer buried below fold — target query not answered in first 30% of content
Evidence: "How does [product] work" answered in paragraph 6, ~800 words in.
           44.2% of AI citations come from first 30% of content — this page fails.
Impact: Low AI Overview and Perplexity citation rate for the site's core query.
Fix: Move the direct answer to the opening paragraph. Keep detail further down.
Confidence: Confirmed | Severity: 🟠 High
```

### Citation Demonstration (Evaluator-Optimizer Pattern)

When auditing a page's citation potential, always produce a **before/after citation demonstration** — not just a score. Show the user what an AI-quotable passage from their content would look like:

```
CURRENT (not citable — 340 words, no direct answer in first 30%)
  "Psilocybin has been the subject of considerable scientific investigation in recent
  years, with researchers from leading institutions exploring its..."

REWRITTEN (citable — 148 words, direct answer in first sentence, source attributed)
  "Psilocybin produces psychedelic effects by binding to serotonin 5-HT2A receptors
  in the brain, temporarily altering perception and cognition (Johns Hopkins Center
  for Psychedelic Research, 2024). Effects last 4–6 hours at typical doses of
  10–30 mg. A 2023 JAMA Psychiatry meta-analysis of 11 RCTs found response rates
  of 57–80% for treatment-resistant depression."

WHY IT'S CITABLE: Self-contained (148 words, within 134–167 target), direct answer
first, specific numeric stat, dated institutional source — exactly what AI systems
prefer for citation inclusion.
```

This concrete demonstration is more actionable than a score alone.

→ See `references/ai-search-geo.md` (full platform data, brand correlation, Wikipedia/Wikidata setup, Passage Indexing, Princeton GEO research techniques, content type citation share, AI monitoring tools, platform source selection factors) | See `references/entity-optimization.md` (47-signal entity checklist, AI Entity Resolution Test, Knowledge Graph guide) | Run `scripts/robots_checker.py` Run `scripts/entity_checker.py` Run `scripts/llms_txt_checker.py` Run `scripts/social_meta.py`

