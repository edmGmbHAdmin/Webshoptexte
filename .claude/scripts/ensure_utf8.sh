#!/bin/bash
# ensure_utf8.sh - Stelle sicher dass alle Dateien UTF-8 sind

# Setze UTF-8 als Standard
export LANG=de_DE.UTF-8
export LC_ALL=de_DE.UTF-8
export PYTHONIOENCODING=utf-8

echo "========================================="
echo "UTF-8 Encoding sichergestellt"
echo "========================================="
echo "LANG=$LANG"
echo "LC_ALL=$LC_ALL"
echo "PYTHONIOENCODING=$PYTHONIOENCODING"
echo "========================================="

# Funktion zum Prüfen von Dateien
check_encoding() {
    local file=$1
    encoding=$(file -b --mime-encoding "$file")
    if [ "$encoding" != "utf-8" ] && [ "$encoding" != "us-ascii" ]; then
        echo "⚠️  Encoding-Problem: $file ist $encoding (sollte UTF-8 sein)"
        return 1
    fi
    return 0
}

# Prüfe alle HTML-Dateien
if [ -d "output/html" ]; then
    echo "Prüfe HTML-Dateien..."
    for file in output/html/*.html; do
        if [ -f "$file" ]; then
            check_encoding "$file"
        fi
    done
fi

# Prüfe alle JSON-Dateien
if [ -d "data/processed" ]; then
    echo "Prüfe JSON-Dateien..."
    for file in data/processed/*.json; do
        if [ -f "$file" ]; then
            check_encoding "$file"
        fi
    done
fi

echo "========================================="
echo "✅ UTF-8 Check abgeschlossen"
echo "========================================="