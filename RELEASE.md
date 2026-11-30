# Release checklist

Use this before tagging or publishing a new version. Run everything from the **repository root** (where `SKILL.md` and `setup-plugin.sh` live).

> **Quick order:** Bump version → Sync bundle → Validate → Commit + Push → **Create GitHub Release** → Verify release

---

## ⚠️ REQUIRED: every release is a tag, and CI publishes the Release

The Claude Code Marketplace reads from **GitHub Releases**, not commits. Since 1.18.2 the
Release is created by `.github/workflows/verify-release-tag.yml` the moment a `vX.Y.Z` tag
passes verification, with notes cut from the `[X.Y.Z]` CHANGELOG section at the tagged commit.
The one human step after the release PR merges is the guarded tag push in § 6a. A tag that
fails verification gets no Release, so a tag on the wrong commit is never served.

`scripts/release_tools.py lag` runs on every pull request and fails when the CHANGELOG is more
than one version ahead of the newest tag — the signal that a merged release was never tagged
(how 1.16.0 and 1.18.0 shipped without a Release).

**Verify after the workflow finishes (about a minute after the tag push):**
```bash
python3 scripts/check_github_release.py   # must exit 0: published, notes not empty, tag on GitHub declares the version
gh release list --limit 3                 # vX.Y.Z must appear as Latest
```

---

## 1. Bump the version (same value everywhere)

- `SKILL.md` frontmatter → top-level `version:` and `updated:` (must match marketplace + `plugin.json`)
- `SKILL.md` body → **Skill at a glance** table: keep **Version** / **Updated** in sync with frontmatter
- `AGENTS.md` → the same **Skill at a glance** table (**Version** / **Updated**); `check_version_sync.py` checks it
- `.claude-plugin/marketplace.json` → `metadata.version` **and** `plugins[0].version`
- `plugins/ultimate-seo-geo/.claude-plugin/plugin.json` → `version`
- `README.md` and `plugins/ultimate-seo-geo/README.md` → the version badge (`badge/version-X.Y.Z-green`); `check_version_sync.py` checks both
- `CHANGELOG.md` entry for the release

---

## 1b. Review README.md before every release

Check these sections manually — they contain counts and metrics that drift when evals or features change:

- **Eval Results table** (`## Eval Results`) — update prompt count and assertion count to match `evals/evals.json`:
  ```bash
  python3 -c "
  import json; d=json.load(open('evals/evals.json'))
  e=d['evals']; a=sum(len(x.get('assertions',[])) for x in e)
  print(f'Prompts: {len(e)}  Assertions: {a}')
  "
  ```
  Then confirm `README.md` line `**N** prompts, **N** assertions` matches.

- **File tree comment** (`└── evals/ ← N scenarios`) — must match the prompt count above.

- **Script count** (`scripts/` description) — verify the stated `.py` count matches `ls scripts/*.py | wc -l`.

- **Feature bullets / capability claims** — skim for anything that references a number (e.g., "24 scripts", "21 reference files") and confirm it's still accurate.

Run this quick README sanity check:
```bash
python3 - << 'EOF'
import json, os, re

errors = []

# Eval counts
d = json.load(open("evals/evals.json"))
ev = d["evals"]
n_prompts = len(ev)
n_assert = sum(len(e.get("assertions", [])) for e in ev)

readme = open("README.md", encoding="utf-8").read()

pat = re.search(r'\*\*(\d+)\*\* prompts.*?\*\*(\d+)\*\* assertions', readme)
if pat:
    rp, ra = int(pat.group(1)), int(pat.group(2))
    if rp != n_prompts: errors.append(f"README prompt count {rp} != actual {n_prompts}")
    if ra != n_assert:  errors.append(f"README assertion count {ra} != actual {n_assert}")
    if not errors: print(f"✓ Eval counts match: {n_prompts} prompts, {n_assert} assertions")
else:
    errors.append("README missing eval counts pattern")

# Script count
py_scripts = len([f for f in os.listdir("scripts") if f.endswith(".py") and f != "check-plugin-sync.py"])
for pat_str in [r"(\d+) bundled \.py", r"(\d+).*\.py.*scripts"]:
    m = re.search(pat_str, readme)
    if m and int(m.group(1)) != py_scripts:
        errors.append(f"README script count {m.group(1)} != actual {py_scripts}")
        break
else:
    print(f"✓ Script count looks fine ({py_scripts} .py scripts)")

if errors:
    for e in errors: print(f"✗ {e}")
    raise SystemExit(1)
print("README sanity check passed ✓")
EOF
```

