"""
Recommendation engine.

Translates raw analysis facts into human-readable guidance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .analyzer import AnalysisResult, BranchInfo


@dataclass(frozen=True)
class RecommendationSummary:
    safe_to_delete: List[str]
    review_before_delete: List[str]


def generate_recommendations(
    result: AnalysisResult,
    *,
    stale_days: int,
) -> RecommendationSummary:
    """
    Generate categorized branch recommendations.

    Rules:
    - Safe to delete: merged into default AND stale (>= stale_days) AND not protected.
    - Review before deleting: merged but recent OR stale but unmerged, and not protected.
    """

    safe_to_delete: List[str] = []
    review_before_delete: List[str] = []

    for branch in result.branches:
        if branch.is_protected or branch.name == result.default_branch:
            continue

        merged = branch.is_merged_into_default
        stale = branch.days_since_last_commit >= stale_days

        if merged and stale:
            safe_to_delete.append(branch.name)
        elif merged or stale:
            review_before_delete.append(branch.name)

    return RecommendationSummary(
        safe_to_delete=sorted(safe_to_delete),
        review_before_delete=sorted(review_before_delete),
    )


def recommendation_reason(branch: BranchInfo, *, stale_days: int) -> str:
    """Return a short, human-readable reason for a recommendation."""

    reasons: List[str] = []
    if branch.is_merged_into_default:
        reasons.append("merged into default")
    if branch.days_since_last_commit >= stale_days:
        reasons.append(f"stale ({branch.days_since_last_commit} days since last commit)")
    if not reasons:
        reasons.append("active")
    return ", ".join(reasons)

