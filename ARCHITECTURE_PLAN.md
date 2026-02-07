# git-surgeon Architecture and Implementation Plan

## Overview

Design a production-quality, read-only CLI tool for analyzing Git repositories with safety-first principles, clear architecture, and comprehensive documentation.

## Project Structure

```
git-surgeon/
├── README.md                 # Updated with architecture, safety guarantees, usage
├── LICENSE                   # Already exists
├── pyproject.toml           # Modern Python packaging (PEP 518)
├── setup.py                 # Fallback for older pip versions
├── requirements.txt          # Development dependencies
├── requirements-dev.txt      # Test dependencies
├── .gitignore               # Python/git-surgeon specific ignores
├── .pre-commit-config.yaml  # Optional: pre-commit hooks
├── src/
│   └── git_surgeon/
│       ├── __init__.py      # Package init, version
│       ├── cli.py           # CLI entry point and command definitions
│       ├── repository.py    # Git repository detection and validation
│       ├── branches.py      # Branch analysis logic
│       ├── analyzer.py      # Main analysis orchestration
│       ├── recommendations.py  # Recommendation generation
│       └── output.py        # Terminal output formatting (colors, tables)
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # Pytest fixtures (test repos, mocks)
│   ├── test_repository.py
│   ├── test_branches.py
│   ├── test_analyzer.py
│   ├── test_recommendations.py
│   └── test_output.py
└── docs/
    └── ARCHITECTURE.md       # Detailed architecture documentation
```

## Technology Stack

- **Python**: 3.8+ (compatible with macOS and Linux)
- **CLI Framework**: `click` (mature, well-documented, supports subcommands)
- **Terminal Output**: `rich` (beautiful formatting, colors, tables, progress bars)
- **Testing**: `pytest` with `pytest-cov` for coverage
- **Git Operations**: Subprocess calls to `git` CLI (plumbing commands where possible)

## Architecture Overview

### Data Flow Diagram

```mermaid
graph TD
    A[CLI Entry Point] -->|parse args| B[Repository Validator]
    B -->|validate| C[Branch Analyzer]
    C -->|collect data| D[Recommendation Engine]
    D -->|generate| E[Output Formatter]
    E -->|display| F[Terminal]
    
    C -->|git commands| G[Git Subprocess]
    B -->|git commands| G
    
    style A fill:#e1f5ff
    style B fill:#fff4e1
    style C fill:#fff4e1
    style D fill:#e8f5e9
    style E fill:#f3e5f5
    style G fill:#ffebee
```

### Component Interaction Diagram

```mermaid
sequenceDiagram
    participant User
    participant CLI as cli.py
    participant Repo as repository.py
    participant Branch as branches.py
    participant Analyzer as analyzer.py
    participant Rec as recommendations.py
    participant Output as output.py
    participant Git as Git Subprocess

    User->>CLI: git-surgeon analyze
    CLI->>Repo: validate_repository()
    Repo->>Git: git rev-parse --git-dir
    Git-->>Repo: .git path
    Repo-->>CLI: repository_path
    
    CLI->>Analyzer: analyze_repository()
    Analyzer->>Branch: get_local_branches()
    Branch->>Git: git branch
    Git-->>Branch: branch list
    Branch-->>Analyzer: branches[]
    
    Analyzer->>Branch: get_branch_metadata()
    Branch->>Git: git log -1 --format=%ci
    Git-->>Branch: commit date
    Branch-->>Analyzer: metadata
    
    Analyzer->>Branch: is_merged_into()
    Branch->>Git: git branch --merged
    Git-->>Branch: merged status
    Branch-->>Analyzer: is_merged
    
    Analyzer->>Analyzer: identify_stale_branches()
    Analyzer->>Analyzer: identify_merged_branches()
    Analyzer-->>CLI: AnalysisResult
    
    CLI->>Rec: generate_recommendations()
    Rec-->>CLI: recommendations dict
    
    CLI->>Output: format_output()
    Output-->>User: formatted results
```

## Module Design

### 1. `cli.py` - Command Line Interface

**Responsibilities:**
- Parse command-line arguments
- Initialize components
- Handle errors gracefully
- Exit codes (0 = success, 1 = error, 2 = not a git repo)

**Command Structure:**
- CLI entry point using Click framework
- `analyze` command with options: `--stale-days`, `--protected` (multiple), `--json`
- Version option support
- Help text for all commands

**Safety Guarantees:**
- No write operations without explicit flags (not in v0.1)
- All Git commands are read-only (`git log`, `git branch`, `git show-ref`, etc.)
- Explicit confirmation required for any future destructive operations

