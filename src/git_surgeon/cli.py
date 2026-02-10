"""
Command-line entry point for git-surgeon.

This module wires the CLI options to the underlying analysis code while
maintaining strict read-only guarantees.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence

import click

from .analyzer import analyze_repository
from .exceptions import GitNotInstalledError, GitSurgeonError, NotGitRepositoryError
from .output import print_human_readable, print_json, err_console
from .recommendations import generate_recommendations


DEFAULT_STALE_DAYS = 60


@click.group()
@click.version_option()
def cli() -> None:
    """git-surgeon: Safe Git repository analysis tool."""


@cli.command()
@click.option(
    "--stale-days",
    type=int,
    default=DEFAULT_STALE_DAYS,
    show_default=True,
    help="Days since last commit to consider a branch stale.",
)
@click.option(
    "--protected",
    "protected_branches",
    multiple=True,
    help="Additional protected branches (can be specified multiple times).",
)
@click.option(
    "--json",
    "json_output",
    is_flag=True,
    default=False,
    help="Output machine-readable JSON instead of a formatted table.",
)
def analyze(
    stale_days: int,
    protected_branches: Sequence[str],
    json_output: bool,
) -> None:
    """
    Analyze the current Git repository and print safe recommendations.
    """

    try:
        result = analyze_repository(
            Path.cwd(),
            stale_days=stale_days,
            additional_protected=protected_branches,
        )
        recommendations = generate_recommendations(
            result,
            stale_days=stale_days,
        )

        if json_output:
            print_json(result, recommendations, stale_days=stale_days)
        else:
            print_human_readable(result, recommendations, stale_days=stale_days)

    except GitNotInstalledError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise SystemExit(1) from exc
    except NotGitRepositoryError as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        raise SystemExit(2) from exc
    except GitSurgeonError as exc:
        # Catch-all for other internal git-surgeon failures
        err_console.print(f"[red]Error:[/red] {exc}")
        raise SystemExit(1) from exc

