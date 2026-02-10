"""
Branch inspection utilities.

All functions in this module are read-only views over Git state.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Set

from .exceptions import GitCommandError
from .repository import _run_git, RepositoryInfo


ISO_FORMAT_FLAG = "%cI"  # strict ISO 8601 from git


@dataclass(frozen=True)
class BranchMetadata:
    """Raw branch facts gathered directly from Git."""

    name: str
    last_commit_at: datetime
    is_merged_into_default: bool


def _parse_git_datetime(raw: str) -> datetime:
    """
    Parse an ISO 8601 date from git into an aware datetime.
    """

    raw = raw.strip()
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def detect_default_branch(repo: RepositoryInfo) -> str:
    """
    Detect the repository's default branch.

    Preference order:
    1. ``main`` if it exists
    2. ``master`` if it exists
    3. Current ``HEAD`` branch
    """

    root = repo.root

    def _exists(ref: str) -> bool:
        try:
            _run_git(["show-ref", "--verify", "--quiet", f"refs/heads/{ref}"], cwd=root)
            return True
        except GitCommandError:
            return False

    if _exists("main"):
        return "main"
    if _exists("master"):
        return "master"

    # Fallback: current branch name
    result = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=root)
    return result.stdout.strip()


def list_local_branches(repo: RepositoryInfo) -> List[str]:
    """Return all local branch names."""

    result = _run_git(
        ["for-each-ref", "refs/heads", "--format=%(refname:short)"],
        cwd=repo.root,
    )
    branches = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    return sorted(branches)


def get_last_commit_datetime(repo: RepositoryInfo, branch: str) -> datetime:
    """Return the datetime of the last commit on ``branch``."""

    result = _run_git(
        ["log", "-1", f"--format={ISO_FORMAT_FLAG}", branch],
        cwd=repo.root,
    )
    return _parse_git_datetime(result.stdout)


def get_merged_branches(repo: RepositoryInfo, target_branch: str) -> Set[str]:
    """Return the set of branch names merged into ``target_branch``."""

    result = _run_git(
        ["branch", "--merged", target_branch],
        cwd=repo.root,
    )
    merged: Set[str] = set()
    for line in result.stdout.splitlines():
        name = line.strip().lstrip("*").strip()
        if name:
            merged.add(name)
    return merged


def get_protected_branches(additional: Iterable[str] | None = None) -> Set[str]:
    """
    Return the set of protected branch names.

    Includes ``main``, ``master``, and ``develop`` plus any additional entries.
    """

    base: Set[str] = {"main", "master", "develop"}
    if additional:
        base.update(additional)
    return base


def collect_branch_metadata(
    repo: RepositoryInfo,
    *,
    default_branch: str,
) -> List[BranchMetadata]:
    """
    Collect raw metadata for all local branches.
    """

    branches = list_local_branches(repo)
    merged_into_default = get_merged_branches(repo, default_branch)

    now = datetime.now(timezone.utc)  # ensure tz-aware for consistency
    _ = now  # currently unused but kept for potential future extensions

    metadata: List[BranchMetadata] = []
    for name in branches:
        last_commit_at = get_last_commit_datetime(repo, name)
        metadata.append(
            BranchMetadata(
                name=name,
                last_commit_at=last_commit_at,
                is_merged_into_default=name in merged_into_default,
            )
        )

    return metadata

