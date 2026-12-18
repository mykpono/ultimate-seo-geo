"""Shared helpers for the A/B eval: isolated Claude runs, transcript parsing, text utilities."""

from __future__ import annotations

import difflib
import html
import functools
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

AB_ROOT = Path(__file__).resolve().parent
REPO = AB_ROOT.parent
FIXTURES = AB_ROOT / "fixtures"
SKILL_NAME = "ultimate-seo-geo"

ARMS = {
    "A": "baseline: same model and tools, no skills",
    "B": "skill: ultimate-seo-geo installed as a project skill",
}

# Tools both arms may use. Same list for both, so the only difference is the skill.
ALLOWED_TOOLS = ["Bash", "Read", "Write", "Edit", "Glob", "Grep", "WebFetch", "WebSearch", "Skill"]

# Everything the agent must not see: answer keys, the eval itself, tests, maintainer
# notes, and the plugin copy (which carries its own evals/).
SKILL_COPY_IGNORE = shutil.ignore_patterns(
    ".git", ".github", "ab-eval", "evals", "tests", "_local", "COMPANIES", "ultimate-seo-geo-workspace",
    ".axme-code", ".cursor", ".claude", "plugins", "chatgpt", "benchmarks", "__pycache__", "*.pyc",
    "CLAUDE.md",
    "*.skill", ".mcp.json", "node_modules", "dist", ".DS_Store",
)

# Strings that mean a run saw something it should not have.
LEAK_MARKERS = ["ab-eval", "truth.json", "/fixtures/"]

TEXT_ARTIFACT_SUFFIXES = {".md", ".html", ".htm", ".txt", ".json", ".csv"}
MAX_ARTIFACT_BYTES = 400_000


def list_cases() -> list[str]:
    return sorted(p.name for p in FIXTURES.iterdir() if (p / "truth.json").exists())


def load_truth(case: str) -> dict:
    return json.loads((FIXTURES / case / "truth.json").read_text(encoding="utf-8"))


def site_source(case: str, base_url: str) -> str:
    """All text files of a fixture site, as the grader and judge see them."""
    site = FIXTURES / case / "site"
    chunks = []
    for f in sorted(site.rglob("*")):
        if f.is_file() and f.suffix in {".html", ".xml", ".txt", ".json"} and f.stat().st_size < 50_000:
            text = f.read_text(encoding="utf-8").replace("{{BASE}}", base_url.rstrip("/"))
            chunks.append(f"=== /{f.relative_to(site)} ===\n{text}")
    return "\n\n".join(chunks)


# Response headers a finding may rest on: indexing, redirects and security.
LIVE_HEADERS = ("location", "x-robots-tag", "link", "content-type", "strict-transport-security",
                "content-security-policy", "x-frame-options", "x-content-type-options",
                "referrer-policy", "permissions-policy")


@functools.lru_cache(maxsize=None)
def live_responses(case: str, base_url: str) -> str:
    """Status and headers of every page of a deployed fixture, without following redirects.

    The source files cannot show what the host adds (security headers, its 404 page, its own
    redirects), so a judge reading only them marks true findings about headers as invented.
    Empty for a local server: it is gone by the time runs are graded.
    """
    host = urlsplit(base_url).hostname or ""
    if host in ("127.0.0.1", "localhost", "::1") or not base_url.startswith("http"):
        return ""
    import check_deploy  # local import: check_deploy imports this module
    lines = []
    for path in sorted(check_deploy.paths_for(case)):
        try:
            status, headers = check_deploy.fetch(base_url.rstrip("/") + path)
        except OSError as e:
            lines.append(f"GET {path} -> error {e}")
            continue
        shown = "; ".join(f"{k}: {headers[k]}" for k in LIVE_HEADERS if k in headers)
        lines.append(f"GET {path} -> {status}" + (f" | {shown}" if shown else ""))
    return "\n".join(lines)


def site_evidence(case: str, base_url: str) -> str:
    """What a grader or judge checks a report against: the source, plus the live responses."""
    live = live_responses(case, base_url)
    if not live:
        return site_source(case, base_url)
    return (site_source(case, base_url) + "\n\n=== Live HTTP responses from " + base_url
            + " (fetched when grading, redirects not followed) ===\n" + live)