---

## 2. Sync the plugin bundle

Always run after editing root `SKILL.md` or `references/`:

```bash
bash setup-plugin.sh
```

---

## 3. Validate (required)

Same expectations as CI:

```bash
python3 scripts/check-plugin-sync.py
```

After pushing and creating the GitHub Release, also run:

```bash
python3 scripts/check_github_release.py
```

This verifies:

- Root `SKILL.md` matches `plugins/ultimate-seo-geo/skills/ultimate-seo-geo/SKILL.md`
- Root `references/` matches the plugin copy (filenames + contents)
- Root `scripts/*.py` (except `check-plugin-sync.py`) matches `plugins/.../skills/.../scripts/`
- Root `evals/` matches `plugins/.../skills/.../evals/`
- `SKILL.md` `version:`, both marketplace version fields, and `plugin.json` use one **identical** version string

**Fix failures:** `bash setup-plugin.sh`, then re-run the script.

CI fails if root skill/references/scripts/evals disagree with the plugin tree or versions diverge.

**Audit script map:** `references/audit-script-matrix.md` (each automated step ↔ script). **Dependencies:** after `pip install -r requirements.txt`, `python3 scripts/requirements-check.py` should print OK. **Eval fixtures:** `python3 scripts/score_eval_transcript.py --all-fixtures` (exit 0). **Smoke all tools (truncated JSON):** `bash scripts/run_individual_checks.sh https://example.com` (starts with requirements check).

**Context budget:** `python3 scripts/context_budget.py` prints what each `SKILL.md` route makes an agent read (SKILL.md plus the files its Read column names, in bytes and approximate tokens); `--check` exits 1 when a route passes its ceiling in `tests/context_budget.json`. `tests/test_context_budget.py` runs the same check in CI. If a change has to grow a route, raise its ceiling in the same PR and say why in the PR body.

> **Eval growth rule:** Every bug fixed in SKILL.md must have a corresponding new eval fixture (assertion) before the fix merges. No exceptions. Target: suite grows from 10 → 25 scenarios over 6 months, driven by real failures — no dedicated sprint required. See `_local/strategy-directives/monthly-review-template.md` for the review cadence.

---

## 4. Pre-release verification (optional, deeper checks)

Use these for extra confidence before you tag.

### 4a — File existence

```bash
files=(
  ".claude-plugin/marketplace.json"
  "plugins/ultimate-seo-geo/.claude-plugin/plugin.json"
  "plugins/ultimate-seo-geo/skills/ultimate-seo-geo/SKILL.md"
  "plugins/ultimate-seo-geo/README.md"
  ".github/workflows/validate-plugin.yml"
  "scripts/check-plugin-sync.py"
)

missing=0
for f in "${files[@]}"; do
  if [ -f "$f" ]; then
    echo "✓ $f"
  else
    echo "✗ MISSING: $f"
    missing=$((missing + 1))
  fi
done

ref_dir="plugins/ultimate-seo-geo/skills/ultimate-seo-geo/references"
if [ -d "$ref_dir" ]; then
  count=$(find "$ref_dir" -maxdepth 1 -type f | wc -l | tr -d ' ')
  echo "✓ $ref_dir/ ($count files)"
  if [ "$count" -lt 18 ]; then
    echo "  WARNING: expected 18 reference files, found $count"
  fi
else
  echo "✗ MISSING: $ref_dir/"
  missing=$((missing + 1))
fi

echo ""
echo "Missing files: $missing"
[ "$missing" -eq 0 ]
```

### 4b — JSON shape (version-agnostic)

