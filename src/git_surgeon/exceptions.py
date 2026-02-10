"""
Custom exceptions for git-surgeon.
"""

from __future__ import annotations


class GitSurgeonError(Exception):
    """Base error for all git-surgeon failures."""


class GitNotInstalledError(GitSurgeonError):
    """Raised when the git executable is not available."""


class NotGitRepositoryError(GitSurgeonError):
    """Raised when the current directory is not inside a Git repository."""


class GitCommandError(GitSurgeonError):
    """Raised when a git command fails unexpectedly."""

    def __init__(self, message: str, *, command: list[str] | None = None) -> None:
        super().__init__(message)
        self.command = command or []

