# 📋 Webshoptexte Generator - Agent Registry

## Übersicht aller Subagents

Stand: 28. Januar 2025  
Version: 3.0 (Korrigiert und optimiert)

## ✅ Verfügbare Agents

| Agent | Datei | Tools | Beschreibung | Status |
|-------|-------|-------|--------------|--------|
| **workflow-orchestrator** | workflow-orchestrator.md | Read, Write, Bash, Glob, Grep | Master-Koordinator für den gesamten Workflow | ✅ Ready |
| **excel-analyzer** | excel-analyzer.md | Read, Write, Bash, Glob | Analysiert Excel-Dateien mit Produktdaten | ✅ Ready |
| **keyword-researcher** | keyword-researcher.md | Read, Write | Recherchiert SEO-Keywords für Produkte | ✅ Ready |
| **text-writer** | text-writer.md | Read, Write | Erstellt SEO-optimierte Produkttexte | ✅ Ready |
| **text-reviewer** | text-reviewer.md | Read, Write, Glob | Qualitätssicherung für generierte Texte | ✅ Ready |
| **web-scraper** | web-scraper.md | Read, Write | Sammelt Zusatzinformationen aus dem Web | ✅ Ready |

## 🔄 Workflow-Reihenfolge

```
1. workflow-orchestrator (startet und koordiniert alles)
   ↓
2. excel-analyzer (liest Excel-Datei)
   ↓
3. web-scraper (sammelt Zusatzinfos) [optional]
   ↓
4. keyword-researcher (findet SEO-Keywords)
   ↓
5. text-writer (generiert Produkttexte)
   ↓
6. text-reviewer (prüft Qualität)
   ↓
7. workflow-orchestrator (erstellt finalen Report)
```

## 📂 Datenfluss

```
Excel-Datei
    ↓
data/products.json (excel-analyzer Output)
    ↓
data/web/[artikel_nr].json (web-scraper Output)
    ↓
data/keywords/[artikel_nr].json (keyword-researcher Output)
    ↓
data/enriched/[artikel_nr].json (konsolidierte Daten)
    ↓
output/texts/[artikel_nr].md (text-writer Output)
    ↓
output/quality_report.json (text-reviewer Output)
    ↓
output/finale_texte.xlsx (Finales Ergebnis)
```

## 🚀 Verwendung

### Vollständiger Workflow
```bash
# Option 1: Slash-Command
/start-workflow Produktdaten.xlsx

# Option 2: Direkte Agent-Nutzung
"Verwende workflow-orchestrator um Produktdaten.xlsx zu verarbeiten"
```

### Einzelne Agents testen
```bash
# Excel analysieren
"Nutze excel-analyzer für test.xlsx"

# Keywords recherchieren
"Verwende keyword-researcher für Produkt 1065516"

# Text generieren
"Nutze text-writer für Produkt 1065516"

# Qualität prüfen
"Verwende text-reviewer für alle Texte in output/texts/"
```

## 📋 Agent-Details

### workflow-orchestrator
- **Zweck**: Koordiniert alle anderen Agents
- **Input**: Excel-Datei Pfad
- **Output**: Kompletter Workflow mit finalem Report
- **Besonderheit**: Einziger Agent der andere Agents aufruft

### excel-analyzer
- **Zweck**: Excel-Daten extrahieren und strukturieren
- **Input**: Excel-Datei (.xlsx, .xls)
- **Output**: data/products.json
- **Besonderheit**: Erkennt Hersteller und Produktgruppen automatisch

### keyword-researcher
- **Zweck**: SEO-Keywords für jedes Produkt finden
- **Input**: Produktdaten aus data/products.json
- **Output**: data/keywords/[artikel_nr].json
- **Besonderheit**: Optimiert für deutschen E-Commerce Markt

### text-writer
- **Zweck**: SEO-optimierte Produkttexte erstellen
- **Input**: data/enriched/[artikel_nr].json
- **Output**: output/texts/[artikel_nr].md
- **Besonderheit**: Integriert Keywords natürlich im Text

### text-reviewer
- **Zweck**: Qualität der generierten Texte prüfen
- **Input**: output/texts/*.md
- **Output**: output/quality_report.json
- **Besonderheit**: Bewertet nach 5 Kriterien mit Score 0-100

### web-scraper
- **Zweck**: Zusätzliche Produktinfos sammeln
- **Input**: Produktdaten aus data/products.json
- **Output**: data/web/[artikel_nr].json
- **Besonderheit**: Kennt alle wichtigen Wälzlager-Hersteller

## ⚠️ Wichtige Hinweise

### Korrekte Tool-Namen
- ✅ **Richtig**: Read, Write, Bash, Glob, Grep
- ❌ **Falsch**: , web_search, web_fetch, mcp__*

### Encoding
- Alle Dateien verwenden UTF-8
- Deutsche Umlaute korrekt: ä, ö, ü, ß

### Fehlerbehandlung
- Agents fahren bei Einzelfehlern fort
- Fehler werden in logs/errors.log dokumentiert
- Status wird in status.json getrackt

## 🔧 Troubleshooting

| Problem | Lösung |
|---------|---------|
| Agent nicht gefunden | Prüfe ob Datei in .claude/agents/ existiert |
| Tool unbekannt | Prüfe Tool-Namen in Agent-Header |
| Keine Ausgabe | Prüfe Dateipfade und Schreibrechte |
| Encoding-Fehler | Stelle sicher dass UTF-8 verwendet wird |

## 📊 Performance

| Agent | Durchschnittliche Laufzeit | Max. Produkte |
|-------|---------------------------|---------------|
| excel-analyzer | 2-5 Sekunden | 10.000 |
| keyword-researcher | 3-5 Sekunden/Produkt | Unbegrenzt |
| text-writer | 5-8 Sekunden/Produkt | Unbegrenzt |
| text-reviewer | 2-3 Sekunden/Text | Unbegrenzt |
| web-scraper | 5-10 Sekunden/Produkt | Unbegrenzt |

## 🎯 Best Practices

1. **Immer workflow-orchestrator für komplette Workflows nutzen**
2. **Dateipfade absolut oder relativ zum Projektroot angeben**
3. **Bei großen Datenmengen Batch-Verarbeitung aktivieren**
4. **Regelmäßig status.json für Fortschritt prüfen**
5. **Logs für Debugging nutzen**

---

**Letzte Aktualisierung**: 28. Januar 2025  
**Version**: 3.0  
**Status**: Production Ready