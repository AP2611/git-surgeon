from __future__ import annotations

from datetime import datetime, timedelta, timezone

from git_surgeon.analyzer import AnalysisResult, BranchInfo
from git_surgeon.recommendations import RecommendationSummary, generate_recommendations


def _branch(
    name: str,
    *,
    days_ago: int,
    merged: bool,
    protected: bool = False,
) -> BranchInfo:
    return BranchInfo(
        name=name,
        last_commit_at=datetime.now(timezone.utc) - timedelta(days=days_ago),
        is_merged_into_default=merged,
        is_protected=protected,
        days_since_last_commit=days_ago,
    )


def test_generate_recommendations_categorizes_branches() -> None:
    branches = [
        _branch("feature/old-merged", days_ago=120, merged=True),
        _branch("feature/recent-merged", days_ago=5, merged=True),
        _branch("feature/old-unmerged", days_ago=90, merged=False),
        _branch("main", days_ago=1, merged=False, protected=True),
    ]
    result = AnalysisResult(
        repository_path=None,  # not used by recommendations
        default_branch="main",
        branches=branches,
        stale_branches=[],
        merged_non_protected_branches=[],
        protected_branches=["main"],
    )

    summary = generate_recommendations(result, stale_days=60)
    assert isinstance(summary, RecommendationSummary)
    assert "feature/old-merged" in summary.safe_to_delete
    assert "feature/recent-merged" in summary.review_before_delete
    assert "feature/old-unmerged" in summary.review_before_delete
    # Protected branch should never appear
    assert "main" not in summary.safe_to_delete
    assert "main" not in summary.review_before_delete

