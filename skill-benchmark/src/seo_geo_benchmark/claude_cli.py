"""Run a prompt through the `claude` command-line tool.

This needs no API key: it uses whatever account the CLI is signed in to. Every
call is isolated from the user's own setup (no user settings, no MCP servers,
no skills, no saved session), so the only instructions the model sees are the
system prompt passed in here.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

READ_ONLY_TOOLS = "Read,Glob,Grep"


@dataclass
class CliResult:
    text: str
    cost_usd: float
    turns: int


def run_claude(
    system: str,
    user: str,
    model: str,
    *,
    cwd: Path | None = None,
    tools: str = "",
    timeout: float = 900.0,
    attempts: int = 3,
) -> CliResult:
    """Send one prompt. `tools` is "" for none, or a comma-separated list."""
    workdir = cwd or Path(tempfile.mkdtemp(prefix="seo-geo-bench-"))
    cmd = [
        "claude", "-p",
        "--output-format", "json",
        "--setting-sources", "project",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--tools", tools,
        "--model", model,
        "--system-prompt", system,
    ]
    last = ""
    for _ in range(attempts):
        try:
            p = subprocess.run(
                cmd, input=user, capture_output=True, text=True, cwd=workdir, timeout=timeout
            )
        except subprocess.TimeoutExpired:
            last = f"timed out after {timeout:.0f}s"
            continue
        try:
            env = json.loads(p.stdout)
        except json.JSONDecodeError:
            env = {}
        if p.returncode == 0 and not env.get("is_error") and env.get("result"):
            return CliResult(
                text=env["result"],
                cost_usd=float(env.get("total_cost_usd") or 0),
                turns=int(env.get("num_turns") or 1),
            )
        last = f"{p.stderr[:300]} {p.stdout[:300]}"
    raise RuntimeError(f"claude CLI failed after {attempts} attempts: {last}")
