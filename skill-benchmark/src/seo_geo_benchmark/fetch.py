from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

import httpx
import yaml

from seo_geo_benchmark.paths import project_root

GITHUB_RAW = "https://raw.githubusercontent.com"


@dataclass
class PluginProfile:
    name: str
    source_url: str
    core_instructions: str
    raw_text: str
    token_estimate: int
    declared_capabilities: list[str] = field(default_factory=list)
    tool_dependencies: list[str] = field(default_factory=list)
    format_markers: list[str] = field(default_factory=list)
    reference_files: list[str] = field(default_factory=list)
    fetch_error: str | None = None
    # SKILL.md plus its reference files, for skills that keep their knowledge
    # outside SKILL.md. Empty when only one file was available.
    full_text: str = ""


def _rough_tokens(text: str) -> int:
    return max(1, len(text.split()) * 4 // 3)


def _split_frontmatter(text: str) -> tuple[dict | None, str]:
    if not text.startswith("---"):
        return None, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None, text
    try:
        meta = yaml.safe_load(parts[1]) or {}
        if not isinstance(meta, dict):
            meta = {}
        body = parts[2].lstrip("\n")
        return meta, body
    except yaml.YAMLError:
        return None, text


def _repo_paths(base: str) -> list[str]:
    """base like https://github.com/o/r — return raw URLs to try."""
    u = urlparse(base)
    if u.netloc not in ("github.com", "www.github.com"):
        return []
    path = u.path.strip("/").split("/")
    if len(path) < 2:
        return []
    owner, repo = path[0], path[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    prefix = f"{GITHUB_RAW}/{owner}/{repo}"
    return [
        f"{prefix}/main/SKILL.md",
        f"{prefix}/main/README.md",
        f"{prefix}/master/SKILL.md",
        f"{prefix}/master/README.md",
    ]


def _is_probably_raw(url: str) -> bool:
    u = urlparse(url)
    return "raw.githubusercontent.com" in u.netloc or "/raw/" in u.path


def fetch_text(url: str, timeout: float = 60.0) -> str:
    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        r = client.get(url, headers={"User-Agent": "seo-geo-benchmark/0.1"})
        r.raise_for_status()
        return r.text


def resolve_plugin_source(entry: dict) -> tuple[str, str]:
    """
    Returns (resolved_url_or_path_label, markdown_text).
    entry: {"url": "..."} or {"path": "..."}
    """
    if "path" in entry:
        p = Path(entry["path"])
        if not p.is_absolute():
            p = project_root() / p
        if p.is_dir():
            p = p / "SKILL.md"
        text = p.read_text(encoding="utf-8")
        return str(p), text
    if "url" not in entry:
        raise ValueError("plugin entry needs url or path")
    url = entry["url"].strip()
    if _is_probably_raw(url) or url.endswith(".md") and "gist" in url:
        return url, fetch_text(url)
    parsed = urlparse(url)
    if parsed.netloc in ("github.com", "www.github.com"):
        last_err: Exception | None = None
        for candidate in _repo_paths(url):
            try:
                return candidate, fetch_text(candidate)
            except Exception as e:  # noqa: BLE001
                last_err = e
                continue
        raise RuntimeError(f"Could not fetch GitHub repo {url}: {last_err}")
    return url, fetch_text(url)


_TOOL_PAT = re.compile(
    r"\b(web_search|memory|computer_use|bash_tool|mcp|tool_use)\b", re.IGNORECASE
)
_REF_PAT = re.compile(r"\b(references|scripts|assets)/[^\s`'\"]+")
_XML_PAT = re.compile(r"<(ant|thinking|result)\b", re.IGNORECASE)


def analyze_instructions(text: str, meta: dict | None) -> PluginProfile:
    meta = meta or {}
    name = str(meta.get("name") or meta.get("title") or "unnamed-plugin")
    desc = meta.get("description")
    declared: list[str] = []
    if isinstance(desc, str) and desc.strip():
        declared = [desc.strip()[:500]]
    tools = sorted({m.group(1).lower() for m in _TOOL_PAT.finditer(text)})
    refs = sorted({m.group(0) for m in _REF_PAT.finditer(text)})
    markers: list[str] = []
    if text.startswith("---"):
        markers.append("yaml_frontmatter")
    if _XML_PAT.search(text):
        markers.append("xml_style_tags")
    if "tool_use" in text.lower() or "<function" in text.lower():
        markers.append("tool_invocation_mentions")
    return PluginProfile(
        name=name,
        source_url="",
        core_instructions=text,
        raw_text=text,
        token_estimate=_rough_tokens(text),
        declared_capabilities=declared,
        tool_dependencies=tools,
        format_markers=markers,
        reference_files=refs,
    )


FULL_TEXT_CAP = 440_000  # characters, roughly 110k tokens


def bundle_skill_folder(folder: Path, cap: int = FULL_TEXT_CAP) -> str:
    """SKILL.md followed by every Markdown file under references/, each labelled."""
    parts = [f"# FILE: SKILL.md\n\n{(folder / 'SKILL.md').read_text(encoding='utf-8')}"]
    refs = folder / "references"
    if refs.is_dir():
        for f in sorted(refs.rglob("*.md")):
            rel = f.relative_to(folder).as_posix()
            parts.append(f"# FILE: {rel}\n\n{f.read_text(encoding='utf-8', errors='replace')}")
    return "\n\n---\n\n".join(parts)[:cap]


def load_plugin(entry: dict) -> PluginProfile:
    source, raw = resolve_plugin_source(entry)
    meta, body = _split_frontmatter(raw)
    profile = analyze_instructions(body, meta)
    profile.source_url = source
    profile.raw_text = raw
    profile.core_instructions = body
    if entry.get("path"):
        folder = Path(entry["path"])
        if not folder.is_absolute():
            folder = project_root() / folder
        if folder.is_dir():
            profile.full_text = bundle_skill_folder(folder)
            if profile.name == "unnamed-plugin":
                profile.name = folder.name
    if profile.name == "unnamed-plugin" and isinstance(entry.get("url"), str):
        path = urlparse(entry["url"]).path.strip("/").split("/")
        if len(path) >= 2:
            profile.name = path[1].replace(".git", "")
    if profile.name == "unnamed-plugin" and entry.get("path"):
        profile.name = Path(entry["path"]).stem
    return profile


def load_plugin_safe(entry: dict) -> PluginProfile:
    try:
        return load_plugin(entry)
    except Exception as e:  # noqa: BLE001
        p = PluginProfile(
            name="fetch-failed",
            source_url=str(entry.get("url") or entry.get("path") or ""),
            core_instructions="",
            raw_text="",
            token_estimate=0,
            fetch_error=str(e),
        )
        return p
