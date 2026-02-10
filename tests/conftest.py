from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def temp_git_repo(tmp_path: Path) -> Path:
    """
    Create a temporary Git repository for testing.

    This fixture performs only standard git initialization and commits.
    """

    # In the Cursor sandbox, writes are only guaranteed inside the workspace
    # directory. Using ``tmp_path`` (which typically points to a system temp
    # directory) can cause permission errors when Git tries to write
    # configuration files. To keep tests reliable, create repositories under
    # the project root instead.

    project_root = Path(__file__).resolve().parent.parent
    repos_root = project_root / ".tmp_repos"
    repos_root.mkdir(exist_ok=True)

    # Use the pytest-provided tmp_path only for a unique name suffix so that
    # parallel tests do not collide.
    repo_path = repos_root / tmp_path.name
    repo_path.mkdir(exist_ok=True)

    subprocess.run(["git", "init"], cwd=repo_path, check=True)
    subprocess.run(
        ["git", "config", "user.name", "Test User"], cwd=repo_path, check=True
    )
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=repo_path,
        check=True,
    )

    # Initial commit on default branch
    readme = repo_path / "README.md"
    readme.write_text("# Test Repo\n", encoding="utf8")
    subprocess.run(["git", "add", "README.md"], cwd=repo_path, check=True)
    subprocess.run(
        ["git", "commit", "-m", "Initial commit"], cwd=repo_path, check=True
    )

    return repo_path

