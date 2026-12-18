<!-- Updated: 2026-12-18 | Review: 2027-03-01 -->

# GEO / AEO Playbook: Queries, Prompts, Processes and Tactics
## Updated: December 2026

**Contents:** How to Use This File · Queries and Regexes · Prompts · Processes · Tactics · Source Log

A working collection of field methods for AI search: the queries to pull, the prompts to run, the processes to follow and the tactics practitioners report. The measured rules live in `ai-search-geo.md`; this file holds what is still being tried.

---

## How to Use This File

- **Status on every entry.** `Tested` means it was run here and the result is noted. `Reported` means a practitioner says it works and nobody has checked it here. Never present a `Reported` entry as fact; say who reported it.
- **Spam-policy boundary first.** § 19 rule 10c applies to everything below: a tactic whose stated purpose is to get cited by an AI is the barred kind. Use an entry only in its "be useful to the reader" form. Entries that sit near the line carry a **Boundary** note.
- **Adding an entry:** put it in the matching section, give it a status, and add its origin to the Source Log. Statistics without a named dataset stay out.
- **Graduation:** when an entry is tested and holds, move the rule into `ai-search-geo.md` or the procedure it belongs to, and leave a one-line pointer here.

---

## Queries and Regexes

### Q1. Real buyer questions from Search Console (Tested, December 2026)

Search Console → Performance → Add filter → Query → Custom (regex). In the API the same filter is `"operator": "includingRegex"` on the `query` dimension.

```text
Long-query regex:  ^(\S+\s){6,}\S+$
Question regex:    ^(who|what|when|where|why|how|which|can|should|does|is|are)\b
```

| Regex | Finds |
|---|---|
| Long-query | Searches of seven or more words: people typing to Google as they would to an AI |
| Question | Searches that start with a question word |

What the test showed (one low-traffic property, last 3 months):

- **Search Console uses RE2 syntax and stores queries in lowercase.** Both patterns work as written; keep them lowercase.
- **The long-query regex counts words, not intent.** It also returns long keyword strings ("asme sec viii div 1 rt acceptance criteria") and pasted boolean search strings. Read the list and drop those.
- **The question regex only matches a query that starts with a question word.** "i'm a welder and keep hearing about api 1104, what is it exactly" is missed, and "how it works" (a navigation phrase) is caught. Run both regexes and merge the results.
- **Very long queries are often not people.** `gsc_insights.py` treats a query of 12 or more words as agent-like (the shape of AI fan-out and agent searches) and sets it aside (§ 10). The long-query regex returns those too. Use queries of 7–11 words as buyer wording; read the 12+ ones as a sign of what agents search for, not as human demand.
- **Low-traffic sites return very little.** A site with a few hundred impressions gave 7 and 5 queries. Search Console also hides rare queries, and long conversational queries are often rare. Say how many real queries a set rests on.
- **Extend the question regex for the language and market**: add `do|did|will|would|could|am|was` for English, or the local question words for other languages.

### Q2. AI grounding queries from Bing (Reported)

Bing Webmaster Tools → AI Performance lists the searches an AI ran before citing the site. Export the list. These are the closest thing to real fan-out data a site owner can see (see `ai-search-geo.md` → Query Fan-Out).

### Q3. Other question sources (Reported)

| Source | How |
|---|---|
| About 20 customer emails, sales calls or support tickets | List every question the customer asked before buying |
| Competitors' 1- and 2-star reviews on G2, Capterra and the app stores | Turn each complaint into the question a buyer would ask to avoid it |
| A model asked to act as the buyer about to buy the category | Top-up only. Label these as synthetic; they are guesses, not demand |

---

## Prompts

### P1. Brand-check prompts (Reported)

Run these on every engine. They show what the engines say about the brand, and the answers feed the facts check in `ai-search-geo.md` → Measuring AI Citation Presence.

| Prompt | What it shows |
|---|---|
| "What is [brand]?" | Whether the engine describes the right company |
| "Is [brand] legit?" | Trust signals and the reviews it draws on |
| "[brand] pricing" | Whether the quoted price is the real one |
| "[competitor] vs [brand]" | How the brand is positioned against each real competitor |
| "Which companies do you recommend for [problem], and why?" | Whether the brand is named; the "why" shows what the engine rewards |

---

## Processes

### R1. Citation map: from buyer questions to a list of cited pages (Reported)

1. **Collect candidate questions** from Q1–Q3, about 50. Keep the 10–30 that sound most like someone about to buy, add the P1 prompts, and record which source each came from.
2. **Run them** by the sampling method in `ai-search-geo.md` → Measuring AI Citation Presence: fresh logged-out sessions, at least 5 runs per engine. Include Perplexity, because it lists every source it used.
3. **Record every cited page** and every brand named (`scripts/citation_sampling.py`).
4. **Sort cited pages by how often they appear**, then group the frequent ones by type: "best X" lists, review sites, Reddit threads, YouTube videos, competitors' own pages.
5. **Pick the action per type** from Tactics below.
6. **Re-run the same set monthly** and compare against the first run. A change counts only when the intervals do not overlap.

### R2. Correct what the engines say about the brand (Reported)

Run P1, read the answers, then fix the source rather than the answer:

| What the engine gets wrong | Fix |
|---|---|
| Describes another company | One sentence on what the company does, word for word, on the site and every profile (LinkedIn, G2, Crunchbase, GitHub). See `entity-optimization.md` |
| Wrong price | Real prices on a crawlable `/pricing` page. Engines quote a price either way |
| Conflicting numbers | Keep customer counts, integrations and prices the same everywhere. Check the site first with `scripts/claim_values.py` |
| A wrong fact with a cited source | Ask the cited site to correct it |

