---
name: git-surgeon CLI architecture
overview: Design a production-quality, read-only CLI tool for analyzing Git repositories with safety-first principles, clear architecture, and comprehensive documentation.
todos: []
isProject: false
---

# git-surgeon Architecture and Implementation Plan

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



## Module Design

### 1. `cli.py` - Command Line Interface

**Responsibilities:**

- Parse command-line arguments
- Initialize components
- Handle errors gracefully
- Exit codes (0 = success, 1 = error, 2 = not a git repo)

**Command Structure:**

```python
@click.group()
@click.version_option()
def cli():
    """git-surgeon: Safe Git repository analysis tool"""

@cli.command()
@click.option('--stale-days', default=60, type=int, help='Days to consider branch stale')
@click.option('--protected', multiple=True, help='Additional protected branches')
@click.option('--json', is_flag=True, help='Output as JSON')
def analyze(stale_days, protected, json):
    """Analyze the current Git repository"""
```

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

**Pseudocode:**

```python
def is_git_repository(path: str) -> bool:
    """Check if path is a Git repository"""
    git_dir = Path(path) / '.git'
    if git_dir.exists():
        return True
    # Check for worktrees
    if (Path(path) / '.git').is_file():
        return True
    return False

def get_repository_root(start_path: str) -> Optional[str]:
    """Find Git repository root"""
    current = Path(start_path).resolve()
    while current != current.parent:
        if is_git_repository(current):
            return str(current)
        current = current.parent
    return None
```

### 3. `branches.py` - Branch Analysis

**Responsibilities:**

- List all local branches
- Get branch metadata (last commit date, commit hash)
- Determine merge status relative to main/master
- Identify protected branches
- Calculate branch age

**Key Functions:**

```python
def get_local_branches(repo_path: str) -> List[str]:
    """Get all local branch names using 'git branch'"""

def get_branch_last_commit_date(repo_path: str, branch: str) -> datetime:
    """Get last commit date using 'git log -1 --format=%ci'"""

def is_merged_into(repo_path: str, branch: str, target: str) -> bool:
    """Check if branch is merged into target using 'git branch --merged'"""

def get_protected_branches(repo_path: str, additional: List[str]) -> Set[str]:
    """Identify protected branches (main, master, develop + custom)"""
```

**Git Commands Used:**

- `git branch` (list local branches)
- `git branch --merged <branch>` (merged branches)
- `git branch --no-merged <branch>` (unmerged branches)
- `git log -1 --format=%ci <branch>` (last commit date)
- `git show-ref --heads` (verify branch exists)

### 4. `analyzer.py` - Analysis Orchestration

**Responsibilities:**

- Coordinate branch analysis
- Collect all branch data
- Identify stale branches (no commits in N days)
- Identify merged but not deleted branches
- Build analysis result structure

**Data Structure:**

```python
@dataclass
class BranchInfo:
    name: str
    last_commit_date: datetime
    is_merged: bool
    is_protected: bool
    days_since_commit: int

@dataclass
class AnalysisResult:
    repository_path: str
    default_branch: str  # main or master
    branches: List[BranchInfo]
    stale_branches: List[str]
    merged_branches: List[str]
```

**Pseudocode:**

```python
def analyze_repository(repo_path: str, stale_days: int, 
                      protected_branches: List[str]) -> AnalysisResult:
    """Main analysis function"""
    # 1. Detect default branch (main or master)
    default_branch = detect_default_branch(repo_path)
    
    # 2. Get all local branches
    branches = get_local_branches(repo_path)
    
    # 3. Build BranchInfo for each branch
    branch_info_list = []
    for branch in branches:
        info = BranchInfo(
            name=branch,
            last_commit_date=get_branch_last_commit_date(repo_path, branch),
            is_merged=is_merged_into(repo_path, branch, default_branch),
            is_protected=branch in protected_branches,
            days_since_commit=calculate_days_since_commit(...)
        )
        branch_info_list.append(info)
    
    # 4. Identify stale and merged branches
    stale = [b.name for b in branch_info_list 
             if b.days_since_commit >= stale_days and not b.is_protected]
    merged = [b.name for b in branch_info_list 
              if b.is_merged and not b.is_protected]
    
    return AnalysisResult(...)
```

### 5. `recommendations.py` - Recommendation Engine

**Responsibilities:**

- Generate safe-to-delete recommendations
- Generate review-before-deleting recommendations
- Categorize branches by risk level

**Pseudocode:**

```python
def generate_recommendations(result: AnalysisResult) -> Dict[str, List[str]]:
    """Generate categorized recommendations"""
    safe_to_delete = []
    review_before_delete = []
    
    for branch in result.branches:
        if branch.is_protected:
            continue
        
        # Safe: merged AND stale
        if branch.is_merged and branch.days_since_commit >= 60:
            safe_to_delete.append(branch.name)
        # Review: merged but recent, or stale but unmerged
        elif branch.is_merged or branch.days_since_commit >= 60:
            review_before_delete.append(branch.name)
    
    return {
        'safe_to_delete': safe_to_delete,
        'review_before_delete': review_before_delete
    }
```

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

## Safety Guarantees

### Read-Only Operations

All Git commands used are read-only:

- `git branch` (list only)
- `git log` (read history)
- `git show-ref` (read refs)
- `git rev-parse` (parse refs)
- `git merge-base` (find common ancestor)

### No Automatic Actions

- No branch deletion
- No history rewriting
- No remote operations
- All recommendations are informational

### Error Handling

- Graceful failure if not a Git repository
- Clear error messages for missing Git installation
- Handle edge cases (empty repos, no branches, etc.)

## Testing Strategy

### Unit Tests

1. **test_repository.py**: Repository detection and validation
2. **test_branches.py**: Branch listing, merge detection, date parsing
3. **test_analyzer.py**: Analysis logic, stale detection, merged detection
4. **test_recommendations.py**: Recommendation categorization
5. **test_output.py**: Output formatting (colors, tables)

### Integration Tests

- Create temporary Git repositories with known state
- Test against various branch scenarios:
  - Empty repository
  - Single branch
  - Multiple merged/unmerged branches
  - Stale and fresh branches
  - Protected branches

### Test Fixtures (conftest.py)

```python
@pytest.fixture
def temp_git_repo(tmp_path):
    """Create a temporary Git repository for testing"""
    # Initialize repo, create branches, commits
    yield repo_path
    # Cleanup
```

## Implementation Steps

1. **Setup project structure** (pyproject.toml, requirements, .gitignore)
2. **Implement repository.py** (validation logic)
3. **Implement branches.py** (branch analysis)
4. **Implement analyzer.py** (orchestration)
5. **Implement recommendations.py** (categorization)
6. **Implement output.py** (terminal formatting)
7. **Implement cli.py** (command interface)
8. **Write tests** for each module
9. **Update README.md** with usage, safety guarantees, examples
10. **Add error handling** and edge case coverage

## Configuration

For v0.1:

- Protected branches: hardcoded as `main`, `master`, `develop`
- Stale threshold: configurable via `--stale-days` (default: 60)
- Additional protected branches: via `--protected` flag (multiple)

Future (post v0.1):

- Config file support (`.git-surgeon.yaml`)
- Customizable protected branches
- Per-repository settings

## Error Messages

Clear, actionable error messages:

- "Error: Not a Git repository. Run this command from a Git repository root."
- "Error: Git is not installed or not in PATH."
- "Warning: No local branches found."
- "Info: All branches are up to date."

## Exit Codes

- `0`: Success
- `1`: General error (Git not found, analysis failed)
- `2`: Not a Git repository

