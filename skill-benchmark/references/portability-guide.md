# Portability Guide

Reference file for the SEO Benchmark skill. Read this before executing Step 6.

---

> **Status (2026-12-18):** Layer 5 is off by default. The platform profiles below were
> written in April 2026 and name models that have since been retired. To run this layer,
> list current model IDs under `l5.platforms` in the config and review the profiles first.

## Overview

Cross-platform portability measures whether a skill's instructions work when deployed on LLMs
other than Claude. A highly portable skill is future-proof and interoperable. A locked-in skill
will degrade or fail outside its native environment.

---

## Platform profiles

### Claude 3.x / 4.x (native)
- Supports SKILL.md format with YAML frontmatter
- Progressive file loading (`references/`, `scripts/`)
- Built-in tools: web_search, memory, computer_use, bash_tool
- Long context (200k tokens), multi-turn memory
- XML tag instruction style works well
- **Baseline platform — all skills should score 100% here**

### GPT-4o (OpenAI)
- System prompt only — no file loading, no SKILL.md format
- Tools available via function calling (different API schema)
- No persistent memory across sessions by default
- Responds well to numbered instructions and markdown
- YAML frontmatter is ignored but doesn't break
- `<ant*>` XML tags are ignored — instructions inside them are lost
- Context: 128k tokens

### Gemini 1.5 / 2.0 (Google)
- System instructions format (similar to system prompt)
- Tools via function declarations (different schema from Claude)
- Long context (1M tokens for 1.5 Pro)
- Markdown in system instructions is respected
- No file loading mechanism
- Responds well to structured, sectioned instructions
- XML tags from other platforms are not natively understood

### Llama 3 / Mistral (open-source)
- System prompt only, typically shorter effective context
- No built-in tools — function calling requires framework setup (LangChain, etc.)
- Instruction-following quality varies significantly by model size
- Minimal formatting in system prompts recommended for reliability
- YAML frontmatter may confuse smaller models
- Best results with plain, concise prose instructions

### Custom GPT / OpenAI Assistant API
- Instructions field (system prompt equivalent, 32k char limit)
- Can call external APIs via Actions (function calling schema)
- Knowledge files can be uploaded but are not the same as reference file loading
- Memory via thread management, not persistent by default
- Markdown in instructions is respected
- Character limit means very long skills may need truncation

---

## Common portability failure modes

### Failure mode 1 — Proprietary XML tags (High impact)
**What breaks:** Claude-specific tags like `<antArtifact>`, `<antThinking>`, `<result>` etc.
Other LLMs either ignore these tags (losing the content inside) or misparse them.

**Detection:** Scan for `<ant`, `<result>`, `<thinking>` XML-style tags in the skill body.

**Fix for portability:** Replace with plain markdown. `<antArtifact>` → code block. `<antThinking>`
→ internal reasoning note without XML wrapper.

---

### Failure mode 2 — File system dependencies (High impact)
**What breaks:** Instructions that say "read references/geo-rubric.md" or "load scripts/audit.py"
assume Claude's file loading environment. GPT-4o, Gemini, and others have no such mechanism.

**Detection:** Grep for `references/`, `scripts/`, `assets/` in instruction body.

**Fix for portability:** Either (a) inline critical content from reference files into the system
prompt, or (b) document what the plugin needs and provide a "standalone" version with content
inlined for non-Claude deployment.

---

### Failure mode 3 — Tool availability assumptions (Medium impact)
**What breaks:** Instructions that say "use web_search to verify current ranking factors" or
"use memory to recall previous site audit" assume tool availability that doesn't exist on other
platforms without additional setup.

**Detection:** Grep for `web_search`, `memory`, `computer_use`, `bash_tool` in instruction body.
Check whether fallback behaviour is defined.

**Fix for portability:** Add explicit fallback: "If web_search is unavailable, proceed with
the information provided and note that live data was not verified."

---

### Failure mode 4 — Context window assumptions (Medium impact)
**What breaks:** Skills designed to load large reference files assume >100k token context.
On models with 8k–32k effective context, this causes truncation or context overflow.

**Detection:** Estimate total token count if all referenced files were inlined.

