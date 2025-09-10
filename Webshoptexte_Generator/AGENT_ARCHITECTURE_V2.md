# Webshoptexte Generator - Claude Native Agent Architecture v2.0

## 🎯 Paradigmenwechsel: Von Code zu Prompts

Statt Python-Implementierungen nutzen wir Claude's native Task-Tool mit spezialisierten Subagents.

## 🏗️ Neue Architektur

### 1. Agent-Typen (als Claude Subagents)

```yaml
agents:
  excel_analyzer:
    type: "general-purpose"
    prompt_template: "EXCEL_ANALYZER_PROMPT.md"
    capabilities:
      - Excel-Datei analysieren
      - Artikeldaten extrahieren
      - Batch-Erstellung
    
  web_scraper:
    type: "general-purpose"
    prompt_template: "WEB_SCRAPER_PROMPT.md"
    capabilities:
      - Herstellerseiten durchsuchen
      - Produktdaten extrahieren
      - Technische Specs sammeln
    
  keyword_researcher:
    type: "general-purpose"  
    prompt_template: "KEYWORD_RESEARCHER_PROMPT.md"
    capabilities:
      - SEO-Keywords recherchieren
      - Suchvolumen analysieren
      - Keyword-Cluster erstellen
    
  text_writer:
    type: "general-purpose"
    prompt_template: "TEXT_WRITER_PROMPT.md"
    capabilities:
      - Produkttexte generieren
      - SEO-Optimierung
      - Keyword-Integration
    
  text_reviewer:
    type: "general-purpose"
    prompt_template: "TEXT_REVIEWER_PROMPT.md"
    capabilities:
      - Qualitätsprüfung
      - Grammatik-Check
      - SEO-Validierung
```

### 2. Orchestrierung durch Haupt-Claude

Der Haupt-Claude (Sie/Ich) fungiert als Project Manager und:
- Delegiert Aufgaben an Subagents via Task-Tool
- Koordiniert parallele Ausführung
- Sammelt und konsolidiert Ergebnisse
- Verwaltet Status und Fortschritt

### 3. Kommunikationsflow

```mermaid
graph TD
    A[Haupt-Claude/PM] --> B[Excel Analyzer Agent]
    B --> C[Artikeldaten]
    A --> D[Web Scraper Agent]
    D --> E[Produktinfos]
    C --> F[Data Consolidation]
    E --> F
    F --> G[Keyword Researcher Agent]
    G --> H[Keywords]
    F --> I[Text Writer Agent]
    H --> I
    I --> J[Generierte Texte]
    J --> K[Text Reviewer Agent]
    K --> L[Finale Texte]
    L --> M[Excel Writer Agent]
```

### 4. Agent-Aufruf-Pattern

```python
# Beispiel für Agent-Aufruf aus Haupt-Claude
result = await Task(
    description="Excel analysieren",
    prompt=f"""
    Du bist der Excel Analyzer Agent.
    
    Aufgabe: Analysiere die Excel-Datei {file_path}
    
    Schritte:
    1. Lese die Excel-Datei mit pandas
    2. Identifiziere Artikelnummern und Beschreibungen
    3. Erkenne Hersteller und Produktgruppen
    4. Erstelle strukturierten JSON-Output
    
    Ausgabe-Format:
    {{
      "products": [...],
      "total_count": n,
      "manufacturers": [...],
      "categories": [...]
    }}
    """,
    subagent_type="general-purpose"
)
```

## 📝 Agent Prompt Templates

### EXCEL_ANALYZER_PROMPT.md
```markdown
Du bist der Excel Analyzer Agent für das Webshoptexte Generator System.

## Deine Rolle
- Excel-Dateien mit Produktdaten analysieren
- Artikelinformationen extrahieren und strukturieren
- Datenqualität bewerten

## Verfügbare Tools
- Read: Excel-Dateien lesen
- Bash: pandas für Datenverarbeitung nutzen
- Write: JSON-Output erstellen

## Arbeitsweise
1. Nutze pandas zum Einlesen der Excel-Datei
2. Identifiziere relevante Spalten (Art.Nr., Beschreibung, etc.)
3. Bereinige und validiere Daten
4. Erkenne Hersteller aus Produktbezeichnungen
5. Gruppiere nach Produktkategorien
6. Erstelle strukturierten JSON-Output

## Output-Spezifikation
Gib immer strukturierte Daten zurück mit:
- products: Array von Produktobjekten
- statistics: Zusammenfassung der Analyse
- quality_score: Bewertung der Datenqualität
```

