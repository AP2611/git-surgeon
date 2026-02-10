"""
High-level repository analysis.

This module converts raw Git facts into structured analysis results.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Sequence, Set

from .branches import BranchMetadata, collect_branch_metadata, detect_default_branch, get_protected_branches
from .repository import RepositoryInfo, discover_repository


@dataclass(frozen=True)
class BranchInfo:
    """Branch information enriched for presentation and recommendations."""

    name: str
    last_commit_at: datetime
    is_merged_into_default: bool
    is_protected: bool
    days_since_last_commit: int


@dataclass(frozen=True)
class AnalysisResult:
    """Top-level result of analyzing a Git repository."""

    repository_path: Path
    default_branch: str
    branches: List[BranchInfo]
    stale_branches: List[str]
    merged_non_protected_branches: List[str]
    protected_branches: List[str]


def _compute_days_since(dt: datetime) -> int:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    return max(0, (now - dt).days)


def analyze_repository(
    start_path: Path | None = None,
    *,
    stale_days: int = 60,
    additional_protected: Sequence[str] | None = None,
) -> AnalysisResult:
    """
    Analyze the Git repository containing ``start_path``.

    This is the main entry point used by the CLI.
    """

    repo = discover_repository(start_path)
    default_branch = detect_default_branch(repo)
    protected_set: Set[str] = get_protected_branches(additional_protected)

    raw_metadata: List[BranchMetadata] = collect_branch_metadata(
        repo, default_branch=default_branch
    )

    branches: List[BranchInfo] = []
    stale_names: List[str] = []
    merged_non_protected: List[str] = []

    for md in raw_metadata:
        is_protected = md.name in protected_set
        days = _compute_days_since(md.last_commit_at)

        info = BranchInfo(
            name=md.name,
            last_commit_at=md.last_commit_at,
            is_merged_into_default=md.is_merged_into_default,
            is_protected=is_protected,
            days_since_last_commit=days,
        )
        branches.append(info)

        if not is_protected and days >= stale_days:
            stale_names.append(md.name)

        # "Merged but not deleted" == merged into default and still present, and not protected.
        if not is_protected and md.is_merged_into_default and md.name != default_branch:
            merged_non_protected.append(md.name)

    return AnalysisResult(
        repository_path=repo.root,
        default_branch=default_branch,
        branches=sorted(branches, key=lambda b: b.name),
        stale_branches=sorted(stale_names),
        merged_non_protected_branches=sorted(merged_non_protected),
        protected_branches=sorted(protected_set),
    )