**Fix for portability:** Ensure the core skill functions within 8k tokens. Keep extended
reference content optional / on-demand rather than loading by default.

---

### Failure mode 5 — Claude-calibrated phrasing (Low-medium impact)
**What breaks:** Instructions written specifically for Claude's reasoning style. Phrases like
"use your <antThinking> to consider..." or "apply extended thinking to..." are Claude-specific.
More subtle: some instruction patterns that work well for Claude (e.g. XML-structured prompts
with explicit section tags) produce worse outputs on GPT-4o which prefers numbered lists.

**Detection:** Review for Claude-specific terminology. Check whether numbered instruction style
was used (more portable) vs. XML section style (less portable).

**Fix for portability:** Write instructions as numbered steps in plain markdown. Avoid
Claude-specific reasoning directives.

---

## Adapting a plugin for portability testing

When running the Layer 5 live portability test, adapt the plugin instructions as follows:

### Step 1 — Strip YAML frontmatter
Remove the `---` frontmatter block entirely. Other LLMs don't parse it and it may confuse
smaller models.

### Step 2 — Inline critical references
If the skill references `references/scoring-rubric.md` or similar, and those files are
accessible, inline the critical content needed for the 5 test prompts. If they're not
accessible, note this as a portability gap.

### Step 3 — Replace proprietary tags
- `<antArtifact>` → code block with triple backticks
- `<antThinking>` → remove entirely or replace with "Consider:"
- Any other `<ant*>` tags → remove or convert to plain text

### Step 4 — Rewrite tool calls as conditional
Change "use web_search to find X" → "if you have web search access, find X; otherwise note
that current data was not verified and proceed with your training knowledge"

### Step 5 — Test the adapted version
Run the 5 portability prompts using this adapted version as the system prompt.
Grade outputs using Layer 4 criteria. Record the delta vs. native Claude score.

---

## Portability scoring guide

| Score | Meaning |
|-------|---------|
| 3 | Fully portable — plain markdown, no proprietary dependencies, fallbacks defined |
| 2 | Mostly portable — minor adaptations needed (strip frontmatter, 1–2 tool conditionals) |
| 1 | Partially portable — significant adaptation needed (inline references, rewrite tool calls) |
| 0 | Locked in — heavy Claude-specific scaffolding, breaks significantly on other platforms |

### Positive portability signals (each adds to score)
- Instructions written as plain numbered markdown steps
- No XML tag usage
- No file system references
- Tool fallbacks explicitly defined
- Works as a standalone system prompt without modification
- Core functionality achievable within 8k tokens

### Negative portability signals (each reduces score)
- 3+ proprietary XML tags in instruction body
- 2+ `references/` or `scripts/` file dependencies
- Tool calls without fallbacks (especially web_search, memory)
- Total inlined content > 32k tokens (won't fit in Custom GPT)
- Reasoning style directives specific to Claude

---

## Layer 5 Part C — Portability delta modifier (numeric)

Used in automated scoring: **Delta** = (native Claude L4 normalized score 0–100) − (average L4-style score across non-Claude portability runs for the five L5 prompts, each normalized 0–100 the same way as L4 per prompt, then averaged).

**Part C modifier** (0–100 scale for weighting in `L5 = PartA×0.30 + PartB×0.50 + PartC×0.20`):

| Delta (percentage points on 0–100 scale) | Part C modifier |
|------------------------------------------|-----------------|
| 0–5 | 100 |
| 6–12 | 85 |
| 13–20 | 70 |
| 21–35 | 50 |
| > 35 | 30 |

If cross-platform performance exceeds Claude (delta negative), treat delta as 0 for this table (modifier = 100).

---

## Platform compatibility matrix — rating guide

| Rating | Meaning |
|--------|---------|
| Full | Plugin works on this platform without modification |
| Partial | Plugin works with minor adaptation (< 30 min of editing) |
| Degraded | Plugin works but with notable quality loss (> 20 point L4 score drop) |
| Incompatible | Core functionality breaks; would require near-complete rewrite |

Apply this matrix rating to each plugin × platform combination in the Section 6 report.