The measured version of this process, with the facts JSON, is in `ai-search-geo.md` → Measuring AI Citation Presence and → Brand Facts Page.

### R3. Striking-distance page gap (Reported)

1. Take the striking-distance queries from `gsc_insights.py --striking-distance` (§ 10 sets the thresholds).
2. For each query, fetch the top 3 ranking pages (the search results page, then each page as text).
3. Compare them with the site's page on two things: **proof** (data, examples, named sources, screenshots, prices the others show and the page lacks) and **structure** (the questions they answer as headings, tables, steps, a direct answer at the top).
4. Close the gaps the top pages share. A gap only one of them has is optional.
5. Do not copy wording or structure wholesale, and do not add length for its own sake. § 10's on-page fix (query words in the title, H1 and opening) still comes first.

### R4. Agentic Browsing check in Lighthouse (Reported; audit list checked against Lighthouse 13.9.0)

Shows whether an AI agent can read and use a page, not whether it gets cited. Use it on the pages where an agent would act for a buyer: contact and demo forms, booking, pricing, checkout.

1. Open the page in Chrome 150 or later → right-click → Inspect → Lighthouse tab.
2. Under categories, tick **Agentic Browsing**, then **Analyze page load**. It takes about 5–10 seconds.
3. Read the pass ratio (for example 4/7) and the failing audits:

| Audit (13.9.0) | What fails it |
|---|---|
| `agent-accessibility-tree` | Any of 33 accessibility audits that matter to agents: `button-name`, `link-name`, `label`, `select-name`, `input-button-name`, `document-title`, valid ARIA roles, attributes and parent–child structure, `aria-hidden-focus`, `duplicate-id-aria`, `tabindex`, `autocomplete-valid` |
| `webmcp-registered-tools` | Lists tools registered in HTML or JS; warns above 40 |
| `webmcp-form-coverage` | Forms with no declarative WebMCP annotation |
| `webmcp-schema-validity` | Errors in a tool's schema |
| `cumulative-layout-shift` | Elements that move between the agent finding them and clicking them |
| `llms-txt` | `/llms.txt` missing, served as HTML, returning 429, or not following llmstxt.org. A pass shows readiness only, not that any engine reads it |
| `ard-schema` | No valid ARD v0.91 manifest. Lighthouse checks a `Link` header, then `<link>`, with `rel="ai-catalog"` or `rel="ard"`, then `/.well-known/ai-catalog.json` and `/.well-known/ard.json` |

   Results can change between runs: WebMCP tools registered late in JavaScript can be missed.
4. Fix the accessibility-tree failures first: unnamed buttons, links and form fields, broken ARIA. They help people using assistive technology too, so they are worth fixing whatever happens to agents.
5. Fix layout shifts on the same templates.
6. Treat WebMCP and the ARD manifest (`/.well-known/ai-catalog.json`) as optional experiments. The WebMCP audits need the origin trial, so without it they say nothing about the site.
7. Run it on one page per template, not on every URL, and re-run after each fix.

**Boundary:** none for the accessibility fixes. Do not report the pass ratio as a ranking or citation factor; Google calls the category experimental and unbenchmarked.

---

## Tactics

### T1. Actions by cited-page type (Reported)

**Boundary:** each of these is in scope only when the contribution is useful to that page's readers. Doing it in bulk, or only because the page is cited, is citation capture under § 19 rule 10c.

| Cited-page type | Action |
|---|---|
| "Best X" lists | Offer the author something the list lacks: a data point, a demo account, an honest comparison. Find more lists from the pages linking to a competitor (`link-building.md` → Competitive Link Gap Analysis) |
| Review sites | Complete the G2 and Capterra profiles |
| Reddit threads | Answer under a real name with the job title visible. See `ai-search-geo.md` → Tactical Playbooks per Channel |
| YouTube videos | One honest demo per buying question; say the product name aloud so it reaches the transcript |
| Competitors' own pages | Nothing to place there. Publish the comparison page (T2) |

### T2. Pages written to be cited (Reported)

- A `/vs/` page for each real competitor and one alternatives page. The full method is `link-building.md` → Comparison & Alternatives Page Playbook.
- Say where the competitor wins. Open with "Pick them if… / Pick us if…".
- Comparison tables as text, never as an image.
- Answer the question in the title and the first two sentences.
- No "best X" list that puts the brand first with no drawbacks. That is the recommendation-poisoning listicle § 19 rule 10c names.

---

## Source Log

| Entries | Origin | Date |
|---|---|---|
| Q1–Q3, P1, R1, R2, T1, T2 | Rob Hallam, LinkedIn post "how to get onto every page ChatGPT cites" (practitioner method, no dataset) | December 2026 |
| Q1 test notes | Run on a live Search Console property in this project | 2026-12-16 |
| R3 | Daniel Agrici, LinkedIn post on a free SEO stack (practitioner method, no dataset) | December 2026 |
| R4 | Chris Long, LinkedIn post "Advanced AEO Tip: Google Lighthouse's Agentic Browsing audit" (practitioner tip); audit list and requirements checked against Google's Lighthouse docs and the 13.9.0 source, not run here (sources: developer.chrome.com/docs/lighthouse/agentic-browsing, developer.chrome.com/blog/agent-ready-toolkit) | 2026-12-17 |
