# Layered scorecard methodology

How `seo-geo-benchmark run` compares 3–5 SEO/GEO skills in five layers. An agent can also
follow these steps by hand, given the skills' GitHub URLs.

## Score Composition

| Layer | Name                  | Weight | Measures                           |
|-------|-----------------------|--------|------------------------------------|
| L1    | SEO/GEO capabilities  | 20%    | Feature map — 18 topics covered    |
| L2    | Capability quality    | 25%    | Depth and output quality per topic |
| L3    | Skill design          | 15%    | Architecture, efficiency, hygiene  |
| L4    | Live test outputs     | 25%    | Real answer quality, 20 prompts    |
| L5    | Cross-platform        | 15%    | Portability across LLMs            |

If the user specifies different weights, apply them before scoring.

---

## Step 1 — Intake

Collect from the user (or extract from conversation if already provided):
1. GitHub URLs (3–5). Accept repo URLs, raw file links, or direct SKILL.md URLs.
2. Optional: custom layer weight adjustments.
3. Optional: which platforms for L5. L5 is skipped unless the user names current models;
   when skipped, share its weight across L1–L4 and say so in the report.
4. Optional: specific use case to tailor the final recommendation.

---

## Step 2 — Fetch & Parse Each Plugin

For each URL, attempt web_fetch in this order until one succeeds:
- `{repo}/raw/main/SKILL.md`
- `{repo}/raw/main/README.md`
- `{repo}/raw/master/SKILL.md`
- `{repo}/raw/master/README.md`
- The URL as-is if already a raw file link

If the skill routes to reference files (a short SKILL.md that points into
`references/`), fetch those too and include them in the static analysis and in the
system context for live testing. Grading the router file alone understates the skill.

Build a plugin profile for each:
```
name:                  from frontmatter or repo name
source_url:            original URL
core_instructions:     extracted instruction text
token_estimate:        rough word/token count
declared_capabilities: list from description or README
tool_dependencies:     [web_search, memory, computer_use, etc.]
format_markers:        [SKILL.md frontmatter, XML tags, tool_use blocks, etc.]
reference_files:       any external files the skill loads
```

If a URL fails, note it in the report and continue. If fewer than 3 succeed,
ask the user for replacements before proceeding.

---

## Step 3 — Static Analysis (Layers 1–3)

**Read `references/scoring-rubric.md` before this step.**

### Layer 1 — SEO/GEO Capability Map (20%)

Score each plugin against 18 topic areas from the rubric.
Per topic: 0=absent | 1=mentioned not actionable | 2=fully addressed

Topic clusters:
- **GEO/AI Search** — AI Overviews, llms.txt, entity optimization, knowledge
  panels, AEO/featured snippets, cross-LLM search
- **Technical SEO** — crawl/indexation, Core Web Vitals, JS rendering,
  schema/structured data, site migration, image SEO
- **Content/E-E-A-T** — content scoring, content pruning/refresh, topic
  clusters and keyword research
- **Off-page & Analytics** — competitor analysis, link building,
  analytics/reporting, local SEO
- **Strategy & Ops** — roadmap, programmatic SEO

L1 score = sum / (18×2) → normalized to 100.

### Layer 2 — Capability Quality (25%)

For every topic where L1 > 0, score on 3 axes (0–3 each):
- **Coverage**: absent → partial → fully addressed
- **Depth**: generic → some specifics → nuanced with edge cases
- **Output quality**: vague → weak recommendations → clear, prioritized, actionable

L2 per topic = (Coverage + Depth + Output) / 9 × 100.
Overall L2 = average across all scored topics.

### Layer 3 — Skill Design (15%)

Score on 6 dimensions (0–3 each) — full criteria in scoring-rubric.md:
- Instruction clarity
- Context efficiency
- Trigger design
- Modularity
- Error handling
- Maintenance hygiene

L3 = sum / 18 → normalized to 100.

---

## Step 4 — Live Testing (Layer 4, 25%)

**Read `references/test-prompts.md` before this step.**

### Execution

For each plugin:
1. Treat the plugin's core instructions as the active system context.
2. For each of the 20 standard prompts, reason: "Following this plugin's guidance,
   the answer would be..." and produce that answer.
3. Record all outputs before grading any of them.

