# Claude Code Aliases - Source this in your shell

# Quick Commands
alias cc-help='cat .claude/commands/help.md'
alias cc-doctor='bash .claude/scripts/doctor.sh'
alias cc-dashboard='bash .claude/scripts/dashboard.sh'
alias cc-agents='ls -la .claude/agents/'
alias cc-logs='tail -f .claude/logs/session.log 2>/dev/null || echo "No logs yet"'
alias cc-backup='tar -czf claude-backup-$(date +%Y%m%d).tar.gz .claude/'

# Workflow Shortcuts  
alias cc-start='echo "Verwende workflow-orchestrator für"'
alias cc-test='echo "Teste mit Beispieldaten"'
alias cc-validate='bash .claude/scripts/doctor.sh --quick'

# Git Integration
alias cc-save='git add -A && git commit -m "Auto-save: $(date)"'
alias cc-status='git status --short'

# Funktionen
cc-new-agent() {
  if [ -z "$1" ]; then
    echo "Usage: cc-new-agent <name>"
    return 1
  fi
  cp .claude/templates/smart-agent.md ".claude/agents/$1.md" 2>/dev/null || echo "Template not found"
  echo "✅ Created .claude/agents/$1.md from template"
}

cc-new-command() {
  if [ -z "$1" ]; then
    echo "Usage: cc-new-command <name>"
    return 1
  fi
  cp .claude/templates/smart-command.md ".claude/commands/$1.md" 2>/dev/null || echo "Template not found"
  echo "✅ Created .claude/commands/$1.md from template"
}