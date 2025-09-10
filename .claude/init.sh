#!/bin/bash

# Claude Code Initialization Script
# Wird bei JEDEM Start ausgeführt

echo "🚀 Initializing Claude Code Optimized Environment..."

# 1. Environment Setup
export CLAUDE_HOME="$(pwd)/.claude"
export PATH="$CLAUDE_HOME/scripts:$PATH"

# 2. Load Configuration
if [ -f "$CLAUDE_HOME/config/master.yaml" ]; then
  echo "✅ Configuration loaded"
else
  echo "⚠️  No config found - creating default..."
fi

# 3. Source Aliases
if [ -f "$CLAUDE_HOME/config/aliases.sh" ]; then
  source "$CLAUDE_HOME/config/aliases.sh"
  echo "✅ Aliases activated"
fi

# 4. Quick Health Check
AGENT_COUNT=$(ls -1 $CLAUDE_HOME/agents/*.md 2>/dev/null | wc -l)
echo "✅ $AGENT_COUNT agents available"

# 5. Show Today's Tips
TIPS=(
  "Tipp: Nutze 'cc-doctor' für System-Diagnose"
  "Tipp: 'cc-dashboard' zeigt Live-Status"
  "Tipp: Bei Unsicherheit erst 'cc-help'"
  "Tipp: 'cc-new-agent NAME' erstellt neuen Agent"
  "Tipp: Regelmäßig 'cc-backup' ausführen"
)
echo "💡 ${TIPS[$RANDOM % ${#TIPS[@]}]}"

# 6. Check for Updates
if [ -f "$CLAUDE_HOME/VERSION" ]; then
  echo "📌 Version: $(cat $CLAUDE_HOME/VERSION)"
fi

# 7. Git Reminder
if [ -d ".git" ]; then
  CHANGES=$(git status --porcelain 2>/dev/null | wc -l)
  if [ "$CHANGES" -gt 0 ]; then
    echo "⚠️  $CHANGES uncommitted changes - run 'cc-save'"
  fi
fi

echo "✅ Ready! Type 'cc-help' for commands"