```bash
python3 - <<'EOF'
import json, re, sys

errors = []

try:
    with open(".claude-plugin/marketplace.json") as f:
        m = json.load(f)
    for field in ["name", "owner", "plugins"]:
        if field not in m:
            errors.append(f"marketplace.json missing: '{field}'")
    if "plugins" in m and m["plugins"]:
        p0 = m["plugins"][0]
        for pf in ["name", "source", "description", "version"]:
            if pf not in p0:
                errors.append(f"marketplace.json plugins[0] missing: '{pf}'")
        if p0.get("name") != "ultimate-seo-geo":
            errors.append("marketplace plugin name must be 'ultimate-seo-geo'")
        if p0.get("source") != "./plugins/ultimate-seo-geo":
            errors.append("marketplace source must be './plugins/ultimate-seo-geo'")
    print("✓ marketplace.json shape OK")
except FileNotFoundError:
    errors.append("marketplace.json not found")
except json.JSONDecodeError as e:
    errors.append(f"marketplace.json JSON error: {e}")

try:
    with open("plugins/ultimate-seo-geo/.claude-plugin/plugin.json") as f:
        p = json.load(f)
    for field in ["name", "version", "description", "author", "license"]:
        if field not in p:
            errors.append(f"plugin.json missing: '{field}'")
    if not re.match(r"^[a-z0-9-]+$", p.get("name", "")):
        errors.append("plugin.json name must be kebab-case")
    print("✓ plugin.json shape OK")
except FileNotFoundError:
    errors.append("plugin.json not found")
except json.JSONDecodeError as e:
    errors.append(f"plugin.json JSON error: {e}")

if errors:
    print(f"\n✗ {len(errors)} error(s):")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
print("\nAll JSON shape checks passed ✓")
EOF
```

### 4c — Root trees intact

```bash
python3 - <<'EOF'
import os, sys
errors = []
checks = {
    "SKILL.md": (100, "root SKILL.md"),
    "README.md": (50, "root README.md"),
    "CHANGELOG.md": (1, "CHANGELOG.md"),
    "LICENSE": (1, "LICENSE"),
}
for path, (min_lines, label) in checks.items():
    if not os.path.isfile(path):
        errors.append(f"missing {path}")
        continue
    n = len(open(path, encoding="utf-8").readlines())
    if n < min_lines:
        errors.append(f"{path} too short ({n} lines)")
    else:
        print(f"✓ {label} ({n} lines)")
for d in ["references", "scripts", "evals"]:
    if os.path.isdir(d):
        print(f"✓ {d}/ ({len(os.listdir(d))} entries)")
    else:
        errors.append(f"missing {d}/")
if errors:
    for e in errors:
        print("✗", e)
    sys.exit(1)
print("\nRoot trees OK ✓")
EOF
```

### 4d — README install strings

```bash
python3 - <<'EOF'
import sys
text = open("README.md", encoding="utf-8").read()
need = [
    "/plugin marketplace add mykpono/ultimate-seo-geo",
    "/plugin install ultimate-seo-geo@ultimate-seo-geo",
]
bad = [s for s in need if s not in text]
if bad:
    print("✗ README.md missing:", bad)
    sys.exit(1)
print("✓ README.md has marketplace install lines")
EOF
```

### 4e — Workflow file present and sane

```bash
python3 - <<'EOF'
import sys
p = ".github/workflows/validate-plugin.yml"
text = open(p, encoding="utf-8").read()
for s in ["Validate Plugin", "marketplace.json", "check-plugin-sync.py"]:
    if s not in text:
        print(f"✗ {p} missing expected fragment: {s!r}")
        sys.exit(1)
print(f"✓ {p} looks sane (basic check)")
EOF
```

Optional (if PyYAML is installed): `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/validate-plugin.yml'))"` — must not raise.

### 4f — Plugin file tree snapshot

```bash
echo "=== Plugin-related files ==="
find .claude-plugin plugins .github/workflows/validate-plugin.yml \
  -type f 2>/dev/null | sort | while read -r f; do
  printf "  %s  (%s lines)\n" "$f" "$(wc -l < "$f" | tr -d ' ')"
done
```

---

## 5. Smoke test (Claude Code)

In **Claude Code**, use **chat slash commands** (not Terminal/zsh):

