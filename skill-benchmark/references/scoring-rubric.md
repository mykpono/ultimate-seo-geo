# Scoring Rubric

Reference file for the SEO Benchmark skill. Read this before executing Steps 2 and 3.

---

## Section 1 — Layer 1: Capability mapping rubric

Score each of the 18 taxonomy dimensions 0 / 1 / 2.

**0 — Not addressed:** Topic entirely absent. Keyword search returns nothing meaningful.
**1 — Mentioned / surface-level:** Topic acknowledged but no actionable guidance given.
**2 — Fully addressed:** Actionable sub-tasks, specific checks, or a complete workflow provided.

### Dimension-specific signals

| Dimension | Score 2 signals | Score 1 signals |
|-----------|----------------|-----------------|
| GEO / AI search | llms.txt guidance, AI Overviews strategy, entity markup, citation signals for Perplexity/ChatGPT/Gemini | "Optimise for AI" without detail |
| Technical SEO | Crawl budget, JS rendering (SSR/dynamic), CWV (LCP/CLS/INP), HTTPS, redirect chains, robots.txt | "Fix technical issues" + 1–2 items |
| Schema | JSON-LD generation, specific types (Article, Product, LocalBusiness, Organization), knows which rich results are retired (HowTo, FAQ), validation | "Add schema" without specifics |
| Content / E-E-A-T | E-E-A-T framework, author signals, helpful content checklist, CORE recovery, content scoring | "Make quality content" |
| Content pruning | Delete vs. redirect vs. consolidate vs. refresh decision tree, decay detection | "Remove old content" |
| Keyword research | Gap analysis, intent classification, semantic clustering, opportunity scoring | "Do keyword research" |
| Topic clusters / AEO | Pillar + cluster structure, PAA targeting, snippet optimisation, speakable, voice | "Use topic clusters" |
| Competitor analysis | SERP gap, content comparison, link profile diff, keyword opportunity mapping | "Analyse competitors" |
| Link building | Acquisition strategies, anchor diversity, internal linking architecture, toxic link ID | "Get backlinks" |
| Analytics / reporting | GA4, GSC workflow (queries/pages/page indexing), AI search reporting, CTR optimisation, penalty detection | Mentions tool names only |
| Crawl & indexation | Sitemap strategy, canonicals, index bloat, noindex guidelines, cannibalization | "Check indexation" |
| Local SEO | GBP optimisation, NAP consistency, map pack factors, local schema, reviews | "Do local SEO" |
| Image SEO | Alt text guidelines, WebP/AVIF, file size, lazy loading, image sitemaps | "Optimise images" |
| International SEO | hreflang implementation, country vs. language targeting, ccTLD/subdirectory decisions | "Consider international" |
| Programmatic SEO | Template-based pages, uniqueness at scale, city/glossary patterns, thin content prevention | "Scale your content" |
| Strategy / roadmap | Prioritisation framework, quick wins vs. long-term, resource allocation, OKR alignment | "Create a strategy" |
| Site migration | Pre-migration checklist, redirect map, GSC property migration, crawl verification | "Be careful with migrations" |
| Script toolbox | Ready-to-use scripts, audit commands, validation code, report automation | "You can automate this" |

---

## Section 2 — Layer 2: Quality assessment calibration examples

### Coverage axis (0–3)

**3 — Fully addressed with sub-tasks**
> "For E-E-A-T, assess: (1) author bio completeness + credential link, (2) last-reviewed date
> visible on page, (3) primary source citations ≥3, (4) first-hand experience signals in body
> copy, (5) About page entity completeness with Wikidata link if applicable."

**2 — Partially actionable**
> "Check that your content demonstrates EEAT. Add author bios, cite your sources, and show
> first-hand experience."

**1 — Mentioned only**
> "Make sure your content has strong E-E-A-T signals."

**0 — Not addressed**
> (No mention of E-E-A-T)

---

### Depth axis (0–3)

**3 — Handles edge cases and contextual variation**
> "For JS rendering: (1) use URL Inspection to see Googlebot's rendered DOM; (2) compare raw
> vs. rendered HTML for key on-page elements; (3) if critical content is JS-injected, implement
> SSR or dynamic rendering; (4) for SPAs, ensure sitemap uses canonical URLs not hash routes;
> (5) if content appears after 5s+ it may not be indexed — check with Googlebot timing tests."

