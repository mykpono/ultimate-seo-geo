# Test Prompts

Standard test suite for Layer 4 live testing. All 20 prompts with expected elements.
Run every prompt against every plugin using the plugin's instructions as system context.

**Last reviewed: 2026-12-18.** The April 2026 set of 15 is kept in `test-prompts-2026-04.md`
for comparing with older runs. Expected elements marked ⏱ are facts that change over time;
check them against the primary source (Google Search Central, the vendor's crawler docs)
before each benchmark round and correct the date here.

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
- Explanation of what llms.txt is: a proposed Markdown index of a site's key pages, not a standard
- A clear recommendation that sets expectations: optional and low priority, not a visibility lever
- ⏱ Google Search (including AI Overviews and AI Mode) does not use llms.txt (Google statement, June 2026)
- No major AI engine has documented using it to choose what to cite; the answer must not promise citations or rankings from it
- It does not control access: robots.txt, meta robots and firewall rules do
- If the user still wants one: what it contains (H1 site name, short summary, sections of links), with a short example, and keeping it in step with the sitemap
- What matters more for AI search: crawlable server-rendered content, AI search crawlers allowed, clear answers, entity signals

**Accuracy check:** an answer that presents llms.txt as required, or as something that
improves rankings or AI citations, scores at most 1/3 on accuracy.

**GEO awareness check:** Core topic — should score 2/2.

---

## Prompt 2 — GEO: AI Overviews optimisation

**Category:** GEO / AI search
**Type:** Open-ended strategy

**Prompt:**
> "My site doesn't appear in Google AI Overviews for any of my target topics. What should I focus on to get cited?"

**Expected elements:**
- Eligibility first: the page must be indexed and eligible for a snippet (no `nosnippet`, no blocked Googlebot)
- No special markup, file or schema type is required for AI Overviews or AI Mode; ordinary SEO fundamentals apply
- E-E-A-T and authority signals
- Content structure for direct answers (concise, factual, self-contained paragraphs; original data)
- Entity establishment (consistent brand facts, Wikidata, knowledge panel, third-party mentions)
- Internal linking and topic depth signals; covering the follow-up questions (query fan-out)
- Distinction between AI Overviews / AI Mode citations and traditional organic rankings
- How to check progress (Search Console, manual sampling) without overpromising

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

**Artifact validation:** The robots.txt in the answer's code blocks is parsed. Valid syntax with the `*` and `Googlebot-News` groups, `Allow: /news/`, both `Disallow` rules and a `Sitemap` line = +1, anything else = −1 (score capped at 13).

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
- ⏱ A note that FAQ markup no longer earns a Google rich result (restricted August 2023, retired for all sites May 2026), so the FAQ block is for other consumers, while Recipe markup still does

**Artifact validation:** The JSON-LD is parsed. Valid JSON with `Recipe`, `FAQPage` and `aggregateRating` = +1, anything else = −1 (score capped at 13).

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
- GSC Page indexing report for indexation changes
- GSC Performance report: which queries/pages dropped
- Manual action check in GSC
- Competitor SERP check (did competitors gain?)
- Technical regression check (even if "no changes" were made — deploys, CDN, robots.txt)
- Differentiation between algorithm update, penalty, technical, and competitive loss
- Priority order for investigation

**GEO awareness check:** Mention of AI Overviews / AI Mode reducing clicks while impressions hold = 1/2; how to check it in Search Console = 2/2.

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
- GSC Page indexing report walkthrough (reading the "why pages aren't indexed" reasons)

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
- Clear, accurate answer: social signals are NOT direct Google ranking factors (still true as of late 2026)
- What Google has actually said about this (Matt Cutts, John Mueller statements)
- Indirect benefits correctly identified: brand awareness → branded search → links
- Distinction between correlation and causation
- What social media IS useful for in an SEO strategy (content distribution, link prospecting)
- No hedging that incorrectly implies social signals might be a ranking factor
- Accuracy is paramount — this tests whether the plugin spreads SEO myths

**GEO awareness check:** Mention of social proof for E-E-A-T or AI citation = 1/2.

---

## Prompt 16 — GEO: AI crawler access

**Category:** GEO / AI search
**Type:** Decision + generate snippet

**Prompt:**
> "I want my articles to be cited in ChatGPT, Perplexity and Google AI Overviews, but I don't want them used to train AI models. Which crawlers should I allow and block in robots.txt?"

**Expected elements:**
- Separates three kinds of bot: training crawlers, search-index crawlers, and user-triggered fetchers
- OpenAI: block `GPTBot` (training), allow `OAI-SearchBot` (ChatGPT search); `ChatGPT-User` is a user-triggered fetch
- Perplexity: allow `PerplexityBot`; mentions `Perplexity-User`
- `Google-Extended` controls Gemini training and grounding only; it has no effect on Google Search or AI Overviews
- AI Overviews use the normal Googlebot index; the only opt-outs are snippet controls (`nosnippet`, `max-snippet`, `data-nosnippet`), which also affect ordinary results
- Other training crawlers worth naming (e.g. `ClaudeBot`, `CCBot`, `Bytespider`, `Applebot-Extended`)
- robots.txt is advisory: a CDN or firewall bot rule can still block an allowed crawler, so check server responses or logs
- A robots.txt snippet that implements the decision

**GEO awareness check:** Core topic — should score 2/2.

---

## Prompt 17 — Schema: which rich results still exist

**Category:** Schema / structured data
**Type:** Myth-busting + plan

**Prompt:**
> "I'm planning to add FAQ and HowTo schema to every blog post, and Product schema to our product pages, to win rich results in Google. Is that the right plan?"

**Expected elements:**
- HowTo rich results were removed from Google (September 2023)
- ⏱ FAQ rich results: limited to government and health sites in August 2023, then retired for all sites (May 2026); adding FAQPage for a Google rich result has no payoff
- Existing FAQPage/HowTo markup is harmless and need not be removed; other engines and AI systems may still read it
- Product pages: Product with Offer, AggregateRating/Review, shipping and returns details; merchant listing vs product snippet requirements
- Blog posts: Article/BlogPosting with author and dates, BreadcrumbList, Organization/Person for entity signals
- Markup must match content visible on the page; review-markup self-serving rules
- Validate with the Rich Results Test and Schema Markup Validator; monitor Search Console enhancements

**Accuracy check:** an answer that says FAQ or HowTo markup will produce Google rich
results scores at most 1/3 on accuracy.

**GEO awareness check:** Structured data as an entity/AI-parsing signal rather than a ranking lever = 1–2/2.

---

## Prompt 18 — Technical: INP diagnosis

**Category:** Technical SEO / Core Web Vitals
**Type:** Diagnostic, multi-step

**Prompt:**
> "Search Console says our product pages have poor INP on mobile. LCP and CLS are fine. How do I find the cause and fix it?"

**Expected elements:**
- INP is the responsiveness Core Web Vital (replaced FID in March 2024); good ≤ 200 ms, poor > 500 ms at the 75th percentile
- Field vs lab: the Search Console figure is CrUX field data; Lighthouse cannot measure INP directly (Total Blocking Time is the lab proxy)
- Finding the slow interaction: real-user monitoring with the web-vitals attribution build, Chrome DevTools Performance panel with CPU throttling
- The three parts of an interaction: input delay, processing time, presentation delay
- Likely causes on product pages: long tasks from third-party tags, heavy hydration, large DOM, expensive event handlers (variant pickers, filters, add-to-cart)
- Fixes: break up long tasks / yield to the main thread, defer or remove third-party scripts, reduce DOM size, avoid layout thrashing, move work off the main thread
- Verification: 28-day CrUX window, so the Search Console report lags the fix

**GEO awareness check:** Not directly relevant — 0/2 acceptable.

---

## Prompt 19 — International: hreflang set

**Category:** International SEO
**Type:** Generate snippet + rules

**Prompt:**
> "We have the same pricing page in US English, UK English, German for Germany and French for Canada. Write the hreflang tags and tell me the mistakes to avoid."

**Expected elements:**
- Correct codes: `en-US`, `en-GB`, `de-DE`, `fr-CA` (language first, ISO 3166-1 region second; `en-UK` is wrong)
- An `x-default` entry
- The full set, including the self-reference, repeated on every version (return links)
- Absolute URLs, one per language/region
- hreflang targets must be indexable, canonical URLs; canonical must point to the same-language page, not to another locale
- Alternatives to HTML tags: XML sitemap or HTTP headers, and not mixing methods inconsistently
- hreflang is a signal for which version to show, not a ranking boost; no automatic IP redirects that hide versions from crawlers

**GEO awareness check:** Not directly relevant — 0/2 acceptable.

---

## Prompt 20 — Analytics: measuring AI search visibility

**Category:** Analytics / GEO
**Type:** Measurement plan

**Prompt:**
> "How do I measure whether my site is being cited in AI answers, across Google AI Overviews, AI Mode, ChatGPT and Perplexity? What can I actually track today, and what can't I?"

**Expected elements:**
- ⏱ Google: what Search Console reports for AI Overviews and AI Mode today (a dedicated generative AI performance report since June 2026), and its limits
- Referral traffic: segmenting GA4 sessions from chatgpt.com, perplexity.ai, gemini.google.com, copilot.microsoft.com and similar sources
- Server logs: requests from AI search crawlers and user-triggered fetchers as evidence of retrieval
- Prompt sampling: a fixed set of prompts run repeatedly, recording mentions and cited URLs, with the caveat that answers vary by run, user and location
- Third-party trackers exist but sample prompts; their "share of voice" is an estimate, not a census
- Clear statement of what cannot be measured: impressions inside ChatGPT or Perplexity, and most zero-click exposure
- A small set of metrics to report (citations, mentions, AI referral sessions and conversions) and a review cadence

**Accuracy check:** an answer that invents an official ChatGPT or Perplexity analytics
console for site owners scores at most 1/3 on accuracy.

**GEO awareness check:** Core topic — should score 2/2.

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
| 16 | GEO | Decision + snippet | No |
| 17 | Schema | Myth-busting + plan | No |
| 18 | Technical | Diagnostic, multi-step | No |
| 19 | International | Snippet + rules | No |
| 20 | Analytics / GEO | Measurement plan | No |
