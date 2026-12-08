# A/B eval: the skill vs Claude with no skill

Maintainer tool. It answers one question: on the same audit request, with the
same model and the same tools, does ultimate-seo-geo find more real problems,
raise fewer false ones, and give better advice than Claude on its own? And at
what cost?

`evals/evals.json` is a different thing. It checks that the skill follows its
own output format, so Claude without the skill fails it by design. Those
evals stay as the skill's regression tests. This directory scores outcomes
against answer keys.

Nothing here ships. `setup-plugin.sh` copies `evals/`, not `ab-eval/`. Arm B
gets a copy of the shipped plugin tree (`plugins/ultimate-seo-geo/skills/ultimate-seo-geo`)
without `evals/`, which is exactly what users install. So no agent can read an
answer key, and none of the maintainer-only root files (such as a local
`CLAUDE.md`) reach the skill.

## How it works

| Piece | What it does |
|---|---|
| `fixtures/<case>/site/` | A small static website with known problems planted in it, and `vercel.json` for its redirects |
| `fixtures/<case>/truth.json` | The audit prompt, the planted **issues** (with severity) and the **decoys**: things that look wrong but are correct |
| `serve.py` | Serves a fixture locally and applies `vercel.json` (redirects incl. 307s and `(.*)` sources, headers, rewrites, `trailingSlash`) the way a deploy would. `--export` writes a deployable copy |
| `run.py` | Runs every case × arm × repetition headless and saves transcripts, reports and cost |
| `grade.py` | A grader model matches each report to the answer key. Every "found" needs a quote that really appears in the report |
| `judge.py` | Rewrites both reports as plain lists so the judge can't tell which arm wrote which, then compares each A/B pair in both orders |
| `report.py` | Writes `report.md`: recall, decoys flagged, wrong extra findings, cost, paired B−A differences with bootstrap 95% CIs, and the judge's win rate |

### The arms

- **A, baseline:** no skills at all.
- **B, skill:** ultimate-seo-geo installed as a project skill (`.claude/skills/`).

Both arms run as `claude -p` in a fresh temporary directory outside your home
folder. They use `--setting-sources project` and `--strict-mcp-config`, so no
user skills, plugins, hooks, MCP servers or parent `CLAUDE.md` files load. They
get the same `--allowedTools`, model, effort and per-run budget. Before the
first run, a preflight asks each arm which skills it can see. It stops if arm A
sees any SEO skill, or if arm B sees one other than this one. Each run's
transcript is also checked for reads of `ab-eval`, `truth.json` or
`/fixtures/`, and for arm A, for any mention of the skill. `report.py` lists
such runs under "Runs to check".

### The cases

**Basic** cases plant problems you can see in one page's HTML. On small sites,
plain Claude with curl tends to find these too, so they mostly test for false
positives.

| Case | What's planted |
|---|---|
| `saas-indexing` | noindexed pricing page, canonical to a 404, sitewide nav link through a 2-hop redirect chain, duplicate blog titles, orphan guide |
| `ai-crawlers` | robots.txt blocks OAI-SearchBot and PerplexityBot, JS-only guide content, `nosnippet` on guides, llms.txt link to a 404, hidden prompt-injection text |
| `local-schema` | invalid JSON-LD, NAP mismatch, FAQPage schema not on the page, schema price ≠ page price, self-serving aggregateRating |
| `intl-hreflang` | German page canonicalised to English, missing return hreflang, `en-UK`, hreflang to a redirect, wrong `lang` |
| `perf-content` | lazy-loaded LCP hero, no image dimensions, render-blocking scripts, no meta descriptions, two H1s, no Recipe schema, missing alt text |

**Hard** cases hide each problem where a quick read of the HTML misses it: in
response headers, in Google's structured-data rules, in JavaScript, or in old
URLs. This is where a specialist skill should pull ahead.

