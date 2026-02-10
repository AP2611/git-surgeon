from __future__ import annotations

from pathlib import Path

from git_surgeon.analyzer import AnalysisResult, analyze_repository


def test_analyze_repository_basic(temp_git_repo: Path) -> None:
    result = analyze_repository(temp_git_repo, stale_days=60, additional_protected=[])
    assert isinstance(result, AnalysisResult)
    assert result.repository_path == temp_git_repo
    assert result.default_branch in {"main", "master"}
    assert any(b.name == result.default_branch for b in result.branches)

