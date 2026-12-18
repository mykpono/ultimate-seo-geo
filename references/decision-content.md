# Decision Content on Commercial Pages

Loaded on demand from `procedures/24-ecommerce-seo.md` and `procedures/03-geo-ai-search.md`.
Covers category, product, comparison and best-of pages: the pages where a visitor is choosing.

## The rule

A commercial page should help the visitor decide, not only show what is for sale. Description
("our blenders are powerful and stylish") and promotion ("save 30% today") do not do that.
Decision content does:

| Kind | What it is | Typical wording |
|---|---|---|
| Named top picks | Two to four named recommendations, each with a one-line reason | "Top picks", "Best overall", "Best budget" |
| How to choose | The criteria that separate the options, in order of importance | "How to choose", "What to look for" |
| Pros and cons | Both sides for each option, including the weak points of your own | "Pros" / "Cons", "What we like" / "What we don't like" |
| Who it's for | Fit by buyer or use, and who should pick something else | "Best for", "Who it's for", "Not ideal for" |
| Comparison table | The differences that matter, side by side | A table with one column per option |

## Build order for a thin category page

Add the layers in this order. Each one depends on the one before it.

1. **Structure.** Name the top picks, or lay out the subcategories as a grid with a line on each.
2. **Criteria.** Say how to choose between them: three to five criteria, most important first.
3. **Fit.** For each pick, give its pros, its cons and who it suits.

This replaces the generic "200–300 word intro". A paragraph of category description above the
grid is the weakest way to spend those words. Keep the block short enough that the products stay
near the top of the page, or put the criteria and fit layers below the grid.

## What each page kind needs

| Page kind | Expected | Also useful |
|---|---|---|
| Category / collection | Named picks, how to choose, who each suits | Comparison table of the picks |
| Product | Who the product suits and who it does not | Pros and cons drawn from real reviews and returns |
| Comparison ("X vs Y", alternatives) | Comparison table, pros and cons of both, "choose X if" | How to choose |
| Best-of / roundup | How the picks were chosen, pros and cons, who each suits | Summary table at the top |

Cons on your own product page are optional: few sellers publish them, and the check does not ask
for them. Stating who the product is *not* for does the same job with less risk.

## FAQ blocks on commercial pages

Do not make "add an FAQ section" the first fix for a category or product page. An FAQ adds words
without helping anyone choose. Use the same space for the criteria and fit layers first. An FAQ
still earns its place when it answers real pre-purchase questions (shipping, sizing, returns,
compatibility), and FAQPage markup still counts as a citability signal (§3). The order of work
changes, not the scoring.

## Evidence and its limits

The build order and the FAQ caution come from a 2026 test in which an AI model proposed 441
single edits to one thin retail promotion page across 11 product queries and ranked them blind.

- Four kinds of edit won 31 of 32 rounds: pros/cons and who-it's-for, how-to-choose guides, named
  top picks, and category structure.
- FAQ sections added the most words of any kind of edit and won none of 17 attempts. Title and H1
  rewrites, promotional framing, and trust or shipping blocks also won none.
- Edits adding 100 words or fewer won 1 of 124. Length alone did not explain the winners: FAQ
  edits were the longest.

Read it as a model's stated preference, not as measured citations or traffic:

- One starting page, one judging model, retail queries only, 17 drafts in the top category.
- The judge read page text. Its low ranking of schema edits says nothing about how markup affects
  retrieval or rich results, so schema advice is unchanged.
- Never quote the win rates to a client as expected results. To learn whether a change worked,
  measure citations before and after with `scripts/citation_sampling.py`.

## Checking a page

```bash
python scripts/decision_content.py https://example.com/collections/blenders --json
python scripts/decision_content.py --file page.html --type category
```

The script works out the page kind from the URL, the H1 and JSON-LD (or takes `--type`), looks for
the five kinds of decision content in headings and labels, and lists what is missing for that
kind. Rules for using its output:

- **Display-only.** It has no score and does not change the Health Score. Findings are Low.
- **English only.** Pages that declare another language are reported as not applicable.
- **A finding is a prompt to read the page.** The script matches wording. A page can help buyers
  choose in words it does not know, and a page can carry a "Pros" heading over useless content.
  Open the page before reporting the finding, and drop it if the page already does the job.
- **Do not add the block to every page.** Start with the category and comparison pages that
  already get impressions; a decision block on a page nobody finds changes nothing.
