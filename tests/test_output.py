from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from git_surgeon.analyzer import AnalysisResult, BranchInfo
from git_surgeon.output import print_human_readable, print_json
from git_surgeon.recommendations import RecommendationSummary


def _minimal_result() -> AnalysisResult:
    now = datetime.now(timezone.utc)
    branches = [
        BranchInfo(
            name="main",
            last_commit_at=now,
            is_merged_into_default=False,
            is_protected=True,
            days_since_last_commit=0,
        )
    ]
    return AnalysisResult(
        repository_path=Path("/tmp/repo"),
        default_branch="main",
        branches=branches,
        stale_branches=[],
        merged_non_protected_branches=[],
        protected_branches=["main"],
    )


def _minimal_recommendations() -> RecommendationSummary:
    return RecommendationSummary(safe_to_delete=[], review_before_delete=[])


def test_print_human_readable_smoke(capsys) -> None:
    result = _minimal_result()
    recs = _minimal_recommendations()
    print_human_readable(result, recs, stale_days=60)
    captured = capsys.readouterr()
    assert "Repository:" in captured.out
    assert "Branch Analysis" in captured.out


def test_print_json_outputs_valid_json(capsys) -> None:
    result = _minimal_result()
    recs = _minimal_recommendations()
    print_json(result, recs, stale_days=60)
    captured = capsys.readouterr()
    assert '"default_branch": "main"' in captured.out

