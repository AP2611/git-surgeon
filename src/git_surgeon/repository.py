"""
Repository validation and discovery utilities.

This module is strictly read-only: it never mutates Git state.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from .exceptions import GitCommandError, GitNotInstalledError, NotGitRepositoryError


GIT_TIMEOUT_SECONDS = 30


@dataclass(frozen=True)
class RepositoryInfo:
    """Information about the current Git repository."""

    root: Path


def _run_git(args: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess:
    """
    Run a read-only git command safely.

    This helper never uses ``shell=True`` and enforces a timeout.
    """

    cmd = ["git", *args]
    try:
        result = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd is not None else None,
            capture_output=True,
            text=True,
            check=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except FileNotFoundError as exc:
        raise GitNotInstalledError("Git is not installed or not in PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise GitCommandError(
            f"Git command timed out: {' '.join(cmd)}", command=cmd
        ) from exc
    except subprocess.CalledProcessError as exc:
        raise GitCommandError(
            exc.stderr.strip() or f"Git command failed: {' '.join(cmd)}", command=cmd
        ) from exc

    return result


def ensure_git_installed() -> None:
    """Raise if git is not available."""

    try:
        subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            check=True,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except FileNotFoundError as exc:
        raise GitNotInstalledError("Git is not installed or not in PATH") from exc
    except subprocess.CalledProcessError as exc:
        raise GitNotInstalledError(
            exc.stderr.strip() or "Failed to invoke git --version"
        ) from exc


def discover_repository(start_path: Path | None = None) -> RepositoryInfo:
    """
    Discover the Git repository containing ``start_path``.

    Uses ``git rev-parse --show-toplevel`` so it also works in worktrees.
    """

    ensure_git_installed()

    if start_path is None:
        start_path = Path.cwd()

    try:
        result = _run_git(["rev-parse", "--show-toplevel"], cwd=start_path)
    except GitCommandError as exc:
        # If rev-parse fails, assume we're not in a repo
        raise NotGitRepositoryError(
            f"Not a Git repository (or any of the parent directories): {start_path}"
        ) from exc

    root = Path(result.stdout.strip()).resolve()
    return RepositoryInfo(root=root)