### 2. `repository.py` - Repository Validation

**Responsibilities:**
- Verify current directory is a Git repository
- Detect `.git` directory (or worktree)
- Validate Git is installed and accessible
- Return repository root path

**Key Functions:**
- `is_git_repository()`: Check if path is a Git repository
- `get_repository_root()`: Find Git repository root by traversing up the directory tree
- `validate_git_installed()`: Check if Git is installed and accessible

### 3. `branches.py` - Branch Analysis

**Responsibilities:**
- List all local branches
- Get branch metadata (last commit date, commit hash)
- Determine merge status relative to main/master
- Identify protected branches
- Calculate branch age

**Key Functions:**
- `get_local_branches()`: Get all local branch names using 'git branch'
- `get_branch_last_commit_date()`: Get last commit date using 'git log -1 --format=%ci'
- `is_merged_into()`: Check if branch is merged into target using 'git branch --merged'
- `get_protected_branches()`: Identify protected branches (main, master, develop + custom)
- `detect_default_branch()`: Detect default branch (main or master)

**Git Commands Used:**
- `git branch` (list local branches)
- `git branch --merged <branch>` (merged branches)
- `git branch --no-merged <branch>` (unmerged branches)
- `git log -1 --format=%ci <branch>` (last commit date)
- `git show-ref --heads` (verify branch exists)
- `git rev-parse --abbrev-ref HEAD` (current branch)

### 4. `analyzer.py` - Analysis Orchestration

**Responsibilities:**
- Coordinate branch analysis
- Collect all branch data
- Identify stale branches (no commits in N days)
- Identify merged but not deleted branches
- Build analysis result structure

**Data Structure:**
- `BranchInfo`: Contains name, last_commit_date, is_merged, is_protected, days_since_commit, commit_hash
- `AnalysisResult`: Contains repository_path, default_branch, branches list, stale_branches, merged_branches, total_branches, protected_branches

**Main Function:**
- `analyze_repository()`: Orchestrates the analysis process
  - Detects default branch (main or master)
  - Gets all local branches
  - Builds BranchInfo for each branch
  - Identifies stale and merged branches
  - Returns AnalysisResult

### 5. `recommendations.py` - Recommendation Engine

**Responsibilities:**
- Generate safe-to-delete recommendations
- Generate review-before-deleting recommendations
- Categorize branches by risk level

**Key Functions:**
- `generate_recommendations()`: Categorizes branches into safe_to_delete and review_before_delete
  - Safe: merged AND stale (>= stale_days)
  - Review: merged but recent, or stale but unmerged
- `get_recommendation_reason()`: Returns human-readable reason for recommendation

### 6. `output.py` - Terminal Output

**Responsibilities:**
- Format analysis results for terminal
- Color-code output (green=safe, yellow=review, red=protected)
- Create readable tables using `rich`
- Support JSON output option

**Output Format:**
```
git-surgeon analyze

Repository: /path/to/repo
Default branch: main

Branch Analysis:
┌──────────────┬──────────────────┬──────────┬─────────────┐
│ Branch       │ Last Commit      │ Status   │ Days Old    │
├──────────────┼──────────────────┼──────────┼─────────────┤
│ main         │ 2024-01-15       │ protected│ -           │
│ feature/xyz  │ 2023-10-01       │ merged   │ 107         │
│ bugfix/abc   │ 2024-01-10       │ unmerged │ 5           │
└──────────────┴──────────────────┴──────────┴─────────────┘

Recommendations:

✅ Safe to Delete (merged and stale):
  • feature/xyz

⚠️  Review Before Deleting:
  • bugfix/abc (unmerged, but stale)

📊 Summary:
  • Total branches: 3
  • Stale branches: 2
  • Merged branches: 1
```

**Key Functions:**
- `format_output()`: Formats and displays analysis results using Rich library
  - Creates formatted table with branch information
  - Displays recommendations with color coding
  - Shows summary statistics
- `output_json()`: Outputs results as JSON for scripting/automation

## Safety Guarantees

### Read-Only Operations

All Git commands used are read-only:
- `git branch` (list only)
- `git log` (read history)
- `git show-ref` (read refs)
- `git rev-parse` (parse refs)
- `git merge-base` (find common ancestor)

**No write operations:**
- No `git branch -d` or `git branch -D`
- No `git push` or `git fetch`
- No `git reset` or `git rebase`
- No `git commit` or `git tag`

### No Automatic Actions