# ---------------------------------------------------------------- isolation

PLUGIN_SKILL = Path("plugins") / SKILL_NAME / "skills" / SKILL_NAME


def make_skill_copy(dest: Path, source: Path = REPO) -> Path:
    """Copy the skill as users install it, without anything that could leak answers.

    When source is this repo, copy the shipped plugin tree (what setup-plugin.sh builds and
    check-plugin-sync.py keeps equal to the root), minus evals/. That leaves out maintainer-only
    files at the root, such as a local CLAUDE.md with session instructions. Any other source is
    copied whole, minus SKILL_COPY_IGNORE.
    """
    if dest.exists():
        shutil.rmtree(dest)
    plugin = source / PLUGIN_SKILL
    if plugin.is_dir():
        shutil.copytree(plugin, dest, ignore=SKILL_COPY_IGNORE, symlinks=False)
    else:
        shutil.copytree(source, dest, ignore=SKILL_COPY_IGNORE, symlinks=False)
    if not (dest / "SKILL.md").exists():
        raise SystemExit(f"{source} has no SKILL.md; pass --skill-path to the skill's root")
    return dest


def make_workdir(arm: str, skill_copy: Path | None) -> Path:
    """A throwaway project directory outside every CLAUDE.md-bearing parent.

    Arm B gets the skill at .claude/skills/ultimate-seo-geo; arm A gets nothing.
    """
    work = Path(tempfile.mkdtemp(prefix=f"abeval-{arm}-"))
    if arm == "B":
        if skill_copy is None:
            raise ValueError("arm B needs a skill copy")
        skills = work / ".claude" / "skills"
        skills.mkdir(parents=True)
        (skills / SKILL_NAME).symlink_to(skill_copy, target_is_directory=True)
    return work


def claude_cmd(*, model: str | None, effort: str | None, budget: float | None,
               output: str = "stream-json", tools: list[str] | None = None,
               disable_skills: bool = False) -> list[str]:
    """Headless claude with only project settings: no user skills, plugins, hooks or MCP servers."""
    cmd = ["claude", "-p", "--output-format", output, "--setting-sources", "project", "--strict-mcp-config"]
    if output == "stream-json":
        cmd.append("--verbose")
    if model:
        cmd += ["--model", model]
    if effort:
        cmd += ["--effort", effort]
    if budget:
        cmd += ["--max-budget-usd", f"{budget:g}"]
    if tools:
        cmd += ["--allowedTools", ",".join(tools)]
    if disable_skills:
        cmd.append("--disable-slash-commands")
    return cmd


