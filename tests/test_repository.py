from __future__ import annotations

from pathlib import Path

import pytest

from git_surgeon.repository import RepositoryInfo, discover_repository, ensure_git_installed
from git_surgeon.exceptions import NotGitRepositoryError, GitNotInstalledError


def test_ensure_git_installed_does_not_raise() -> None:
    # On a normal developer machine git should be present.
    ensure_git_installed()


def test_discover_repository_from_root(temp_git_repo: Path) -> None:
    info = discover_repository(temp_git_repo)
    assert isinstance(info, RepositoryInfo)
    assert info.root == temp_git_repo


def test_discover_repository_outside_repo_raises(tmp_path: Path) -> None:
    with pytest.raises(NotGitRepositoryError):
        discover_repository(tmp_path)