- No branch deletion
- No history rewriting
- No remote operations
- All recommendations are informational

### Error Handling

- Graceful failure if not a Git repository
- Clear error messages for missing Git installation
- Handle edge cases (empty repos, no branches, etc.)
- Safe Git command execution with timeout protection
- Proper exception handling for Git command failures

## Testing Strategy

### Unit Tests

1. **test_repository.py**: Repository detection and validation
   - Test `is_git_repository()` with various directory structures
   - Test `get_repository_root()` with nested directories
   - Test `validate_git_installed()` with/without Git

2. **test_branches.py**: Branch listing, merge detection, date parsing
   - Test `get_local_branches()` with various branch configurations
   - Test `is_merged_into()` with merged/unmerged branches
   - Test `get_branch_last_commit_date()` date parsing
   - Test `detect_default_branch()` with main/master scenarios

3. **test_analyzer.py**: Analysis logic, stale detection, merged detection
   - Test `analyze_repository()` with various branch states
   - Test stale branch identification
   - Test merged branch identification
   - Test protected branch handling

4. **test_recommendations.py**: Recommendation categorization
   - Test `generate_recommendations()` with various scenarios
   - Test safe-to-delete logic
   - Test review-before-delete logic

5. **test_output.py**: Output formatting (colors, tables)
   - Test table generation
   - Test JSON output
   - Test color coding

### Integration Tests

- Create temporary Git repositories with known state
- Test against various branch scenarios:
  - Empty repository
  - Single branch
  - Multiple merged/unmerged branches
  - Stale and fresh branches
  - Protected branches

### Test Fixtures (conftest.py)

**Fixture: `temp_git_repo`**
- Creates a temporary Git repository for testing
- Initializes Git with test user configuration
- Creates initial commit
- Handles cleanup automatically

**Fixture: `repo_with_branches`**
- Creates a repository with multiple branches
- Sets up merged and unmerged branch scenarios
- Useful for testing branch analysis logic

### Test Coverage Goals

- Minimum 80% code coverage
- 100% coverage for safety-critical functions
- All error paths tested
- Edge cases covered (empty repos, single branch, etc.)

## Implementation Steps

1. **Setup project structure** (pyproject.toml, requirements, .gitignore)
   - Create `pyproject.toml` with project metadata
   - Create `requirements.txt` and `requirements-dev.txt`
   - Create `.gitignore` for Python projects
   - Set up basic package structure

2. **Implement repository.py** (validation logic)
   - Implement `is_git_repository()`
   - Implement `get_repository_root()`
   - Implement `validate_git_installed()`
   - Add error handling

3. **Implement branches.py** (branch analysis)
   - Implement `get_local_branches()`
   - Implement `get_branch_last_commit_date()`
   - Implement `is_merged_into()`
   - Implement `get_protected_branches()`
   - Implement `detect_default_branch()`

4. **Implement analyzer.py** (orchestration)
   - Define data classes (`BranchInfo`, `AnalysisResult`)
   - Implement `analyze_repository()`
   - Add error handling for edge cases

5. **Implement recommendations.py** (categorization)
   - Implement `generate_recommendations()`
   - Implement `get_recommendation_reason()`
   - Add logic for safe vs review categories

6. **Implement output.py** (terminal formatting)
   - Set up `rich` console
   - Implement `format_output()` with tables
   - Implement `output_json()` for JSON mode
   - Add color coding

7. **Implement cli.py** (command interface)
   - Set up Click command group
   - Implement `analyze` command
   - Wire up all components
   - Add error handling and exit codes

8. **Write tests** for each module
   - Unit tests for each function
   - Integration tests with test repositories
   - Test error cases

9. **Update README.md** with usage, safety guarantees, examples
   - Installation instructions
   - Usage examples
   - Safety guarantees documentation
   - Contributing guidelines

10. **Add error handling** and edge case coverage
    - Handle empty repositories
    - Handle repositories with no branches
    - Handle Git not installed
    - Handle malformed Git data

## Configuration

### For v0.1:

- **Protected branches**: hardcoded as `main`, `master`, `develop`
- **Stale threshold**: configurable via `--stale-days` (default: 60)
- **Additional protected branches**: via `--protected` flag (multiple)

### Future (post v0.1):

- Config file support (`.git-surgeon.yaml`)
- Customizable protected branches per repository
- Per-repository settings
- Global user settings

## Error Messages

Clear, actionable error messages:

- "Error: Not a Git repository. Run this command from a Git repository root."
- "Error: Git is not installed or not in PATH."
- "Warning: No local branches found."
- "Info: All branches are up to date."
- "Error: Failed to analyze repository: <reason>"

## Exit Codes

- `0`: Success
- `1`: General error (Git not found, analysis failed)
- `2`: Not a Git repository

## Command-Line Interface Design

### Primary Command

```bash
git-surgeon analyze [OPTIONS]
```

### Options

- `--stale-days INTEGER`: Days to consider a branch stale (default: 60)
- `--protected TEXT`: Additional protected branches (can be used multiple times)
- `--json`: Output results as JSON instead of formatted text
- `--help`: Show help message
- `--version`: Show version number

### Examples

```bash
# Basic analysis
git-surgeon analyze

# Custom stale threshold
git-surgeon analyze --stale-days 30

# Add custom protected branch
git-surgeon analyze --protected release/v1.0 --protected hotfix/critical

# JSON output for scripting
git-surgeon analyze --json

# Combined options
git-surgeon analyze --stale-days 90 --protected staging --json
```

## Dependencies

### Runtime Dependencies (requirements.txt)

```
click>=8.0.0
rich>=13.0.0
```

### Development Dependencies (requirements-dev.txt)

```
pytest>=7.0.0
pytest-cov>=4.0.0
pytest-mock>=3.10.0
black>=23.0.0
flake8>=6.0.0
mypy>=1.0.0
```

## Project Metadata (pyproject.toml)

```toml
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "git-surgeon"
version = "0.1.0"
description = "A safe, read-only CLI tool for analyzing Git repositories"
readme = "README.md"
requires-python = ">=3.8"
license = {text = "MIT"}
authors = [
    {name = "Arjun Panse", email = "your-email@example.com"}
]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.8",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
]
dependencies = [
    "click>=8.0.0",
    "rich>=13.0.0",
]

[project.scripts]
git-surgeon = "git_surgeon.cli:cli"

[project.urls]
Homepage = "https://github.com/yourusername/git-surgeon"
Issues = "https://github.com/yourusername/git-surgeon/issues"

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]

[tool.black]
line-length = 100
target-version = ['py38']

[tool.mypy]
python_version = "3.8"
warn_return_any = true
warn_unused_configs = true
```

## Security Considerations

1. **Command Injection Prevention**
   - Never use user input directly in Git commands
   - Validate all branch names before passing to Git
   - Use subprocess with proper argument lists (not shell=True)

2. **Path Traversal Prevention**
   - Validate repository paths
   - Use absolute paths when executing Git commands
   - Sanitize file paths

3. **Resource Limits**
   - Set timeouts on Git commands
   - Limit output size for large repositories
   - Handle repositories with thousands of branches gracefully

## Performance Considerations

1. **Efficient Git Commands**
   - Batch operations where possible
   - Use Git plumbing commands for better performance
   - Cache results when appropriate

2. **Large Repository Handling**
   - Stream output for large branch lists
   - Provide progress indicators for long operations
   - Consider pagination for very large outputs

## Documentation Requirements

### README.md Sections

1. **Introduction**: What is git-surgeon?
2. **Installation**: How to install
3. **Quick Start**: Basic usage examples
4. **Features**: What it does (v0.1)
5. **Safety Guarantees**: Read-only operations, no auto-fixes
6. **Usage**: Command reference with examples
7. **Configuration**: Options and flags
8. **Contributing**: How to contribute
9. **License**: MIT License

### Code Documentation

- Docstrings for all public functions (Google style)
- Type hints for all function signatures
- Inline comments for complex logic
- Architecture documentation in `docs/ARCHITECTURE.md`

## Future Enhancements (Post v0.1)

1. **Additional Analysis**
   - Detect branches with uncommitted changes
   - Identify branches diverged from main
   - Find branches with force-pushed history
   - Detect branches with no remote tracking

2. **Interactive Mode**
   - Interactive branch selection for deletion (future)
   - Confirmation prompts for destructive operations

3. **Remote Analysis**
   - Compare local vs remote branches
   - Detect branches deleted on remote
   - Identify branches to sync

4. **Reporting**
   - Generate HTML reports
   - Export to CSV
   - Integration with CI/CD

5. **Configuration Files**
   - `.git-surgeon.yaml` per repository
   - Global user configuration
   - Team-wide defaults

## Conclusion

This architecture provides a solid foundation for a production-quality CLI tool that prioritizes safety, clarity, and maintainability. The modular design allows for easy testing and future extensions while maintaining strict read-only guarantees in the default mode.
