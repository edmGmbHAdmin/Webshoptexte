#!/bin/bash

# Claude Code Doctor - Automatische Diagnose und Heilung

echo "🏥 Claude Code Doctor v2.0"
echo "=========================="

ISSUES=0
FIXED=0

# Funktion für farbige Ausgabe
success() { echo "✅ $1"; }
warning() { echo "⚠️  $1"; ISSUES=$((ISSUES+1)); }
error() { echo "❌ $1"; ISSUES=$((ISSUES+1)); }
fixed() { echo "🔧 $1"; FIXED=$((FIXED+1)); }

# 1. Strukturprüfung
echo -e "\n📁 Checking Directory Structure..."
for dir in agents commands templates scripts config logs; do
  if [ -d ".claude/$dir" ]; then
    success ".claude/$dir exists"
  else
    warning ".claude/$dir missing"
    mkdir -p ".claude/$dir"
    fixed "Created .claude/$dir"
  fi
done

# 2. Agent-Validierung
echo -e "\n🤖 Validating Agents..."
for agent in .claude/agents/*.md; do
  if [ -f "$agent" ]; then
    # Check YAML header
    if ! head -1 "$agent" | grep -q "^---$"; then
      warning "$(basename $agent): Missing YAML header"
    else
      success "$(basename $agent): Valid structure"
    fi
    
    # Check for invalid tools
    if grep -q "Task\|WebSearch\|WebFetch" "$agent"; then
      warning "$(basename $agent): Invalid tool names"
      # Auto-fix
      sed -i 's/WebSearch/web_search/g; s/WebFetch/web_fetch/g; s/Task//g' "$agent" 2>/dev/null
      fixed "Corrected tool names in $(basename $agent)"
    fi
  fi
done

# 3. Konfigurationsprüfung
echo -e "\n⚙️  Checking Configuration..."
if [ -f ".claude/config/master.yaml" ]; then
  success "Master config exists"
else
  warning "Master config missing - creating default"
  cat > .claude/config/master.yaml << 'EOF'
version: "3.0"
behavior:
  always_research_first: true
  verify_before_create: true
  check_existing_files: true
defaults:
  encoding: "utf-8"
  agent_model: "sonnet"
EOF
  fixed "Created default master config"
fi

# 4. Git-Status
echo -e "\n📊 Git Status..."
if [ -d ".git" ]; then
  CHANGES=$(git status --porcelain | wc -l)
  if [ "$CHANGES" -gt 0 ]; then
    warning "$CHANGES uncommitted changes"
  else
    success "Working directory clean"
  fi
else
  warning "Not a git repository"
fi

# 5. Encoding-Fixes
echo -e "\n🔤 Checking Encoding..."
ENCODING_ISSUES=0
for file in $(find . -name "*.md" -o -name "*.txt" 2>/dev/null | head -20); do
  if grep -q "Ã¼\|Ã¤\|Ã¶\|ÃŸ" "$file" 2>/dev/null; then
    sed -i 's/Ã¼/ü/g; s/Ã¤/ä/g; s/Ã¶/ö/g; s/ÃŸ/ß/g' "$file" 2>/dev/null
    fixed "Fixed encoding in $(basename $file)"
    ENCODING_ISSUES=$((ENCODING_ISSUES+1))
  fi
done

if [ "$ENCODING_ISSUES" -eq 0 ]; then
  success "No encoding issues found"
fi

# Zusammenfassung
echo -e "\n📊 Diagnosis Complete"
echo "=========================="
echo "Issues found: $ISSUES"
echo "Issues fixed: $FIXED"
echo "Remaining issues: $((ISSUES - FIXED))"

if [ "$((ISSUES - FIXED))" -eq 0 ]; then
  success "System is healthy! 🎉"
else
  warning "Some issues remain. Run again or fix manually."
fi