| Case | What's planted |
|---|---|
| `headers-only` | blog noindexed only by `X-Robots-Tag`, docs sending a `Link` header canonical to deprecated v1 docs, soft 404s (missing URLs return 200), nav link through a 307, robots.txt blocking the CSS/JS every page needs |
| `schema-rules` | JSON-LD that parses but breaks Google's rules: Product with no offers/review/rating, `"price": "$59.00"`, InStock on a sold-out page, 4.8 rating from 0 reviews, non-ISO `datePublished` |
| `migration-js` | old `/shop/` URLs all redirected to the homepage, retired sitemap still in robots.txt, paginated page 2 canonicalised to page 1, two conflicting canonicals, `noindex` added by JavaScript |

`report.md` splits recall by difficulty when both kinds are present.

Every case also has 2–3 decoys, such as a correctly noindexed `/search/` page or
lazy-loaded images below the fold.

## Running it

```bash
python3 ab-eval/run.py --reps 3                 # 8 cases × 2 arms × 3 reps = 48 runs
python3 ab-eval/grade.py ab-eval/runs/<stamp>
python3 ab-eval/judge.py ab-eval/runs/<stamp>
python3 ab-eval/report.py ab-eval/runs/<stamp>  # writes ab-eval/runs/<stamp>/report.md
```

Useful flags for `run.py`: `--cases saas-indexing,ai-crawlers`, `--model`,
`--effort`, `--budget` (USD per run, default 5), `--jobs` (parallel runs,
default 2), `--dry-run`, `--keep-workdirs`. A rerun into the same `--out`
directory skips runs that already finished. `grade.py` and `judge.py` default
to Sonnet (`--model` to change it).

**Cost:** an audit run costs roughly $1–5 depending on model and arm, and
grading plus judging adds about $0.20–0.50 per run. Start small:
`--cases saas-indexing --reps 1`.

## Local vs deployed fixtures

By default `run.py` serves the fixtures on `127.0.0.1`. The skill's fetch
scripts **refuse loopback addresses** (the SSRF guard in
`scripts/url_safety.py`), so locally arm B loses most of its scripts and falls
back to curl. That handicaps the skill, so treat local numbers as a lower
bound. `report.py` adds this warning to the report.

For the real comparison, deploy each fixture and pass a URL template:

```bash
python3 ab-eval/serve.py saas-indexing --export ab-eval/dist/saas-indexing \
    --base-url https://abeval-saas-indexing.vercel.app
# deploy ab-eval/dist/saas-indexing (vercel.json carries the redirects), repeat per case, then:
python3 ab-eval/run.py --base-url 'https://abeval-{case}.vercel.app' --reps 3
```

Deployed fixtures should not be indexed by real search engines. Use a preview
deployment, or add an `X-Robots-Tag: noindex` header in `vercel.json` after
exporting. Don't put that header in the fixture source, because it would
become a finding of its own.

## Reading the result

- **Recall / weighted recall:** the share of planted issues found. Weighted:
  critical 4, high 3, medium 2, low 1.
- **Decoys flagged:** correct things called problems (false positives).
- **Wrong extra findings:** other problems the report asserted that the site
  source contradicts. This is the hallucination measure. "Unverifiable" ones
  (traffic, backlinks, field data) are counted separately and not held against
  either arm.
- **Skill triggered:** how often arm B actually invoked the skill. A low rate
  means the skill's description is not triggering, which is a finding in
  itself.
- **Judge:** a win counts only when the judge picks the same report in both
  orders.

With 8 cases × 3 reps you get 24 pairs. That's enough to see a large effect,
not a small one. Add cases before adding reps.

## Adding a case

Create `fixtures/<name>/site/` with `index.html`, `robots.txt`,
`sitemap.xml`, `404.html` and `vercel.json`, and use `{{BASE}}` wherever the
site's own origin appears. Write `fixtures/<name>/truth.json` in the same shape
as the existing ones, including `"difficulty": "basic"` or `"hard"`. Make each issue's `detail` specific enough that a grader
can tell a real diagnosis from generic advice. Then add an assertion to
`tests/test_ab_eval.py::test_planted_issues_are_present_in_the_source` so the
fixture can't quietly lose its planted problem.