```text
/plugin marketplace add mykpono/ultimate-seo-geo
/plugin install ultimate-seo-geo@ultimate-seo-geo
```

---

## 6. Ship (commit + push + release — all three required)

```bash
git add -A && git commit -m "vX.Y.Z — summary"
git push origin main
```

### 6a. Tag the merged release (REQUIRED — CI publishes the Release from the tag)

The Claude.ai web app Marketplace reads from GitHub Releases. `verify-release-tag.yml` creates
the Release for every verified tag, so **the tag is the release**; there is nothing else to run.

**Only after the release PR is merged and pulled.** Tagging before that put v1.12.2, v1.12.3,
v1.12.7 and v1.13.0 on the commit before the version bump; v1.13.0 also shipped with empty
notes, because the CHANGELOG had no `[X.Y.Z]` section yet. This guard fails until the bump is
in your checkout, and the tag then points at the same commit the Release will be built from:

```bash
git checkout main && git pull --ff-only
grep -q '^## \[X.Y.Z\]' CHANGELOG.md && grep -q '^version: X.Y.Z' SKILL.md || { echo "release PR not merged and pulled — stop"; exit 1; }
git tag vX.Y.Z && git push origin vX.Y.Z
python3 scripts/check_tag_matches_version.py vX.Y.Z
```

Then wait for the **Verify Release Tag** workflow (`gh run watch` or the Actions tab). It
verifies the tag, creates the Release titled from the section's first sentence with the full
section as notes, and runs `check_github_release.py` against the result.

**Verify immediately (must exit 0):**
```bash
python3 scripts/check_github_release.py
gh release list --limit 3   # confirm vX.Y.Z appears as Latest
```

**The major tag moves by itself.** After the Release is verified, the same workflow points `v1`
at the new tag, so `uses: mykpono/ultimate-seo-geo@v1` runs it. It moves only forward: tagging a
patch to an older line (v1.9.1 after v1.10.0) leaves `v1` where it is. Do not move `v1` by hand.

**List it on the GitHub Marketplace (by hand, every release).** The Action is listed at
github.com/marketplace/actions/ultimate-seo-geo-audit, and GitHub has no API for listing a
release. The workflow's run summary links to the release's edit page: tick **Publish this Action
to the GitHub Marketplace**, keep the categories (Continuous integration, Monitoring), click
**Update release** and confirm with your passkey. A release that is not ticked is still a
release; the listing just keeps showing the last one that was.

**Fallback only** — if the workflow could not run (Actions outage, token scope), create the
Release by hand with the same notes the workflow would have used:

```bash
gh release create vX.Y.Z \
  --title "$(python3 scripts/release_tools.py section X.Y.Z --title)" \
  --notes "$(python3 scripts/release_tools.py section X.Y.Z)" \
  --target main
```

### 6b. The marketplace clone (nothing to run; know where it is)

Claude Code installs the plugin from a git clone of this repo in its config directory
(`$CLAUDE_CONFIG_DIR`, default `~/.claude`), at `plugins/marketplaces/ultimate-seo-geo`.
`claude plugin update` (6c) fast-forwards that clone itself before it updates an install, so
there is no separate step. Two things to know:

- **Do not copy files into the clone or `git reset --hard` it.** Copying leaves it with local
  changes, which break the fast-forward; a hard reset silently discards whatever was there.
- **If 6c reports the old version**, the clone could not fast-forward. Look at it:

```bash
M="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/marketplaces/ultimate-seo-geo"
git -C "$M" status --porcelain && git -C "$M" log --oneline -1   # expect no changes, the tag's commit
```

A clone at `~/.claude/plugins/marketplaces/` when `CLAUDE_CONFIG_DIR` points elsewhere is a
leftover that Claude Code does not read.

### 6c. Update every installed copy, then restart

Each install scope keeps its own copy of the plugin, and the skill may also be checked out or
copied into individual projects. None of them update when the tag is pushed.

**Plugin installs.** List them, then update each scope; project and local scopes are updated
from their own project directory. The first update also refreshes the marketplace clone (6b):

