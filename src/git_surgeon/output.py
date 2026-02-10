"""
Terminal output formatting for git-surgeon.

Uses Rich for color, tables, and clear terminal UX.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any, Dict

from rich import box
from rich.console import Console
from rich.table import Table

from .analyzer import AnalysisResult, BranchInfo
from .recommendations import RecommendationSummary, recommendation_reason


console = Console()
err_console = Console(stderr=True)


def _branch_status(branch: BranchInfo) -> str:
    if branch.is_protected:
        return "[red]protected[/red]"
    if branch.is_merged_into_default:
        return "[green]merged[/green]"
    return "[yellow]unmerged[/yellow]"


def print_human_readable(
    result: AnalysisResult,
    recommendations: RecommendationSummary,
    *,
    stale_days: int,
) -> None:
    """Pretty-print analysis to the terminal."""

    console.print()
    console.print(
        f"[bold blue]Repository:[/bold blue] {result.repository_path}",
        highlight=False,
    )
    console.print(
        f"[bold blue]Default branch:[/bold blue] {result.default_branch}",
        highlight=False,
    )
    console.print()

    table = Table(title="Branch Analysis", box=box.ROUNDED)
    table.add_column("Branch", style="cyan")
    table.add_column("Last Commit", style="magenta")
    table.add_column("Status", justify="center")
    table.add_column("Days Since Last Commit", justify="right", style="yellow")

    for branch in result.branches:
        days = (
            str(branch.days_since_last_commit)
            if not branch.is_protected
            else "-"
        )
        table.add_row(
            branch.name,
            branch.last_commit_at.strftime("%Y-%m-%d"),
            _branch_status(branch),
            days,
        )

    console.print(table)
    console.print()

    console.print("[bold]Recommendations:[/bold]")
    console.print()

    if recommendations.safe_to_delete:
        console.print(
            "[bold green]✅ Safe to Delete (merged and stale):[/bold green]"
        )
        for name in recommendations.safe_to_delete:
            console.print(f"  • {name}")
        console.print()

    if recommendations.review_before_delete:
        console.print(
            "[bold yellow]⚠️  Review Before Deleting:[/bold yellow]"
        )
        for name in recommendations.review_before_delete:
            branch = next(b for b in result.branches if b.name == name)
            reason = recommendation_reason(branch, stale_days=stale_days)
            console.print(f"  • {name} ({reason})")
        console.print()

    console.print("[bold]📊 Summary:[/bold]")
    console.print(f"  • Total branches: {len(result.branches)}")
    console.print(f"  • Stale branches: {len(result.stale_branches)}")
    console.print(
        f"  • Merged (non-protected) branches: {len(result.merged_non_protected_branches)}"
    )


def print_json(
    result: AnalysisResult,
    recommendations: RecommendationSummary,
    *,
    stale_days: int,
) -> None:
    """Print machine-readable JSON output."""

    def _branch_to_dict(b: BranchInfo) -> Dict[str, Any]:
        return {
            "name": b.name,
            "last_commit_at": b.last_commit_at.isoformat(),
            "is_merged_into_default": b.is_merged_into_default,
            "is_protected": b.is_protected,
            "days_since_last_commit": b.days_since_last_commit,
        }

    output: Dict[str, Any] = {
        "repository_path": str(result.repository_path),
        "default_branch": result.default_branch,
        "branches": [_branch_to_dict(b) for b in result.branches],
        "stale_days": stale_days,
        "stale_branches": result.stale_branches,
        "merged_non_protected_branches": result.merged_non_protected_branches,
        "protected_branches": result.protected_branches,
        "recommendations": asdict(recommendations),
    }

    console.print(json.dumps(output, indent=2))