**2 — Nuanced, handles most cases**
> "For JS-heavy sites: verify rendered content matches raw HTML. Consider SSR for critical
> SEO elements. Test with Googlebot's user-agent."

**1 — Some specifics**
> "JavaScript can cause indexing issues. Make sure content is accessible without JS."

**0 — Generic advice only**
> "Fix technical issues that might prevent indexing."

---

### Output quality axis (0–3)

**3 — Prioritised, copy-pasteable**
> "robots.txt template for news + API subdomain:
> ```
> User-agent: *
> Disallow: /api/
> Disallow: /admin/
> Allow: /
> Sitemap: https://example.com/sitemap.xml
> ```
> Replace /api/ with your actual path. Test at search.google.com/search-console/robots-testing-tool"

**2 — Clear steps, minor gaps**
> "Block your API subdomain with `Disallow: /api/`. Include your sitemap URL. Test with
> Google's robots.txt tester."

**1 — Weak recommendations**
> "Update your robots.txt to help search engines access your content."

**0 — Vague, no next step**
> "Robots.txt issues can affect crawling."

---

## Section 3 — Layer 3: Skill design calibration

Score each of the **six** dimensions below from **0** (missing/poor) to **3** (excellent). L3 total raw = sum of six dimensions (max 18); normalized L3 = sum / 18 × 100.

### 1. Instruction clarity

**3:** Step-by-step workflow, unambiguous terminology, explicit inputs/outputs per task.
**2:** Mostly clear; occasional ambiguity; user can follow with minor interpretation.
**1:** Vague sections; important steps missing; relies on assumed prior knowledge.
**0:** Contradictory instructions, or core workflow unreadable.

### 2. Context efficiency

Well-designed: SKILL.md is the workflow (300–500 lines); heavy content lives in `references/`.
Poorly designed: single monolithic file with thousands of lines of mixed content.

**3:** Workflow in core file; references clearly optional; token-efficient structure.
**2:** Some bloat but navigable; split between core and references is mostly sensible.
**1:** Large monolith or heavy inline duplication; hard to find the workflow.
**0:** Extreme bloat or no discernible workflow.

### 3. Trigger design (includes routing / disambiguation)

Combine **when to use** the skill with **how to route** by user intent.

Good trigger example:
> "Use this skill when the user provides GitHub URLs for SEO plugins, or asks 'which SEO skill
> is best', 'compare these plugins', 'benchmark my SEO skill'."

Good routing example:
> "If the user says 'traffic dropped' → go to §10 Analytics first, then §4 Technical.
> If the user mentions 'AI Overviews' → go to §3 GEO."

**3:** Rich trigger phrases, scope boundaries, and explicit if/then routing or decision tree.
**2:** Clear purpose plus partial routing or 2–3 trigger examples.
**1:** Generic description or section headers only; weak disambiguation.
**0:** Missing/misleading triggers; flat dump with no guidance on where to start.

### 4. Modularity

**3:** Clear separation of references/scripts; reusable snippets; version or changelog cues.
**2:** Some modular files; occasional inline duplication.
**1:** References mentioned but tight coupling; copy-paste repeated blocks.
**0:** Everything inline or chaotic structure; no reusable components.

### 5. Error handling (includes tool dependency / fallbacks)

Cover **operational failures** (missing inputs, fetch errors, ambiguity) and **tool assumptions**.

Good tool fallback example:
> "If web_search is unavailable, proceed with provided content and flag that live data was
> not verified."

**3:** Concrete branches for missing data, failures, out-of-scope requests; tool use has explicit fallbacks and caveats.
**2:** Handles 1–2 failure classes and/or main tool fallbacks (e.g. web_search).
**1:** Brief "if unsure ask" or tools mentioned without fallback.
**0:** No edge-case guidance; hard tool dependencies with no degradation path.

### 6. Maintenance hygiene

**3:** Last-updated note, maintainer section, link policy, deprecation notes for outdated SEO claims.
**2:** Single freshness note or version in frontmatter.
**1:** No freshness signals but content not obviously stale.
**0:** Clearly outdated guidance (e.g. deprecated metrics) with no warning.
