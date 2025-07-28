# Git Setup Guide - Webshoptexte Generator

This guide helps new team members set up Git for the Webshoptexte Generator project.

## Initial Setup

### 1. Install Git

- **Windows**: Download from [git-scm.com](https://git-scm.com/download/win)
- **Mac**: `brew install git`
- **Linux**: `sudo apt-get install git` (Debian/Ubuntu)

### 2. Configure Git Identity

```bash
# Set your global Git identity
git config --global user.name "Your Name"
git config --global user.email "your.email@company.com"

# Or set identity only for this repository
cd /path/to/Webshoptexte_Generator
git config user.name "Your Name"
git config user.email "your.email@company.com"
```

### 3. Configure Line Endings

```bash
# Windows
git config --global core.autocrlf true

# Mac/Linux
git config --global core.autocrlf input
```

### 4. Set Default Branch Name

```bash
# Set default branch name to 'main' for new repositories
git config --global init.defaultBranch main
```

## Cloning the Repository

```bash
# Clone via HTTPS
git clone https://github.com/YOUR_ORG/Webshoptexte_Generator.git

# Clone via SSH (recommended)
git clone git@github.com:YOUR_ORG/Webshoptexte_Generator.git

# Navigate to the project
cd Webshoptexte_Generator
```

## Setting Up SSH Keys (Recommended)

### 1. Generate SSH Key

```bash
# Generate a new SSH key
ssh-keygen -t ed25519 -C "your.email@company.com"

# If ed25519 is not supported, use RSA
ssh-keygen -t rsa -b 4096 -C "your.email@company.com"
```

### 2. Add SSH Key to SSH Agent

```bash
# Windows (Git Bash)
eval $(ssh-agent -s)
ssh-add ~/.ssh/id_ed25519

# Mac
ssh-add --apple-use-keychain ~/.ssh/id_ed25519

# Linux
eval $(ssh-agent -s)
ssh-add ~/.ssh/id_ed25519
```

### 3. Add SSH Key to GitHub

1. Copy your public key:
   ```bash
   # Windows
   clip < ~/.ssh/id_ed25519.pub
   
   # Mac
   pbcopy < ~/.ssh/id_ed25519.pub
   
   # Linux
   cat ~/.ssh/id_ed25519.pub
   ```

2. Go to GitHub → Settings → SSH and GPG keys
3. Click "New SSH key"
4. Paste your key and save

## Recommended Git Configuration

```bash
# Enable colored output
git config --global color.ui auto

# Set default editor (choose one)
git config --global core.editor "code --wait"  # VS Code
git config --global core.editor "notepad"      # Notepad (Windows)
git config --global core.editor "vim"          # Vim

# Configure pull behavior
git config --global pull.rebase false

# Set up aliases for common commands
git config --global alias.co checkout
git config --global alias.br branch
git config --global alias.ci commit
git config --global alias.st status
git config --global alias.unstage 'reset HEAD --'
git config --global alias.last 'log -1 HEAD'
git config --global alias.visual '!gitk'

# Configure merge tool (optional)
git config --global merge.tool vscode
git config --global mergetool.vscode.cmd 'code --wait $MERGED'
```

## GPG Signing (Optional but Recommended)

### 1. Install GPG

- **Windows**: Included with Git for Windows
- **Mac**: `brew install gnupg`
- **Linux**: `sudo apt-get install gnupg`

### 2. Generate GPG Key

```bash
gpg --full-generate-key
# Choose: RSA and RSA, 4096 bits, key doesn't expire
```

### 3. Configure Git to Use GPG

```bash
# List your GPG keys
gpg --list-secret-keys --keyid-format=long

# Configure Git with your GPG key
git config --global user.signingkey YOUR_KEY_ID
git config --global commit.gpgsign true
```

## Project-Specific Setup

### 1. Install Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Install Pre-commit Hooks (when available)

```bash
# Install pre-commit
pip install pre-commit

# Install the git hook scripts
pre-commit install
```

## Troubleshooting

### Line Ending Issues

If you see warnings about line endings:
```bash
# Refresh the repository
git rm --cached -r .
git reset --hard
```

### Permission Denied (SSH)

```bash
# Test SSH connection
ssh -T git@github.com

# Check SSH agent
ssh-add -l

# Add key if needed
ssh-add ~/.ssh/id_ed25519
```

### SSL Certificate Issues

```bash
# Temporary fix (not recommended for production)
git config --global http.sslVerify false

# Better solution: Update certificates
git config --global http.sslCAInfo /path/to/certificate.pem
```

## Useful Git Commands

```bash
# Check current configuration
git config --list

# Check remote URLs
git remote -v

# Update your fork with upstream changes
git fetch upstream
git checkout main
git merge upstream/main

# Clean up local branches
git branch --merged | grep -v "\*" | xargs -n 1 git branch -d

# Undo last commit (keep changes)
git reset --soft HEAD~1

# View commit history with graph
git log --oneline --graph --all
```

## Resources

- [Pro Git Book](https://git-scm.com/book)
- [GitHub Docs](https://docs.github.com)
- [Atlassian Git Tutorial](https://www.atlassian.com/git/tutorials)

## Getting Help

- Check the [CONTRIBUTING.md](../CONTRIBUTING.md) file
- Ask in the team chat
- Contact the DevOps team