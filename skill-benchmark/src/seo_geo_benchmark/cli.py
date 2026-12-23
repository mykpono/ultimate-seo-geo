from __future__ import annotations

from pathlib import Path

import typer
from dotenv import load_dotenv
from rich.console import Console

from seo_geo_benchmark.config import load_config
from seo_geo_benchmark.paths import project_root
from seo_geo_benchmark.pipeline import run_benchmark
from seo_geo_benchmark.report import render_markdown

app = typer.Typer(add_completion=False, no_args_is_help=True)
console = Console()


@app.callback()
def main_callback() -> None:
    """SEO-GEO skill benchmark: `compare` (skill vs plain Claude) and `run` (layered scorecard)."""


@app.command("run")
def run_cmd(
    config: Path = typer.Argument(..., exists=True, readable=True, help="YAML config path"),
) -> None:
    """Run the full benchmark pipeline."""
    load_dotenv(project_root() / ".env")
    cfg = load_config(str(config))
    results = run_benchmark(cfg)
    root = Path(cfg.output_dir) / results["run_id"]
    render_markdown(results, root / "report.md")
    console.print(f"[green]Done.[/green] Outputs in [bold]{root}[/bold]")


@app.command("compare")
def compare_cmd(
    skill: Path = typer.Option(..., exists=True, help="Skill folder (with SKILL.md) or a SKILL.md file"),
    out: Path = typer.Option(..., help="Output folder, e.g. runs/skill-vs-plain-1.37.1"),
    reps: int = typer.Option(3, help="Answers per prompt per arm"),
    model: str = typer.Option("sonnet", help="Model alias or id for the answers"),
    judge_model: str = typer.Option("sonnet", help="Model alias or id for the judge"),
    jobs: int = typer.Option(4, help="Parallel calls"),
    files: bool = typer.Option(True, help="Let the skill arm read its SKILL.md and references/"),
    prompts: str = typer.Option("", help="Comma-separated question numbers; default all"),
    suite: str = typer.Option("all", help="questions (judged), cases (fix-the-file) or all"),
) -> None:
    """Skill vs plain Claude on the question set, via the claude CLI (no API key)."""
    from seo_geo_benchmark.compare import run_compare, summarize

    only = [int(x) for x in prompts.split(",") if x.strip()] or None
    cost = run_compare(skill=skill, out=out, reps=reps, model=model, judge_model=judge_model,
                       jobs=jobs, files=files, only=only, suite=suite, log=console.print)
    console.print(summarize(out))
    console.print(f"[green]Done.[/green] Cost this run ${cost:.2f}. Outputs in [bold]{out}[/bold]")


@app.command("summary")
def summary_cmd(out: Path = typer.Argument(..., exists=True, help="A compare run folder")) -> None:
    """Rebuild and print results.md for a compare run."""
    from seo_geo_benchmark.compare import summarize

    console.print(summarize(out))


def main() -> None:
    app()


if __name__ == "__main__":
    main()