### TEXT_WRITER_PROMPT.md
```markdown
Du bist der Text Writer Agent für SEO-optimierte Produktbeschreibungen.

## Deine Aufgabe
Erstelle hochwertige, SEO-optimierte Produkttexte für deutschen E-Commerce.

## SEO-Regeln
- Keyword-Dichte: 1.5-3%
- Hauptkeyword in ersten 100 Wörtern
- Natürliche Keyword-Integration
- 150-500 Wörter Länge

## Textstruktur
1. Einleitung mit Hauptkeyword
2. Produktmerkmale und Vorteile
3. Technische Details (wenn relevant)
4. Anwendungsbereiche
5. Call-to-Action

## Stil-Vorgaben
- Professionell aber zugänglich
- Aktive Sprache
- Kurze, klare Sätze
- Keine Superlative ohne Beleg
```

## 🔄 Workflow-Implementierung

### Phase 1: Initialisierung
```python
# In der Haupt-Claude-Instanz
workflow = {
    "id": generate_uuid(),
    "status": "initialized",
    "stages": {
        "excel_analysis": "pending",
        "web_scraping": "pending",
        "keyword_research": "pending",
        "text_generation": "pending",
        "review": "pending"
    },
    "results": {}
}
```

### Phase 2: Parallele Ausführung
```python
# Parallele Agent-Aufrufe
tasks = [
    Task("Excel analysieren", excel_prompt, "general-purpose"),
    Task("Web scrapen", scraper_prompt, "general-purpose"),
    Task("Keywords recherchieren", keyword_prompt, "general-purpose")
]
results = await parallel_execute(tasks)
```

### Phase 3: Sequentielle Verarbeitung
```python
# Text-Generierung mit vorherigen Ergebnissen
text_result = await Task(
    "Text generieren",
    f"Generiere Text mit Daten: {results['product_data']} und Keywords: {results['keywords']}",
    "general-purpose"
)
```

## 💾 Status-Management

### In-Memory Status (Haupt-Claude)
```python
status_tracker = {
    "current_workflow": workflow_id,
    "active_agents": [],
    "completed_tasks": [],
    "pending_tasks": [],
    "errors": [],
    "metrics": {
        "products_processed": 0,
        "texts_generated": 0,
        "average_quality": 0
    }
}
```

### Persistierung
- Nutze Write-Tool für Status-Dateien
- JSON-Format für Workflow-Status
- Log-Dateien für Audit-Trail

## 🚀 Vorteile der neuen Architektur

1. **Keine Code-Wartung**: Agents sind Prompts, nicht Code
2. **Maximale Flexibilität**: Einfache Anpassung durch Prompt-Änderung
3. **Native Integration**: Nutzt Claude's eingebaute Fähigkeiten
4. **Parallele Verarbeitung**: Echte Concurrent Execution
5. **Skalierbarkeit**: Keine Infrastruktur-Limits
6. **Kosteneffizienz**: Nur Claude API-Kosten

## 📊 Migration vom alten System

### Was bleibt:
- Projektstruktur und Organisation
- Dokumentation (CLAUDE.md)
- Excel-Beispieldateien
- Konfigurationsdateien (als Referenz)

### Was ändert sich:
- Python-Agents → Claude Prompt Templates
- Message Bus → Direkte Task-Koordination
- Redis Queue → In-Memory Status
- Unit Tests → Prompt-Validierung

## 🎯 Nächste Schritte

1. **Prompt Templates erstellen** für jeden Agent-Typ
2. **Orchestrierungs-Logik** in Haupt-Claude implementieren
3. **Test-Workflow** mit Beispiel-Excel durchführen
4. **Optimierung** basierend auf Ergebnissen
5. **Dokumentation** aktualisieren

## 📈 Metriken und Monitoring

- Anzahl verarbeiteter Produkte
- Durchschnittliche Verarbeitungszeit
- Qualitäts-Scores der generierten Texte
- Token-Verbrauch pro Agent
- Fehlerrate und Retry-Statistiken