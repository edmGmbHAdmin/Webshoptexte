# Branch Protection Rules Configuration

This document outlines the branch protection rules that should be configured for the Webshoptexte Generator repository on GitHub.

## Overview

Branch protection rules help maintain code quality and prevent accidental changes to important branches. These rules should be configured in the repository settings on GitHub.

## Protected Branches

### 1. Main Branch (`main`)

The `main` branch contains production-ready code and should have the strictest protection.

#### Settings to Enable:

- **Require a pull request before merging**
  - ✅ Require approvals: **1** (minimum)
  - ✅ Dismiss stale pull request approvals when new commits are pushed
  - ✅ Require review from CODEOWNERS
  - ✅ Restrict who can dismiss pull request reviews

- **Require status checks to pass before merging**
  - ✅ Require branches to be up to date before merging
  - Required status checks:
    - `continuous-integration/tests`
    - `continuous-integration/lint`
    - `continuous-integration/security-scan`

- **Require conversation resolution before merging**
  - ✅ All conversations must be resolved

- **Require signed commits**
  - ✅ All commits must be signed with GPG

- **Include administrators**
  - ✅ Apply rules to administrators

- **Restrict who can push to matching branches**
  - Only allow:
    - Repository administrators
    - Designated release managers

- **Rules for force pushes and deletions**
  - ❌ Do not allow force pushes
  - ❌ Do not allow deletions

### 2. Develop Branch (`develop`)

The `develop` branch is the main integration branch for ongoing development.

#### Settings to Enable:

- **Require a pull request before merging**
  - ✅ Require approvals: **1** (minimum)
  - ✅ Dismiss stale pull request approvals when new commits are pushed

- **Require status checks to pass before merging**
  - Required status checks:
    - `continuous-integration/tests`
    - `continuous-integration/lint`

- **Require conversation resolution before merging**
  - ✅ All conversations must be resolved

- **Rules for force pushes and deletions**
  - ❌ Do not allow force pushes
  - ✅ Allow deletions (only by administrators)

## How to Configure

### Using GitHub Web Interface:

1. Navigate to **Settings** → **Branches**
2. Click **Add rule** or edit existing rules
3. Enter the branch name pattern (e.g., `main` or `develop`)
4. Configure the protection rules as specified above
5. Click **Create** or **Save changes**

### Using GitHub CLI:

```bash
# Example for main branch
gh api repos/:owner/:repo/branches/main/protection \
  --method PUT \
  --field required_status_checks='{"strict":true,"contexts":["continuous-integration/tests","continuous-integration/lint","continuous-integration/security-scan"]}' \
  --field enforce_admins=true \
  --field required_pull_request_reviews='{"required_approving_review_count":1,"dismiss_stale_reviews":true}' \
  --field restrictions='{"users":[],"teams":["release-managers"]}' \
  --field allow_force_pushes=false \
  --field allow_deletions=false
```

## Additional Recommendations

### 1. Automated Checks

Set up GitHub Actions workflows for:
- Running tests on all pull requests
- Code linting and formatting checks
- Security vulnerability scanning
- Code coverage reporting

### 2. CODEOWNERS File

Create a `.github/CODEOWNERS` file to automatically request reviews from specific team members:

```
# Default owners for everything
* @team-lead @senior-developers

# Specific ownership
/src/agents/ @agent-team
/src/scrapers/ @scraper-team
/docs/ @documentation-team
/config/ @devops-team
```

### 3. Pull Request Templates

Create `.github/pull_request_template.md` to ensure consistent PR information:

```markdown
## Description
<!-- Describe your changes -->

## Related Issue
<!-- Link to related issue -->

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Checklist
- [ ] Tests pass
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
```

## Exceptions and Override Process

In emergency situations where branch protection rules need to be bypassed:

1. **Document the reason** for the override
2. **Get approval** from at least two senior team members
3. **Create an incident report** after the emergency
4. **Review and update** protection rules if needed

## Regular Review

Branch protection rules should be reviewed quarterly to ensure they:
- Still meet the team's needs
- Don't unnecessarily slow down development
- Adequately protect the codebase

## Contact

For questions or requests regarding branch protection rules, contact:
- Repository administrators
- DevOps team
- Project lead