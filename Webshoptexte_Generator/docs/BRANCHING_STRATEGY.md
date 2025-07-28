# Branching Strategy - Webshoptexte Generator

## Overview

This document outlines the branching strategy for the Webshoptexte Generator project. We use a modified Git Flow approach that balances structure with flexibility for our team's needs.

## Branch Types and Naming Conventions

### 1. Main Branches (Permanent)

#### `main`
- **Purpose**: Production-ready code
- **Direct commits**: Never (except initial setup)
- **Merges from**: `release/*` branches and `hotfix/*` branches
- **Protected**: Yes, with strict rules

#### `develop`
- **Purpose**: Integration branch for features
- **Direct commits**: Never
- **Merges from**: `feature/*`, `bugfix/*` branches
- **Merges to**: `release/*` branches
- **Protected**: Yes, with moderate rules

### 2. Supporting Branches (Temporary)

#### Feature Branches
- **Naming**: `feature/<descriptive-name>`
- **Examples**: 
  - `feature/add-product-scraper`
  - `feature/excel-import-validation`
  - `feature/multi-language-support`
- **Created from**: `develop`
- **Merged to**: `develop`
- **Lifetime**: Until feature is complete and merged

#### Bugfix Branches
- **Naming**: `bugfix/<issue-number>-<descriptive-name>`
- **Examples**:
  - `bugfix/42-fix-encoding-error`
  - `bugfix/108-correct-api-timeout`
- **Created from**: `develop`
- **Merged to**: `develop`
- **Lifetime**: Until bug is fixed and merged

#### Release Branches
- **Naming**: `release/<version-number>`
- **Examples**:
  - `release/1.0.0`
  - `release/2.1.0`
- **Created from**: `develop`
- **Merged to**: `main` AND `develop`
- **Lifetime**: Until release is deployed

#### Hotfix Branches
- **Naming**: `hotfix/<version-number>`
- **Examples**:
  - `hotfix/1.0.1`
  - `hotfix/2.1.1`
- **Created from**: `main`
- **Merged to**: `main` AND `develop`
- **Lifetime**: Until hotfix is deployed

## Workflow Examples

### 1. Starting a New Feature

```bash
# Update your local develop branch
git checkout develop
git pull origin develop

# Create and switch to feature branch
git checkout -b feature/add-ebay-integration

# Work on your feature
git add .
git commit -m "feat(ebay): add initial API client"

# Push to remote
git push -u origin feature/add-ebay-integration
```

### 2. Creating a Release

```bash
# Create release branch from develop
git checkout develop
git pull origin develop
git checkout -b release/1.2.0

# Perform release activities (update version, final testing)
git commit -m "chore: bump version to 1.2.0"

# Merge to main
git checkout main
git merge --no-ff release/1.2.0
git tag -a v1.2.0 -m "Release version 1.2.0"

# Merge back to develop
git checkout develop
git merge --no-ff release/1.2.0

# Delete release branch
git branch -d release/1.2.0
git push origin --delete release/1.2.0
```

### 3. Emergency Hotfix

```bash
# Create hotfix from main
git checkout main
git pull origin main
git checkout -b hotfix/1.2.1

# Fix the issue
git commit -m "fix: critical security vulnerability"

# Merge to main
git checkout main
git merge --no-ff hotfix/1.2.1
git tag -a v1.2.1 -m "Hotfix version 1.2.1"

# Merge to develop
git checkout develop
git merge --no-ff hotfix/1.2.1

# Clean up
git branch -d hotfix/1.2.1
```

## Best Practices

### 1. Branch Lifetime
- Keep branches short-lived
- Merge feature branches within 1-2 weeks
- Delete branches after merging

### 2. Commit Practices
- Make atomic commits (one logical change)
- Use conventional commit messages
- Commit frequently but meaningfully

### 3. Merging Strategy
- Always use `--no-ff` for merging to main branches
- Squash commits for cleaner history when appropriate
- Resolve conflicts locally before pushing

### 4. Code Reviews
- All code must be reviewed before merging
- Use pull requests for all merges
- Include relevant team members as reviewers

## Version Numbering

We follow Semantic Versioning (SemVer):

- **MAJOR.MINOR.PATCH** (e.g., 2.1.3)
  - **MAJOR**: Breaking changes
  - **MINOR**: New features (backward compatible)
  - **PATCH**: Bug fixes (backward compatible)

### Examples:
- `1.0.0` → `2.0.0`: Breaking API changes
- `1.0.0` → `1.1.0`: New feature added
- `1.0.0` → `1.0.1`: Bug fix

## Conflict Resolution

### When Conflicts Occur:
1. Always resolve conflicts locally
2. Test thoroughly after resolution
3. Communicate with team members involved

### Resolution Process:
```bash
# Update your branch with latest changes
git checkout feature/your-feature
git pull origin develop

# If conflicts exist, resolve them
# Edit conflicted files
git add <resolved-files>
git commit -m "merge: resolve conflicts with develop"
```

## CI/CD Integration

### Automated Actions by Branch:

- **Feature/Bugfix branches**: Run tests, linting
- **Develop branch**: Run full test suite, generate coverage
- **Release branches**: Run full test suite, build artifacts
- **Main branch**: Deploy to production, create release notes

## Team Responsibilities

### Developers:
- Create feature/bugfix branches
- Keep branches up to date
- Write clear commit messages
- Request code reviews

### Team Leads:
- Review and approve pull requests
- Create release branches
- Manage version numbers
- Coordinate releases

### DevOps:
- Maintain CI/CD pipelines
- Monitor branch protection rules
- Handle production deployments

## FAQ

**Q: How often should I sync my feature branch with develop?**
A: At least once daily if develop is active, and always before creating a pull request.

**Q: Can I commit directly to develop?**
A: No, all changes must go through pull requests.

**Q: What if I need to make a quick fix?**
A: Even small changes should go through the proper branch and PR process.

**Q: How do I handle long-running features?**
A: Break them into smaller, mergeable pieces or use feature flags.

## Quick Reference

| Branch Type | Created From | Merged To | Naming Convention |
|------------|--------------|-----------|-------------------|
| feature | develop | develop | feature/description |
| bugfix | develop | develop | bugfix/issue-description |
| release | develop | main & develop | release/version |
| hotfix | main | main & develop | hotfix/version |

## Resources

- [Git Flow](https://nvie.com/posts/a-successful-git-branching-model/)
- [Conventional Commits](https://www.conventionalcommits.org/)
- [Semantic Versioning](https://semver.org/)

For questions about the branching strategy, contact the team lead or DevOps team.