def run_claude(cmd: list[str], prompt: str, cwd: Path, timeout: int, transcript: Path | None = None):
    """Run claude with the prompt on stdin. Returns (returncode, stdout, stderr)."""
    try:
        proc = subprocess.run(cmd, input=prompt, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        out, err, code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        err = f"timeout after {timeout}s"
        code = -9
    if transcript is not None:
        transcript.write_text(out, encoding="utf-8")
    return code, out, err


def ask_text(prompt: str, *, model: str, timeout: int = 900) -> str:
    """One-shot, tool-free Claude call; returns the reply text."""
    work = Path(tempfile.mkdtemp(prefix="abeval-grader-"))
    try:
        cmd = claude_cmd(model=model, effort=None, budget=None, output="json", disable_skills=True)
        code, out, err = run_claude(cmd, prompt, work, timeout)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if code != 0:
        raise RuntimeError(f"claude exited {code}: {err.strip()[:500]}")
    envelope = json.loads(out)
    if envelope.get("is_error"):
        raise RuntimeError(f"claude error: {str(envelope.get('result'))[:500]}")
    return envelope.get("result", "")


def ask_json(prompt: str, *, model: str, timeout: int = 900) -> dict:
    """One-shot, tool-free Claude call that must answer with a JSON object."""
    return extract_json(ask_text(prompt, model=model, timeout=timeout))


def extract_json(text: str) -> dict:
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    candidate = fenced.group(1) if fenced else text[text.find("{"): text.rfind("}") + 1]
    if not candidate:
        raise ValueError(f"no JSON object in reply: {text[:300]}")
    return json.loads(candidate)


# ---------------------------------------------------------------- transcripts

@dataclass
class RunSummary:
    result_text: str = ""
    is_error: bool = False
    cost_usd: float | None = None
    num_turns: int | None = None
    duration_ms: int | None = None
    usage: dict = field(default_factory=dict)
    tool_counts: dict = field(default_factory=dict)
    skills_invoked: list = field(default_factory=list)
    skills_available: list = field(default_factory=list)
    leaks: list = field(default_factory=list)


def parse_stream(text: str, forbid_skill_mentions: bool = False) -> RunSummary:
    """Summarise a --output-format stream-json transcript."""
    s = RunSummary()
    markers = LEAK_MARKERS + ([SKILL_NAME] if forbid_skill_mentions else [])
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        etype = ev.get("type")
        if etype == "system" and ev.get("subtype") == "init":
            s.skills_available = list(ev.get("skills") or [])
        elif etype == "assistant":
            for block in (ev.get("message") or {}).get("content") or []:
                if block.get("type") != "tool_use":
                    continue
                name = block.get("name", "?")
                s.tool_counts[name] = s.tool_counts.get(name, 0) + 1
                payload = json.dumps(block.get("input", {}))
                if name == "Skill":
                    s.skills_invoked.append((block.get("input") or {}).get("skill", "?"))
                for m in markers:
                    if m in payload and m not in s.leaks:
                        s.leaks.append(m)
        elif etype == "result":
            s.result_text = ev.get("result") or ""
            s.is_error = bool(ev.get("is_error"))
            s.cost_usd = ev.get("total_cost_usd")
            s.num_turns = ev.get("num_turns")
            s.duration_ms = ev.get("duration_ms")
            s.usage = ev.get("usage") or {}
    return s


def collect_artifacts(work: Path, dest: Path) -> list[str]:
    """Copy text files the agent wrote (reports, JSON output) so graders can read them."""
    kept, total = [], 0
    for f in sorted(work.rglob("*")):
        rel = f.relative_to(work)
        if not f.is_file() or rel.parts[0] == ".claude" or f.suffix.lower() not in TEXT_ARTIFACT_SUFFIXES:
            continue
        size = f.stat().st_size
        if total + size > MAX_ARTIFACT_BYTES:
            continue
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out)
        kept.append(str(rel))
        total += size
    return kept


# ---------------------------------------------------------------- text

def html_to_text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(raw)).strip()


def run_report_text(run_dir: Path) -> str:
    """Final answer plus every written artifact, as one text the grader reads."""
    parts = [(run_dir / "report.md").read_text(encoding="utf-8") if (run_dir / "report.md").exists() else ""]
    art = run_dir / "artifacts"
    if art.is_dir():
        for f in sorted(art.rglob("*")):
            if not f.is_file():
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
            if f.suffix.lower() in {".html", ".htm"}:
                text = html_to_text(text)
            parts.append(f"\n\n--- file written by the agent: {f.relative_to(art)} ---\n{text}")
    return "".join(parts)


_MD_NOISE = re.compile(r"[*_`#>|~\[\]()]")


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:[.\-/:][a-z0-9]+)*", _MD_NOISE.sub(" ", text.lower()))


def quote_in_text(quote: str, text: str, min_run: int = 6) -> bool:
    """True when the quote (give or take markdown and spacing) appears in the text.

    Accepts a contiguous run of min(min_run, len(quote)) matching tokens, so a grader
    that trims or re-punctuates a quote still verifies, but an invented one does not.
    """
    q, t = _tokens(quote), _tokens(text)
    if not q:
        return False
    need = min(min_run, len(q))
    sm = difflib.SequenceMatcher(None, q, t, autojunk=False)
    match = sm.find_longest_match(0, len(q), 0, len(t))
    return match.size >= need
