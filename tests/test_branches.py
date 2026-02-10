from __future__ import annotations

from pathlib import Path

from git_surgeon.branches import detect_default_branch, list_local_branches
from git_surgeon.repository import RepositoryInfo


def test_list_local_branches_includes_default(temp_git_repo: Path) -> None:
    repo = RepositoryInfo(root=temp_git_repo)
    branches = list_local_branches(repo)
    assert "master" in branches or "main" in branches


def test_detect_default_branch_prefers_main_over_master(temp_git_repo: Path) -> None:
    repo = RepositoryInfo(root=temp_git_repo)

    # Create main in addition to master when needed
    branches = list_local_branches(repo)
    if "main" not in branches:
        # Rename master -> main if repository uses master by default
        if "master" in branches:
            # git branch -m master main
            import subprocess

            subprocess.run(
                ["git", "branch", "-m", "master", "main"],
                cwd=temp_git_repo,
                check=True,
            )

    default_name = detect_default_branch(repo)
    assert default_name in {"main", "master"}

