# Contributing to Webshoptexte Generator

Thank you for your interest in contributing to the Webshoptexte Generator project! This document provides guidelines and instructions for contributing to the project.

## Table of Contents

1. [Code of Conduct](#code-of-conduct)
2. [Getting Started](#getting-started)
3. [Git Workflow](#git-workflow)
4. [Branching Strategy](#branching-strategy)
5. [Commit Guidelines](#commit-guidelines)
6. [Pull Request Process](#pull-request-process)
7. [Code Style](#code-style)
8. [Testing](#testing)
9. [Documentation](#documentation)

## Code of Conduct

- Be respectful and inclusive
- Welcome newcomers and help them get started
- Focus on constructive criticism
- Respect differing viewpoints and experiences

## Getting Started

1. Fork the repository
2. Clone your fork locally:
   ```bash
   git clone https://github.com/YOUR_USERNAME/Webshoptexte_Generator.git
   cd Webshoptexte_Generator
   ```
3. Add the upstream remote:
   ```bash
   git remote add upstream https://github.com/ORIGINAL_OWNER/Webshoptexte_Generator.git
   ```
4. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   pip install -r requirements.txt
   ```

## Git Workflow

We follow the Git Flow workflow with some modifications:

### 1. Always sync with upstream before starting work:
```bash
git checkout main
git fetch upstream
git merge upstream/main
git push origin main
```

### 2. Create a feature branch:
```bash
git checkout -b feature/your-feature-name
```

### 3. Make your changes and commit regularly:
```bash
git add .
git commit -m "feat: add new feature"
```

### 4. Push to your fork:
```bash
git push origin feature/your-feature-name
```

### 5. Create a Pull Request from your fork to the upstream repository

## Branching Strategy

### Main Branches

- **`main`** - Production-ready code. Protected branch.
- **`develop`** - Integration branch for features. All feature branches merge here first.

### Supporting Branches

- **`feature/*`** - New features and enhancements
  - Created from: `develop`
  - Merge back to: `develop`
  - Naming: `feature/add-excel-parser`, `feature/improve-api-integration`

- **`bugfix/*`** - Bug fixes for development
  - Created from: `develop`
  - Merge back to: `develop`
  - Naming: `bugfix/fix-data-validation`, `bugfix/correct-api-endpoint`

- **`hotfix/*`** - Critical fixes for production
  - Created from: `main`
  - Merge back to: `main` AND `develop`
  - Naming: `hotfix/fix-critical-security-issue`

- **`release/*`** - Prepare for production release
  - Created from: `develop`
  - Merge back to: `main` AND `develop`
  - Naming: `release/1.2.0`

### Branch Protection Rules

- `main` branch:
  - Require pull request reviews (at least 1)
  - Dismiss stale pull request approvals when new commits are pushed
  - Require status checks to pass before merging
  - Require branches to be up to date before merging
  - Include administrators in restrictions

- `develop` branch:
  - Require pull request reviews (at least 1)
  - Require status checks to pass before merging

## Commit Guidelines

We follow the Conventional Commits specification:

### Format
```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types
- **feat**: New feature
- **fix**: Bug fix
- **docs**: Documentation changes
- **style**: Code style changes (formatting, missing semicolons, etc.)
- **refactor**: Code refactoring
- **test**: Adding or updating tests
- **chore**: Maintenance tasks
- **perf**: Performance improvements

### Examples
```bash
feat(scraper): add support for multiple product categories
fix(excel): resolve encoding issues with German characters
docs(api): update API documentation with new endpoints
refactor(agents): simplify agent communication protocol
test(utils): add unit tests for data validation
```

### Commit Best Practices
- Keep commits atomic (one logical change per commit)
- Write clear, descriptive commit messages
- Reference issue numbers when applicable: `fix(api): resolve timeout issue #123`
- Use present tense: "add feature" not "added feature"

## Pull Request Process

1. **Before submitting:**
   - Ensure all tests pass
   - Update documentation if needed
   - Add tests for new functionality
   - Run linting and formatting tools

2. **PR Title Format:**
   - Follow the same convention as commits
   - Example: `feat(excel): add support for bulk import`

3. **PR Description Template:**
   ```markdown
   ## Description
   Brief description of changes

   ## Type of Change
   - [ ] Bug fix
   - [ ] New feature
   - [ ] Breaking change
   - [ ] Documentation update

   ## Testing
   - [ ] Unit tests pass
   - [ ] Integration tests pass
   - [ ] Manual testing completed

   ## Checklist
   - [ ] Code follows project style guidelines
   - [ ] Self-review completed
   - [ ] Documentation updated
   - [ ] No sensitive data exposed
   ```

4. **Review Process:**
   - Address all review comments
   - Request re-review after making changes
   - Keep discussions professional and focused

## Code Style

### Python
- Follow PEP 8
- Use type hints where appropriate
- Maximum line length: 100 characters
- Use Black for formatting
- Use isort for import sorting

### General
- Use meaningful variable and function names
- Add docstrings to all functions and classes
- Keep functions small and focused
- Avoid deep nesting

## Testing

### Requirements
- Write tests for all new features
- Maintain or improve code coverage
- Test edge cases and error conditions

### Running Tests
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_scraper.py
```

### Test Structure
```
tests/
├── unit/           # Unit tests for individual components
├── integration/    # Integration tests for component interactions
└── fixtures/       # Test data and fixtures
```

## Documentation

### Code Documentation
- Use Google-style docstrings
- Document all public APIs
- Include examples in docstrings

### Project Documentation
- Update README.md for significant changes
- Add guides to docs/guides/ for new features
- Keep API documentation in docs/api/ up to date

### Example Docstring
```python
def process_product_data(data: dict, validate: bool = True) -> dict:
    """Process raw product data for web shop text generation.
    
    Args:
        data: Raw product data dictionary
        validate: Whether to validate data before processing
        
    Returns:
        Processed product data ready for text generation
        
    Raises:
        ValidationError: If data validation fails
        
    Example:
        >>> data = {"name": "Ball Bearing", "specs": {...}}
        >>> processed = process_product_data(data)
    """
```

## Questions or Need Help?

- Check existing issues and documentation
- Ask questions in pull request comments
- Contact the maintainers

Thank you for contributing to Webshoptexte Generator!