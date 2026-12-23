# SEO-GEO benchmark

Tests SEO/GEO agent skills on a fixed set of 20 questions, graded by a blind LLM judge.
Two ways to run it:

| Command | Question it answers | Needs |
|---|---|---|
| `seo-geo-benchmark compare` | Does this skill answer better than plain Claude? | the `claude` CLI, signed in |
| `seo-geo-benchmark run` | How do several skills rank on a layered scorecard? | the `claude` CLI, or API keys |

What it does **not** test: running the skill's scripts, crawling a live site, or the
quality of a full audit report. Neither command gives the model a shell or web access.
For audit quality, use [`ab-eval/`](../ab-eval/README.md), which runs real audits against
sites with known issues.

## Setup

```bash
cd skill-benchmark
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

No API key is needed for the default setup. To call provider APIs directly instead,
copy `.env.example` to `.env` and add the keys.

## Skill vs plain Claude

```bash
seo-geo-benchmark compare --skill /path/to/skill-folder --out runs/skill-vs-plain-<version>
```

- **Arm A** is plain Claude with a one-line system prompt and no tools.
- **Arm B** gets the skill's `SKILL.md` as its system prompt and read-only access
  (Read, Glob, Grep) to a clean copy of `SKILL.md` and `references/`, so a skill that
  routes to reference files can open them. `--no-files` gives it `SKILL.md` only.
- Each answer is graded out of 13 by the judge, which sees "assistant" for both arms.
- Options: `--reps 3`, `--model sonnet`, `--judge-model sonnet`, `--jobs 4`,
  `--prompts 1,16,17` to run a subset. Finished cells are reused, so a stopped run resumes.
- Outputs: one JSON file per answer under `A/` and `B/`, `results.md`, `summary_costs.json`.
  `seo-geo-benchmark summary runs/<folder>` rebuilds `results.md`.

Point `--skill` at the released version of the skill, not a work-in-progress checkout.

### Two suites

`compare` runs both by default; `--suite questions` or `--suite cases` runs one.

- **Judged questions** (20): open questions graded by the blind judge. See Scoring below.
- **Fix-the-file cases** (5, in `src/seo_geo_benchmark/cases.py`): the model gets a broken
  robots.txt, Product JSON-LD, hreflang block, HTML head or XML sitemap plus the owner's
  intent, and returns the corrected file. Code parses the file and runs 9–13 checks per
  case; there is no judge. Results list every check that failed.

**The cases are a floor, not a ranking.** On 2026-12-18 plain Sonnet, plain Haiku and the
skill all scored 100% on all five, so they cannot show a skill is better. They do catch a
skill that makes answers worse (for example one that replies with tool calls or a
half-finished file). A case that separates skills would need something a model cannot
do from the prompt alone: facts newer than its training, or a live site to inspect.

## Layered scorecard

```bash
seo-geo-benchmark run config.example.yaml
```

Follows [METHODOLOGY.md](METHODOLOGY.md): Layers 1–3 (static read by the judge), Layer 4 (the 20
questions) and, when platforms are configured, Layer 5 (portability). Outputs go to
`runs/<run_id>/` (`report.md`, `aggregate.json`, cached responses).

- A GitHub URL fetches `SKILL.md` only. Give a cloned folder as `path:` to have
  `references/*.md` read too; otherwise a skill that keeps its knowledge in reference
  files is graded on its table of contents.
- Layer 5 is off in the example configs because the models it named have been retired.
  With no platforms listed, its weight is shared across Layers 1–4.

## Scoring

The judge marks each answer on accuracy 0–3, completeness 0–3, actionability 0–3,
format fit 0–2 and GEO awareness 0–2.

- **GEO awareness counts only where it is relevant.** A prompt whose
  `**GEO awareness check:**` line in the prompts file starts with "Not directly relevant",
  or that has no such line, is scored out of 11 without it; the others are scored out of 13.
  This stops an answer earning points for mentioning AI search where it does not belong.
- Prompts 4 (robots.txt) and 8 (JSON-LD) also get a programmatic artifact check: +1 if
  the generated file is valid and complete, −1 if not, kept within the prompt's maximum.
- Scores are reported as a percentage of each prompt's maximum, and each prompt weighs
  the same.

`compare` results show the gap three ways (GEO where relevant, GEO everywhere, GEO left
out) with a 95% bootstrap interval over prompts. A gap whose interval includes 0 is not
established. `seo-geo-benchmark summary <run folder>` re-scores an existing run under the
current rules without calling the model.

## Keeping it current

Prompts and expected elements live in [references/test-prompts.md](references/test-prompts.md).
Elements marked ⏱ are facts that change (rich-result retirements, what Search Console
reports, llms.txt support). Check them against the primary source before each round.
The April 2026 prompt set is kept in `references/test-prompts-2026-04.md`; scores from
runs before 2026-12-18 used that set and the old artifact check, so they are not
directly comparable with newer runs.

## Tests

```bash
pytest tests/
```
