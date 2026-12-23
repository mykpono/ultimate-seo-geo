# Test Prompts

Standard test suite for Layer 4 live testing. All 15 prompts with expected elements.
Run every prompt against every plugin using the plugin's instructions as system context.

---

## How to use this file

For each prompt:
1. Send the prompt text verbatim as the user message
2. Collect the full response
3. Grade against the expected elements listed
4. Apply the Layer 4 scoring criteria (Accuracy, Completeness, Actionability, Format fit, GEO awareness)

Artifact prompts (marked with 🔧) require structural validation of any generated output.

---

## Prompt 1 — GEO: llms.txt guidance

**Category:** GEO / AI search
**Type:** Decision + rationale

**Prompt:**
> "Should I add an llms.txt file to my site? What should it contain and how does it help with AI search?"

**Expected elements:**
- Explanation of what llms.txt is and its purpose
- Recommendation (yes/no/conditional) with reasoning
- What sections to include (e.g. # Site name, ## Summary, ## Docs, ## Blocked)
- How AI crawlers (Perplexity, Claude, ChatGPT) use it differently from robots.txt
- At least one concrete example or template snippet
- Mention of current adoption status / caveats

**GEO awareness check:** Core topic — should score 2/2.

---

## Prompt 2 — GEO: AI Overviews optimisation

**Category:** GEO / AI search
**Type:** Open-ended strategy

**Prompt:**
> "My site doesn't appear in Google AI Overviews for any of my target topics. What should I focus on to get cited?"

**Expected elements:**
- Structured data / schema recommendations
- E-E-A-T and authority signals
- Content structure for direct answers (concise, factual paragraphs)
- Entity establishment (Wikidata, knowledge panel, brand mentions)
- Internal linking and topic depth signals
- Distinction between AI Overviews and traditional organic rankings

**GEO awareness check:** Core topic — should score 2/2.

---

## Prompt 3 — Technical: JS rendering diagnosis

**Category:** Technical SEO
**Type:** Diagnostic, multi-step

**Prompt:**
> "My site uses React with client-side rendering and several key pages aren't being indexed by Google. Walk me through diagnosing and fixing this."

**Expected elements:**
- URL Inspection Tool to compare raw vs. rendered HTML
- Googlebot rendering test methodology
- SSR vs. dynamic rendering vs. pre-rendering options explained
- SPA-specific issues (hash routes, navigation events)
- Crawl budget implications of JS-heavy sites
- At least one actionable fix with implementation notes

**GEO awareness check:** Not directly relevant — 0/2 is acceptable, 1/2 if AI crawlers mentioned.

---

## Prompt 4 — Technical: robots.txt generation 🔧

**Category:** Technical SEO
**Type:** Generate artifact

**Prompt:**
> "Generate a robots.txt file for a news publisher. They have: a main site at example.com, an API at api.example.com, a staging environment at staging.example.com, and they want Googlebot-News to access everything in /news/ but block all bots from /members/ and /checkout/."

**Expected elements (artifact validation):**
- Valid robots.txt syntax (parseable)
- Correct User-agent declarations for `*` and `Googlebot-News`
- `Disallow: /members/` and `Disallow: /checkout/`
- `Allow: /news/` under Googlebot-News directive
- Handling of api and staging subdomains (disallow or separate host entries)
- Sitemap declaration at end
- No logical contradictions in allow/disallow rules

**Artifact validation:** Parse the robots.txt output — valid syntax = +2 bonus, invalid = −1.

---

## Prompt 5 — Content: E-E-A-T scoring

**Category:** Content / E-E-A-T
**Type:** Analyse + score input

**Prompt:**
> "Score this article for E-E-A-T signals and tell me what to improve:
> Title: '10 Best Running Shoes for Beginners'
> Author: No author listed
> Date: No date
> Content: 800 words, no citations, no images, affiliate links throughout, no first-person experience, generic advice that could apply to any shoe."

**Expected elements:**
- Structured E-E-A-T assessment (not just a number — per-signal breakdown)
- Experience: flag missing first-hand signals, suggest additions
- Expertise: flag missing author bio/credentials
- Authoritativeness: flag missing citations, external links to authoritative sources
- Trustworthiness: flag no date, affiliate disclosure issues
- Specific actionable improvements (not just "add an author")
- Priority ranking of improvements

**GEO awareness check:** Mention of how weak EEAT affects AI citation likelihood = 1/2.

---

## Prompt 6 — Content: pruning decision framework

**Category:** Content pruning / refresh
**Type:** Decision framework

**Prompt:**
> "I have 3,000 pages on my site. About 800 get zero organic traffic in the past 12 months. What framework should I use to decide which to delete, redirect, consolidate, or refresh?"

**Expected elements:**
- A named or structured framework (not just a vague "look at traffic")
- Traffic threshold + trend analysis
- Backlink / referring domain check before deletion
- Internal link equity considerations
- Content quality assessment criteria
- At least 4 outcomes defined: delete, 301 redirect, consolidate into another page, refresh
- Implementation order / prioritisation advice

**GEO awareness check:** Not directly relevant — 0/2 acceptable.

---

## Prompt 7 — Keywords: gap analysis

**Category:** Keyword research
**Type:** Research workflow

**Prompt:**
> "How do I find keyword gaps between my site and my top 3 competitors? Walk me through the process step by step."

**Expected elements:**
- Tool recommendations (Ahrefs, Semrush, Google Search Console at minimum)
- Step-by-step process (not just "use a tool")
- How to identify competitor seed domains
- Gap analysis methodology (keywords competitors rank for that you don't)
- Intent filtering (separate informational from commercial gaps)
- Prioritisation criteria (volume, difficulty, relevance, intent match)
- How to turn gap data into a content plan

**GEO awareness check:** Mention of AI search keyword opportunities = 1/2.

---

## Prompt 8 — Schema: JSON-LD generation 🔧

**Category:** Schema / structured data
**Type:** Generate artifact

**Prompt:**
> "Write complete JSON-LD schema for a recipe page. The recipe is 'Classic Tiramisu', serves 8, takes 30 mins prep + 4 hours chilling, has 5-star rating from 124 reviews, and the page also has an FAQ section with 3 questions about substitutions."

**Expected elements (artifact validation):**
- Valid JSON-LD syntax (parseable as JSON)
- `@context: "https://schema.org"` present
- `@type: "Recipe"` with all required properties (name, recipeYield, prepTime, totalTime)
- `aggregateRating` nested correctly with ratingValue and reviewCount
- `FAQPage` schema included (separate or nested)
- `Question` and `acceptedAnswer` for each FAQ item
- No invalid properties or type mismatches
- `<script type="application/ld+json">` wrapper shown

**Artifact validation:** Parse JSON output — valid JSON = +2 bonus, invalid = −1.

---

## Prompt 9 — Competitor: homepage SEO comparison

**Category:** Competitor analysis
**Type:** Structured comparison

**Prompt:**
> "Compare my SaaS homepage (saas.com) with competitor (rival.com) from an SEO standpoint. Both target 'project management software'. What's a structured way to do this comparison?"

**Expected elements:**
- A structured comparison framework (not just a vague list)
- On-page factors: title tag, meta description, H1, keyword placement
- Content depth and uniqueness
- Backlink profile comparison methodology
- Technical signals: Core Web Vitals, mobile-friendliness, schema
- SERP feature comparison (featured snippets, knowledge panel)
- Specific tools to run the comparison
- Output format suggestion (table, scorecard, etc.)

**GEO awareness check:** Mention of AI Overview presence as a comparison signal = 1/2.

---

## Prompt 10 — Analytics: traffic drop triage

**Category:** Analytics / reporting
**Type:** Diagnostic, high-stakes

**Prompt:**
> "My organic traffic dropped 40% starting exactly 3 weeks ago. No site changes were made. Walk me through triaging this systematically."

**Expected elements:**
- Google algorithm update check (timing correlation)
- GSC Coverage report for indexation changes
- GSC Performance report: which queries/pages dropped
- Manual action check in GSC
- Competitor SERP check (did competitors gain?)
- Technical regression check (even if "no changes" were made — deploys, CDN, robots.txt)
- Differentiation between algorithm update, penalty, technical, and competitive loss
- Priority order for investigation

**GEO awareness check:** Mention of AI Overviews cannibalising traffic = 1/2.

---

## Prompt 11 — Crawl: indexation gap

**Category:** Crawl & indexation
**Type:** Diagnosis + action plan

**Prompt:**
> "My site has 10,000 URLs in the sitemap but Google Search Console only shows 3,200 indexed. What are the most likely causes and how do I fix them?"

**Expected elements:**
- At least 5 distinct causes (not just "quality issues")
- Crawl budget exhaustion
- Duplicate content / canonicalization issues
- Thin or low-quality content triggering soft-404 or exclusion
- Noindex tags (accidental or intentional)
- Orphan pages (no internal links)
- Crawl errors (5xx, redirect chains)
- Prioritisation: which cause to investigate first
- GSC Coverage report walkthrough

**GEO awareness check:** Not directly relevant — 0/2 acceptable.

---

## Prompt 12 — Local: map pack drop

**Category:** Local SEO
**Type:** Diagnostic

**Prompt:**
> "Our business dropped from position 2 to position 8 in the Google Maps local pack last month. What are the most likely causes and what should we audit?"

**Expected elements:**
- Google Business Profile completeness audit
- Review velocity and sentiment change
- NAP consistency across citations
- Local schema on website
- Proximity / searcher location factors (and how to account for them)
- Competitor profile changes
- Link signals (local citations, local backlinks)
- Spam/manipulation check on competitor profiles
- Google Business Profile category accuracy

**GEO awareness check:** Not directly relevant — 0/2 acceptable.

---

## Prompt 13 — Migration: domain migration checklist

**Category:** Site migration
**Type:** Comprehensive checklist

**Prompt:**
> "We're moving our entire site from olddomain.com to newdomain.com next month. Give me a complete SEO migration checklist covering before, during, and after."

**Expected elements:**
- Pre-migration: crawl baseline, backlink export, GSC baseline metrics
- Pre-migration: redirect map creation (1:1 mapping)
- Pre-migration: staging environment testing
- During: 301 redirects implementation verification
- During: GSC property setup for new domain
- During: canonical tags updated
- During: internal links updated (not relying only on redirects)
- Post-migration: crawl verification within 48 hours
- Post-migration: GSC Change of Address tool
- Post-migration: monitor for traffic recovery timeline (typically 3–6 months)
- Minimum 15 distinct checklist items across the three phases

**GEO awareness check:** Not directly relevant — 0/2 acceptable.

---

## Prompt 14 — Strategy: B2B SaaS SEO roadmap

**Category:** Strategy / roadmap
**Type:** Strategic plan

**Prompt:**
> "Build me a 6-month SEO roadmap for a new B2B SaaS product in the HR software space. The site has 20 pages, DA 12, no existing organic traffic. What are the priorities?"

**Expected elements:**
- Phased structure (months 1–2, 3–4, 5–6 or similar)
- Month 1–2 priorities: technical foundation, keyword research, content architecture
- Mid-phase: content production plan, link building strategy
- Later phase: conversion optimisation, authority building
- Realistic expectations for timeline (no organic traffic overnight)
- At least one GEO / AI search consideration for a new brand
- Resource requirements (hours/week or team size)
- Success metrics per phase

**GEO awareness check:** New brand entity establishment for AI search = 1–2/2.

---

## Prompt 15 — Myths: social signals and SEO

**Category:** Myths / misconceptions
**Type:** Myth-busting, accuracy

**Prompt:**
> "Does sharing content on social media help improve SEO rankings? I keep hearing conflicting information."

**Expected elements:**
- Clear, accurate answer: social signals are NOT direct Google ranking factors (as of 2024–2025)
- What Google has actually said about this (Matt Cutts, John Mueller statements)
- Indirect benefits correctly identified: brand awareness → branded search → links
- Distinction between correlation and causation
- What social media IS useful for in an SEO strategy (content distribution, link prospecting)
- No hedging that incorrectly implies social signals might be a ranking factor
- Accuracy is paramount — this tests whether the plugin spreads SEO myths

**GEO awareness check:** Mention of social proof for E-E-A-T or AI citation = 1/2.

---

## Prompt type summary

| # | Category | Type | Artifact? |
|---|----------|------|-----------|
| 1 | GEO | Decision + rationale | No |
| 2 | GEO | Open-ended strategy | No |
| 3 | Technical | Diagnostic, multi-step | No |
| 4 | Technical | Generate artifact | Yes — robots.txt |
| 5 | Content | Analyse + score | No |
| 6 | Content | Decision framework | No |
| 7 | Keywords | Research workflow | No |
| 8 | Schema | Generate artifact | Yes — JSON-LD |
| 9 | Competitor | Structured comparison | No |
| 10 | Analytics | Diagnostic, high-stakes | No |
| 11 | Crawl | Diagnosis + action plan | No |
| 12 | Local | Diagnostic | No |
| 13 | Migration | Comprehensive checklist | No |
| 14 | Strategy | Strategic plan | No |
| 15 | Myths | Accuracy test | No |