### Grading per output (max 13 pts)

| Criterion     | Pts | Check                                                    |
|---------------|-----|----------------------------------------------------------|
| Accuracy      | 0–3 | Factually correct, no outdated/hallucinated guidance     |
| Completeness  | 0–3 | Covers expected elements from test-prompts.md            |
| Actionability | 0–3 | Specific executable steps, not vague principles          |
| Format fit    | 0–2 | Right structure for query type                           |
| GEO awareness | 0–2 | References AI search/entity signals where relevant       |
| Artifact check| ±1  | Prompts 4 & 8 only: +1 valid generated artifact, −1 invalid|

After all plugins are graded individually, run blind pairwise comparisons for
each prompt between the top two scorers. Use to calibrate outlier scores.

GEO awareness counts only on prompts whose GEO awareness check in test-prompts.md is
not "Not directly relevant"; the other prompts are scored out of 11.

L4 = total points / total maximum points → normalized to 100.

---

## Step 5 — Cross-Platform Portability (Layer 5, 15%)

**Read `references/portability-guide.md` before this step.**

### Part A — Static scan (30% of L5)

Scan for proprietary markers: YAML frontmatter as routing logic, XML tool tags,
tool_use blocks, memory references, reference file loading with no fallback.
Score 0–3 using penalty system in portability-guide.md.

### Part B — Live portability test (50% of L5)

Run 5 prompts (GEO/llms.txt, JS rendering, E-E-A-T scoring, JSON-LD generation,
traffic drop triage) × the platforms the user named (current models only).

For each platform: strip proprietary scaffolding → simulate performance per
platform guidelines in portability-guide.md → grade with same 5-criterion rubric.

Cross-platform score = average across platforms and prompts / 13 → ×100.

### Part C — Portability delta (20% of L5)

Delta = native Claude L4 score − average cross-platform score.
Apply modifier per delta table in portability-guide.md.

L5 = (Part A × 0.30) + (Part B × 0.50) + (Part C modifier × 0.20).

---

## Step 6 — Aggregate & Report

### Final score

```
final_score = (L1×0.20) + (L2×0.25) + (L3×0.15) + (L4×0.25) + (L5×0.15)
```

All layer scores normalized to 0–100 before weighting.

### Report structure (deliver in this order)

**1. Executive summary** — 4–6 sentences. Overall winner and primary reason.
Biggest differentiators. Best use case fit per plugin.

**2. Master scorecard** — Table: plugins as columns, all layers + total as rows.
Include sub-scores. Flag ⚠ any plugin scoring < 40 on any single layer.

**3. GEO/AI Search deep-dive** — Compare all plugins on:
AI Overviews, llms.txt, entity optimization, AEO/PAA, cross-LLM search awareness.

**4. Live test highlights** — Per-prompt winner table (20 rows): best plugin,
score, one-line reason. Flag prompts where all plugins scored < 7/13.

**5. Cross-platform portability summary** — Per-plugin delta table. Specific
blockers listed. Verdict label: Fully portable / Mostly portable /
Claude-optimized / Claude-only.

**6. Per-plugin cards** — For each plugin:
- Score, rank, layer breakdown
- Top 3 strengths (evidence-cited)
- Top 3 gaps
- "Best for..." use case statement
- Portability verdict

**7. Recommendation** — Ranked with rationale. If user stated a specific use
case in intake, lead with the best fit for that context.

---

## Reference Files

| File | Read when |
|------|-----------|
| `references/scoring-rubric.md`    | Before Step 3 — static analysis |
| `references/test-prompts.md`      | Before Step 4 — live testing    |
| `references/portability-guide.md` | Before Step 5 — cross-platform  |

---

## Error Handling

| Situation | Action |
|-----------|--------|
| URL fetch fails | Note in report, continue. If <3 succeed, request replacements. |
| No SKILL.md or README | Score L1–L3 as 0. Still attempt L4/L5 if any text extractable. |
| Fewer than 3 plugins | Warn user, proceed only on confirmation. |
| Non-SEO plugin submitted | Flag it, ask to confirm inclusion. Score against rubric. |
| Ambiguous capability | Score 1, note the ambiguity explicitly in the report. |
| Contradictory instructions | Score Instruction Clarity as 0 in L3, note the contradiction. |
