# CI/CD Pipeline Setup Guide

Complete guide for setting up and using the GitHub Actions CI/CD pipeline for the LLM Orchestrator project.

## 📋 Table of Contents

- [Overview](#overview)
- [Files Created](#files-created)
- [Quick Start](#quick-start)
- [Repository Configuration](#repository-configuration)
- [Local Development Setup](#local-development-setup)
- [CI Pipeline Details](#ci-pipeline-details)
- [Troubleshooting](#troubleshooting)
- [Status Badges](#status-badges)

---

## Overview

This CI/CD pipeline provides:

- ✅ **Automated Testing** - Run tests on multiple Python versions (3.9-3.12)
- ✅ **Code Quality** - Black, Ruff, MyPy checks
- ✅ **Security Scanning** - Bandit, Safety, pip-audit
- ✅ **Coverage Enforcement** - 80%+ code coverage required
- ✅ **Pre-commit Hooks** - Catch issues before committing
- ✅ **Automated Dependencies** - Dependabot weekly updates
- ✅ **Build Verification** - Ensure package builds correctly

## Files Created

### GitHub Actions Workflows

- **`.github/workflows/ci.yml`** - Main CI pipeline
  - Lint job (Black, Ruff, MyPy)
  - Test job (matrix: Python 3.9-3.12)
  - Security job (Bandit, Safety, pip-audit)
  - Build job (package build verification)

### Configuration Files

- **`.github/dependabot.yml`** - Automated dependency updates
- **`.pre-commit-config.yaml`** - Pre-commit hooks configuration
- **`.github/pull_request_template.md`** - PR template with checklist
- **`pyproject.toml`** - Updated with tool configurations

---

## Quick Start

### 1. Enable GitHub Actions

GitHub Actions should be enabled by default. Verify in your repository:

```
Settings > Actions > General > Actions permissions
✓ Allow all actions and reusable workflows
```

### 2. Install Development Dependencies

```bash
# Install all dev dependencies including pre-commit
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### 3. Test Locally

```bash
# Run pre-commit checks (matches CI)
pre-commit run --all-files

# Run tests with coverage
pytest -m "not integration" --cov=llm_orchestrator --cov-report=term

# Run security checks
bandit -r llm_orchestrator/ --severity-level medium
safety check
pip-audit
```

### 4. Make a Test Commit

```bash
# Create a test branch
git checkout -b test-ci-setup

# Make a small change (e.g., add a comment)
echo "# CI/CD test" >> README.md

# Commit (pre-commit hooks will run)
git add README.md
git commit -m "test: Verify CI/CD pipeline"

# Push to GitHub
git push -u origin test-ci-setup
```

### 5. Verify CI Runs

- Go to your repository on GitHub
- Click **Actions** tab
- You should see the CI workflow running
- All jobs (lint, test, security, build) should pass

---

## Repository Configuration

### Branch Protection Rules

Configure branch protection for `main` and `mvp` branches:

**Settings > Branches > Add rule**

```
Branch name pattern: main

✓ Require a pull request before merging
  ✓ Require approvals: 1
  ✓ Dismiss stale pull request approvals when new commits are pushed

✓ Require status checks to pass before merging
  ✓ Require branches to be up to date before merging
  Status checks required:
    - Lint and Format Check
    - Test (Python 3.9)
    - Test (Python 3.10)
    - Test (Python 3.11)
    - Test (Python 3.12)
    - Security Scanning
    - Build Package
    - All CI Checks Passed

✓ Require conversation resolution before merging

✓ Do not allow bypassing the above settings (optional)
```

### Enable Security Features

**Settings > Security > Code security and analysis**

```
✓ Dependency graph
✓ Dependabot alerts
✓ Dependabot security updates
✓ Secret scanning
```

### GitHub Secrets (Optional)

For future PyPI releases or other integrations:

**Settings > Secrets and variables > Actions > New repository secret**

```
Name: PYPI_API_TOKEN
Value: <your-pypi-token>
```

---

## Local Development Setup

### Prerequisites

- Python 3.9 or higher
- Git
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/awoods187/python-llm-orchestrator.git
cd python-llm-orchestrator

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dev dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### Pre-commit Hooks

Pre-commit hooks run automatically before each commit:

```bash
# Manual run on all files
pre-commit run --all-files

# Manual run on specific files
pre-commit run --files llm_orchestrator/orchestrator.py

# Update hook versions
pre-commit autoupdate

# Bypass hooks (not recommended)
git commit --no-verify
```

### Development Workflow

```bash
# 1. Create feature branch
git checkout -b feature/my-feature

# 2. Make changes
# ... edit files ...

# 3. Run checks locally (faster feedback)
pre-commit run --all-files

# 4. Run tests
pytest -m "not integration"

# 5. Check coverage
pytest --cov=llm_orchestrator --cov-report=html
open htmlcov/index.html

# 6. Commit (hooks run automatically)
git add .
git commit -m "feat: Add new feature"

# 7. Push to GitHub
git push -u origin feature/my-feature

# 8. Create PR on GitHub
# CI will run automatically
```

---

## CI Pipeline Details

### Job 1: Lint and Format Check

**Runs**: Black, Ruff, MyPy

**Purpose**: Ensure code formatting and style consistency

**Fails if**:
- Code is not formatted with Black
- Ruff linting errors exist
- MyPy type errors exist (advisory only)

**Fix locally**:
```bash
# Auto-fix formatting
black llm_orchestrator/

# Auto-fix some linting issues
ruff check --fix llm_orchestrator/

# Type check
mypy llm_orchestrator/
```

### Job 2: Test (Matrix)

**Runs on**: Python 3.9, 3.10, 3.11, 3.12

**Purpose**: Ensure compatibility across Python versions

**Fails if**:
- Any test fails
- Coverage drops below 80%

**Fix locally**:
```bash
# Run tests
pytest -m "not integration"

# With coverage
pytest --cov=llm_orchestrator --cov-report=term

# Run specific test
pytest llm_orchestrator/tests/test_config.py -v
```

### Job 3: Security Scanning

**Runs**: Bandit, Safety, pip-audit

**Purpose**: Identify security vulnerabilities

**Fails if**:
- High severity security issues found (advisory only)

**Fix locally**:
```bash
# Security linting
bandit -r llm_orchestrator/

# Dependency vulnerabilities
safety check

# Supply chain security
pip-audit
```

### Job 4: Build Package

**Purpose**: Verify package builds correctly

**Fails if**:
- Package build fails
- Installation fails
- Package metadata invalid

**Fix locally**:
```bash
# Build package
python -m build

# Check with twine
twine check dist/*

# Test install
pip install dist/*.whl
```

### Job 5: All Checks Passed

**Purpose**: Meta-job for branch protection

**Requires**: All other jobs to pass

This job simplifies branch protection - you only need to require "All CI Checks Passed" instead of listing every individual job.

---

## Troubleshooting

### Pre-commit Hook Issues

**Problem**: Pre-commit hooks fail or are slow

**Solution**:
```bash
# Clear cache
pre-commit clean

# Update to latest hook versions
pre-commit autoupdate

# Run individual hook
pre-commit run black --all-files
```

### Coverage Failures

**Problem**: Coverage below 80%

**Solution**:
```bash
# Generate coverage report
pytest --cov=llm_orchestrator --cov-report=html

# Open report
open htmlcov/index.html

# Add tests for uncovered lines
# Or add coverage exclusions in pyproject.toml
```

### CI Failing, Local Passing

**Problem**: CI fails but tests pass locally

**Possible causes**:
1. Different Python version
2. Missing dependency
3. Environment-specific issue

**Solution**:
```bash
# Test with specific Python version
python3.9 -m pytest
python3.12 -m pytest

# Verify dependencies match
pip freeze > local-requirements.txt
# Compare with CI environment
```

### Dependabot PR Conflicts

**Problem**: Dependabot PRs have conflicts

**Solution**:
```bash
# Rebase Dependabot PR
gh pr checkout <PR-number>
git rebase main
git push --force-with-lease
```

### Security Scan Warnings

**Problem**: Security tools report false positives

**Solution**:

Edit `pyproject.toml`:
```toml
[tool.bandit]
skips = ["B101"]  # Add test ID to skip
```

Or add inline comments:
```python
result = eval(user_input)  # nosec B307
```

---

## Status Badges

Add these badges to your README.md:

```markdown
![CI](https://github.com/awoods187/python-llm-orchestrator/workflows/CI/badge.svg)
![Python](https://img.shields.io/badge/python-3.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)
```

**With Codecov** (if configured):
```markdown
![Coverage](https://codecov.io/gh/awoods187/python-llm-orchestrator/branch/main/graph/badge.svg)
```

---

## Performance Optimization

### Caching

The CI pipeline uses caching to speed up runs:

- **Pip cache**: Cached dependencies (saves ~30-60s)
- **Cache key**: Based on `pyproject.toml` hash

### Parallel Execution

All jobs run in parallel:

- Lint: ~1-2 minutes
- Test (each Python version): ~2-3 minutes
- Security: ~2-3 minutes
- Build: ~1-2 minutes

**Total runtime**: ~3-5 minutes (with cache)

### Path Filtering

CI skips on:
- Markdown files (`**.md`)
- Documentation (`docs/**`)
- Examples (`examples/**`)
- License file

This saves resources on documentation-only changes.

---

## Best Practices

### Commit Messages

Follow conventional commits:

```
feat: Add new provider adapter
fix: Correct token calculation
docs: Update README with examples
test: Add coverage for edge cases
ci: Update workflow configuration
refactor: Simplify cost tracking logic
perf: Optimize model caching
```

### PR Workflow

1. ✅ Create feature branch
2. ✅ Make changes with tests
3. ✅ Run pre-commit locally
4. ✅ Push to GitHub
5. ✅ Create PR with description
6. ✅ Wait for CI to pass
7. ✅ Address review feedback
8. ✅ Squash and merge

### Code Coverage

- Target: 80%+ (currently enforced)
- Focus on critical paths
- Skip integration tests requiring API keys
- Use `# pragma: no cover` sparingly

### Security

- Never commit secrets
- Review Dependabot PRs weekly
- Address high-severity issues immediately
- Keep dependencies up to date

---

## Additional Resources

- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Pre-commit Documentation](https://pre-commit.com/)
- [pytest Documentation](https://docs.pytest.org/)
- [Black Documentation](https://black.readthedocs.io/)
- [Ruff Documentation](https://beta.ruff.rs/docs/)

---

## Support

For issues or questions:

1. Check this guide
2. Review workflow logs in Actions tab
3. Search existing issues
4. Create new issue with workflow logs

---

**Last Updated**: 2024-10-27
**Status**: ✅ Production Ready