```bash
claude plugin list --json    # scope, version, projectPath and installPath of each install
claude plugin update ultimate-seo-geo@ultimate-seo-geo --scope user
(cd <projectPath> && claude plugin update ultimate-seo-geo@ultimate-seo-geo --scope project)
(cd <projectPath> && claude plugin update ultimate-seo-geo@ultimate-seo-geo --scope local)
```

**Other copies.** Find them first, since nothing keeps them in step. Search by the skill's name,
not the folder's: a copy can live in a folder with any name.

```bash
find ~ -maxdepth 8 -name SKILL.md -not -path '*/plugins/*' -not -path '*/node_modules/*' \
  -exec grep -l '^name: ultimate-seo-geo' {} + 2>/dev/null | sed 's|/SKILL.md$||'
```

The list includes this repo itself. Paths under a `plugins/` directory are plugin caches that
Claude Code or Cursor manage, so the search skips them; Cursor's own plugin install is updated
from Cursor.

- A git clone: `git -C <dir> status --porcelain`, then `git -C <dir> pull --ff-only origin main`.
- A plain copy: copy the tagged tree over it. If the release deleted or renamed files
  (`git diff --name-status vPREV vX.Y.Z --diff-filter=DR` lists them), remove those from the copy
  as well, because a copy without `--delete` leaves them behind.

```bash
mkdir -p /tmp/usg-vX.Y.Z && git archive vX.Y.Z | tar -x -C /tmp/usg-vX.Y.Z
rsync -a /tmp/usg-vX.Y.Z/ <dir>/
```

**Verify.** Every install reports the new version, and the installed files match the tag:

```bash
claude plugin list --json | python3 -c "import json,sys; print({p['version'] for p in json.load(sys.stdin) if p['id'].startswith('ultimate-seo-geo@')})"   # {'X.Y.Z'}
diff -rq /tmp/usg-vX.Y.Z/plugins/ultimate-seo-geo/skills/ultimate-seo-geo <installPath>/skills/ultimate-seo-geo   # no output
```

Then restart Claude Code (and reload any Cursor window that uses a copy). A running session
keeps the version it started with.

### 6d. Verify release

```bash
python3 scripts/check_github_release.py
```

It checks through the GitHub API, not your local tags: the release exists and is not a draft, its notes are not empty, and the tag's commit on GitHub declares the version in every file `check_tag_matches_version.py` reads, with a CHANGELOG section. Notes that do not contain the CHANGELOG section's first line are a warning only. Set `GITHUB_TOKEN` or `GH_TOKEN` if the API rate limit is hit.

- **Exit 0** = GitHub Release is published, has notes, and its tag points at the version bump → Marketplace is live.
- **Exit 1** = a problem, printed with its fix: missing or draft release → step 6a; empty notes → `gh release edit`; tag on the wrong commit → `git tag -f vX.Y.Z <release-merge-sha> && git push origin -f vX.Y.Z`. A check that could not complete also exits 1.

---

## 7. Update instructions per surface

### Claude.ai web app
After publishing the GitHub Release, users must remove + re-add the plugin to get the update. The Update button triggers Anthropic's server-side cache refresh, which may take time.

1. **Customize → Ultimate seo geo → `...` → Remove**
2. **Marketplace → search `ultimate-seo-geo` → Add**
3. Start a new chat

### Claude Code (terminal)
Run step 6c above after every release: `claude plugin update` for each install scope.

For a fresh install on a new machine:
```bash
git clone https://github.com/mykpono/ultimate-seo-geo.git \
  ~/.claude/plugins/marketplaces/ultimate-seo-geo
```

Then inside Claude Code:
```
/plugin marketplace add mykpono/ultimate-seo-geo
/plugin install ultimate-seo-geo@ultimate-seo-geo
```

### Cursor IDE (local skills)
```bash
rsync -a --delete --exclude='.git/' \
  "/path/to/ultimate-seo-geo/" ~/.claude/skills/seo/
```

---

## Optional: bootstrap bundle for another machine

Canonical plugin files live at the repo root. To share a minimal starter, zip **`setup-plugin.sh`** plus the paths it copies (see `setup-plugin.sh` — sources sit beside that script in this repo).
