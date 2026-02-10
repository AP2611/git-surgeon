# git-surgeon

Safe, read-only Git repository analysis tool.

## Overview

`git-surgeon` is a CLI tool that helps you understand and clean up your local Git branches **without ever modifying your repository by default**. It analyzes your local branches, surfaces stale and merged branches, and provides clear, human-readable recommendations.

Core philosophy:
- **Read-only by default** – no mutations in analysis mode
- **Explain, don't auto-fix** – you stay in control
- **Explicit, confirmed destructive actions only** – planned for future versions

## Installation

Once published, you’ll be able to install it via `pip`:

```bash
pip install git-surgeon
```

For local development:

```bash
pip install -e .
```

## Usage

Primary command:

```bash
git-surgeon analyze [OPTIONS]
```

Key options:
- `--stale-days INTEGER` – days since last commit to consider a branch stale (default: `60`)
- `--protected TEXT` – additional protected branches (can be passed multiple times)
- `--json` – output machine-readable JSON instead of formatted text

Examples:

```bash
# Basic analysis
git-surgeon analyze

# Custom stale threshold
git-surgeon analyze --stale-days 30

# Add custom protected branches
git-surgeon analyze --protected release/v1.0 --protected hotfix/critical

# JSON output for scripting
git-surgeon analyze --json
```

## What `git-surgeon analyze` Does (v0.1)

When you run `git-surgeon analyze`, it will:

1. **Verify you are in a Git repository**
2. **Detect the default branch** (prefers `main`, then `master`, then current branch)
3. **Identify protected branches**:
   - Built-in: `main`, `master`, `develop`
   - Plus any passed via `--protected`
4. **List all local branches**, including:
   - Last commit date
   - Days since last commit
   - Merge status relative to the default branch (`merged` / `unmerged`)
5. **Detect stale branches** – branches with no commits in the last _N_ days (default: 60)
6. **Detect branches merged but not deleted** – merged into the default branch but still present locally
7. **Provide recommendations**:
   - **Safe to delete** – merged into default and stale
   - **Review before deleting** – merged but recent, or stale but unmerged

All of this is presented in a **color-coded, terminal-friendly table** (via `rich`), with a concise summary and optional JSON output.

## Safety Guarantees

In v0.1, `git-surgeon` is strictly **read-only**:

- It **never deletes branches**
- It **never rewrites history**
- It **never touches remotes** (no `git push`, `git fetch`, etc.)
- All Git operations are inspection-only:
  - `git rev-parse`
  - `git show-ref`
  - `git for-each-ref`
  - `git branch --merged`
  - `git log -1`

Any future destructive features (e.g., assisted branch deletion) will:
- Be **opt-in**, behind explicit flags
- Require **clear, interactive confirmation**
- Be **well-documented** and separated from read-only analysis

## Exit Codes

- `0` – analysis succeeded
- `1` – general error (e.g., Git not installed, unexpected failure)
- `2` – not a Git repository

## Development

Clone the repo and install dev dependencies:

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

Run tests:

```bash
pytest
```

We aim for high coverage on safety-critical paths (repository detection, Git invocation, and recommendation logic).

## License

MIT License. See `LICENSE` for details.
