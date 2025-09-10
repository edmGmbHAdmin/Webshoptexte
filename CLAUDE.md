# CLAUDE.md - Webshoptexte Generator Development Guidelines

## 📋 Inhaltsverzeichnis

1. [Projektübersicht](#projektübersicht)
2. [Registrierte Agents](#registrierte-agents)
3. [Coding Standards](#coding-standards)
4. [Naming Conventions](#naming-conventions)
5. [Prompt Formate](#prompt-formate)
6. [Agentenzuständigkeiten](#agentenzuständigkeiten)
7. [Excel-Workflow Guidelines](#excel-workflow-guidelines)
8. [SEO & Keyword Guidelines](#seo--keyword-guidelines)
9. [Kommunikationsprotokolle](#kommunikationsprotokolle)
10. [Qualitätssicherung](#qualitätssicherung)

## 📌 Projektübersicht

Das Webshoptexte Generator Projekt ist ein Multi-Agent-System zur automatisierten Erstellung von SEO-optimierten Produktbeschreibungen für deutsche Webshops basierend auf Excel-Artikeldaten.

**Hauptziele:**
- Automatisierte Textgenerierung aus Excel-Daten
- SEO-Optimierung mit Keyword-Integration
- Qualitätssicherung durch Review-Prozesse
- Skalierbare Verarbeitung großer Produktkataloge

## 🤖 Registrierte Agents

### Verfügbare Claude Code Subagents

Die folgenden spezialisierten Agents sind für das Webshoptexte Generator Projekt registriert und verfügbar:

#### 1. **workflow-orchestrator**
- **Pfad:** `.claude/agents/workflow-orchestrator.md`
- **Beschreibung:** Master orchestrator für webshop text generation workflow. Koordiniert alle Subagents in der richtigen Sequenz.
- **Tools:** Read, Write, Bash, Glob, Grep
- **Model:** sonnet
- **Verwendung:** Hauptkoordinator für den gesamten Workflow

#### 2. **excel-analyzer**
- **Pfad:** `.claude/agents/excel-analyzer.md`
- **Beschreibung:** Analysiert Excel-Dateien mit Produktdaten für die Textgenerierung
- **Tools:** Read, Write, Bash, Glob
- **Model:** sonnet
- **Verwendung:** Verarbeitung von Excel-Eingabedateien

#### 3. **web-scraper**
- **Pfad:** `.claude/agents/web-scraper.md`
- **Beschreibung:** Sammelt zusätzliche Produktinformationen von Herstellerseiten und Online-Quellen
- **Tools:** Read, Write
- **Model:** sonnet
- **Verwendung:** Anreicherung von Produktdaten aus Web-Quellen

#### 4. **keyword-researcher**
- **Pfad:** `.claude/agents/keyword-researcher.md`
- **Beschreibung:** Recherchiert SEO-Keywords für Produkte und analysiert Suchvolumen und Wettbewerb
- **Tools:** Read, Write
- **Model:** sonnet
- **Verwendung:** SEO-Keyword-Analyse und -Optimierung

#### 5. **text-writer**
- **Pfad:** `.claude/agents/text-writer.md`
- **Beschreibung:** Erstellt SEO-optimierte Produktbeschreibungen für deutsche E-Commerce-Shops
- **Tools:** Read, Write
- **Model:** sonnet
- **Verwendung:** Generierung von Produkttexten

#### 6. **text-reviewer**
- **Pfad:** `.claude/agents/text-reviewer.md`
- **Beschreibung:** Überprüft generierte Produkttexte auf Qualität, SEO-Optimierung und Faktentreue
- **Tools:** Read, Write, Glob
- **Model:** sonnet
- **Verwendung:** Qualitätssicherung der generierten Texte

### Agent-Aufruf

Um einen spezifischen Agent zu verwenden, nutze das Task-Tool mit dem entsprechenden subagent_type:

```
Verwende den workflow-orchestrator Agent um den Workflow zu starten
Nutze den excel-analyzer Agent um die Excel-Datei zu analysieren
Verwende den keyword-researcher Agent für Keyword-Recherche
```

### Agent-Verzeichnisstruktur

```
.claude/
├── agents/
│   ├── workflow-orchestrator.md
│   ├── excel-analyzer.md
│   ├── web-scraper.md
│   ├── keyword-researcher.md
│   ├── text-writer.md
│   └── text-reviewer.md
├── config/
│   └── master.yaml
└── AGENTS_REGISTRY.md
```

## 💻 Coding Standards

### Python Code Standards

```python
# Datei-Header (PFLICHT für alle Python-Dateien)
"""
Modul: [Modulname]
Beschreibung: [Kurze Beschreibung der Funktionalität]
Autor: [Agent-Name]
Datum: [YYYY-MM-DD]
Version: [X.Y.Z]
"""

# Import-Reihenfolge
# 1. Standard Library
import os
import sys
from datetime import datetime

# 2. Third-Party Libraries
import pandas as pd
import numpy as np

# 3. Lokale Module
from src.core import agent_base
from src.utils import helpers
```

### Code-Stil Regeln

1. **PEP 8 Compliance**: Alle Python-Dateien müssen PEP 8 konform sein
2. **Type Hints**: Verwende Type Hints für alle Funktionen
3. **Docstrings**: Jede Funktion/Klasse benötigt einen Docstring
4. **Error Handling**: Explizites Error Handling mit spezifischen Exceptions
5. **Logging**: Verwende strukturiertes Logging statt print()

```python
# Beispiel: Korrekte Funktion
async def process_product_data(
    product_id: str,
    data: Dict[str, Any],
    keywords: List[str]
) -> ProcessingResult:
    """
    Verarbeitet Produktdaten und integriert Keywords.
    
    Args:
        product_id: Eindeutige Produkt-ID
        data: Produktdaten Dictionary
        keywords: Liste der SEO-Keywords
        
    Returns:
        ProcessingResult mit generiertem Text
        
    Raises:
        DataValidationError: Bei ungültigen Eingabedaten
        ProcessingError: Bei Verarbeitungsfehlern
    """
    logger.info(f"Processing product {product_id}")
    
    try:
        # Validierung
        validated_data = validate_product_data(data)
        
        # Verarbeitung
        result = await generate_description(validated_data, keywords)
        
        logger.info(f"Successfully processed product {product_id}")
        return result
        
    except ValidationError as e:
        logger.error(f"Validation failed for {product_id}: {e}")
        raise DataValidationError(f"Invalid data: {e}")
    except Exception as e:
        logger.error(f"Processing failed for {product_id}: {e}")
        raise ProcessingError(f"Failed to process: {e}")
```

### YAML Configuration Standards

```yaml
# YAML Header mit Beschreibung
# Konfiguration für: [Zweck]
# Letzte Änderung: [YYYY-MM-DD]
# Version: [X.Y.Z]

# Strukturierung mit klaren Sektionen
agent_config:
  # Agent-spezifische Einstellungen
  name: "agent_name"
  version: "1.0.0"
  
  # Capabilities als Liste
  capabilities:
    - capability_1
    - capability_2
  
  # Settings als verschachteltes Dictionary
  settings:
    timeout: 30
    retry_attempts: 3
```

## 📛 Naming Conventions

### Datei- und Verzeichnisnamen

```
# Python-Module: snake_case
product_analyzer.py
keyword_researcher.py

# Klassen-Dateien: snake_case (Klassenname in PascalCase)
excel_analyzer_agent.py  # Enthält: ExcelAnalyzerAgent

# Konfigurationsdateien: snake_case mit Suffix
agents_config.yaml
scraper_config.yaml

# Test-Dateien: test_ Präfix
test_product_analyzer.py
test_keyword_integration.py

# Verzeichnisse: snake_case
src/
├── agents/
├── core/
├── utils/
└── processors/
```

### Code Naming Conventions

```python
# Klassen: PascalCase
class ProductAnalyzer:
    pass

class ExcelWriterAgent(BaseAgent):
    pass

# Funktionen/Methoden: snake_case
def analyze_product_features():
    pass

async def process_excel_batch():
    pass

# Konstanten: UPPER_SNAKE_CASE
MAX_DESCRIPTION_LENGTH = 500
DEFAULT_LANGUAGE = "de"
SEO_KEYWORD_DENSITY = 0.02

# Private Methoden/Attribute: _ Präfix
def _validate_internal_data():
    pass

self._internal_cache = {}

# Variablen: snake_case
product_data = {}
keyword_list = []
is_valid = True
```

### Excel-spezifische Namenskonventionen

```python
# Excel-Spalten: Original behalten, in Konstanten definieren
ARTICLE_NUMBER_COLUMN = "Art.Nr."
DESCRIPTION_COLUMN = "Art.Beschreibung"
GENERATED_TEXT_COLUMN = "Generierter_Text"
KEYWORDS_COLUMN = "SEO_Keywords"
STATUS_COLUMN = "Status"

# Status-Werte
STATUS_PENDING = "Ausstehend"
STATUS_PROCESSING = "In Bearbeitung"
STATUS_COMPLETED = "Abgeschlossen"
STATUS_ERROR = "Fehler"
```

## 📝 Prompt Formate

### Agent-spezifische Prompt Templates

#### 1. Excel Analyzer Agent

```python
EXCEL_ANALYZER_PROMPT = """
Analysiere die Excel-Datei und identifiziere:
1. Artikelnummern in Spalte: {article_column}
2. Produktbeschreibungen in Spalte: {description_column}
3. Fehlende oder unvollständige Daten
4. Duplikate oder Inkonsistenzen

Eingabedatei: {file_path}
Erwartete Zeilen: {expected_rows}

Ausgabeformat:
- Gefundene Artikel: [Anzahl]
- Fehlende Beschreibungen: [Liste der Art.Nr.]
- Duplikate: [Liste der Art.Nr.]
- Empfohlene Gruppierungen: [Produktkategorien]
"""
```

#### 2. Keyword Researcher Agent

```python
KEYWORD_RESEARCH_PROMPT = """
Recherchiere SEO-Keywords für folgendes Produkt:

Produktname: {product_name}
Kategorie: {category}
Technische Details: {technical_specs}
Zielmarkt: Deutschland
Sprache: Deutsch

Anforderungen:
- Hauptkeyword mit Suchvolumen > 1000/Monat
- 3-5 relevante Nebenkeywords
- Long-Tail Keywords für spezifische Suchen
- Berücksichtige Kaufintention
- Vermeide Markennamen (außer eigene)

Ausgabe als JSON:
{
  "main_keyword": "...",
  "secondary_keywords": [...],
  "long_tail_keywords": [...],
  "search_volumes": {...}
}
"""
```

#### 3. Text Writer Agent

```python
TEXT_WRITER_PROMPT = """
Erstelle eine SEO-optimierte Produktbeschreibung:

Produkt: {product_name}
Artikelnummer: {article_number}
Technische Daten: {specifications}
Keywords: {keywords}
Zielgruppe: {target_audience}

Anforderungen:
- Länge: {min_length}-{max_length} Wörter
- Keyword-Dichte: {keyword_density}%
- Ton: Professionell, verkaufsorientiert
- Struktur: Einleitung, Hauptmerkmale, Vorteile, Technische Details
- USPs hervorheben
- Call-to-Action am Ende

Formatierung:
- Verwende HTML-Tags für Struktur
- Bullet Points für Features
- Fettdruck für wichtige Begriffe
"""
```

#### 4. Text Reviewer Agent

```python
REVIEW_PROMPT = """
Überprüfe den generierten Text auf:

1. Grammatik und Rechtschreibung (Deutsch)
2. Keyword-Integration (natürlich, nicht überladen)
3. Faktische Korrektheit
4. Unique Content (keine Plagiate)
5. SEO-Optimierung
6. Lesbarkeit und Verständlichkeit

Text: {generated_text}
Original-Daten: {original_data}
Keywords: {keywords}

Bewertung:
- Qualitätsscore: [0-100]
- Gefundene Fehler: [Liste]
- Verbesserungsvorschläge: [Liste]
- SEO-Score: [0-100]
- Freigabe: [Ja/Nein]
"""
```

## 👥 Agentenzuständigkeiten

### Hierarchie und Verantwortlichkeiten

```yaml
project_manager:
  rolle: "Orchestrierung und Überwachung"
  verantwortlichkeiten:
    - Workflow-Koordination
    - Task-Zuweisung
    - Fortschrittsüberwachung
    - Fehlerbehandlung
    - Reporting
  kommuniziert_mit: "Alle Agents"

excel_analyzer:
  rolle: "Excel-Datenverarbeitung"
  verantwortlichkeiten:
    - Excel-Dateien lesen
    - Datenvalidierung
    - Batch-Erstellung
    - Duplikat-Erkennung
  input: "Excel-Datei"
  output: "Strukturierte Produktdaten"
  kommuniziert_mit: ["project_manager", "data_analyzer"]

web_scraper:
  rolle: "Zusatzinformationen sammeln"
  verantwortlichkeiten:
    - Herstellerseiten scrapen
    - Produktbilder herunterladen
    - Technische Datenblätter abrufen
    - Konkurrenzanalyse
  input: "Produktidentifikatoren"
  output: "Erweiterte Produktdaten"
  kommuniziert_mit: ["project_manager", "data_analyzer"]

data_analyzer:
  rolle: "Datenaufbereitung und -anreicherung"
  verantwortlichkeiten:
    - Daten zusammenführen
    - Features extrahieren
    - Produktgruppierung
    - Kategorisierung
  input: "Rohdaten von Excel/Web"
  output: "Aufbereitete Produktdaten"
  kommuniziert_mit: ["keyword_researcher", "text_writer"]

keyword_researcher:
  rolle: "SEO-Keyword-Recherche"
  verantwortlichkeiten:
    - Keyword-Analyse
    - Suchvolumen ermitteln
    - Wettbewerbsanalyse
    - Keyword-Clustering
  input: "Produktdaten"
  output: "Keyword-Sets"
  kommuniziert_mit: ["text_writer", "text_reviewer"]

text_writer:
  rolle: "Content-Erstellung"
  verantwortlichkeiten:
    - Produktbeschreibungen schreiben
    - Keyword-Integration
    - SEO-Optimierung
    - Markenkonformität
  input: "Produktdaten + Keywords"
  output: "Generierte Texte"
  kommuniziert_mit: ["text_reviewer"]

text_reviewer:
  rolle: "Qualitätssicherung"
  verantwortlichkeiten:
    - Grammatikprüfung
    - Faktencheck
    - SEO-Validierung
    - Plagiatsprüfung
  input: "Generierte Texte"
  output: "Geprüfte Texte + Feedback"
  kommuniziert_mit: ["text_writer", "excel_writer"]

excel_writer:
  rolle: "Ergebnisexport"
  verantwortlichkeiten:
    - Excel-Update
    - Backup-Erstellung
    - Report-Generierung
    - Versionierung
  input: "Finale Texte"
  output: "Aktualisierte Excel-Datei"
  kommuniziert_mit: ["project_manager"]
```

## 📊 Excel-Workflow Guidelines

### Datenstruktur

```python
# Pflichtfelder in Excel
REQUIRED_COLUMNS = {
    "Art.Nr.": "Eindeutige Artikelnummer",
    "Art.Beschreibung": "Kurzbeschreibung des Produkts"
}

# Optionale Felder
OPTIONAL_COLUMNS = {
    "Kategorie": "Produktkategorie",
    "Hersteller": "Herstellername",
    "EAN": "EAN-Code",
    "Preis": "Verkaufspreis",
    "Lagerbestand": "Verfügbare Menge"
}

# Generierte Felder
GENERATED_COLUMNS = {
    "Generierter_Text": "SEO-optimierte Beschreibung",
    "SEO_Keywords": "Verwendete Keywords",
    "Meta_Description": "Meta-Description für SEO",
    "Qualitätsscore": "Bewertung des generierten Texts",
    "Bearbeitungsdatum": "Zeitstempel der Generierung",
    "Status": "Bearbeitungsstatus"
}
```

### Batch-Verarbeitung

```python
# Batch-Konfiguration
BATCH_CONFIG = {
    "max_batch_size": 100,
    "parallel_processing": True,
    "max_workers": 5,
    "timeout_per_item": 60,  # Sekunden
    "retry_failed": True,
    "retry_attempts": 3
}

# Fehlerbehandlung
ERROR_HANDLING = {
    "continue_on_error": True,
    "log_errors": True,
    "create_error_report": True,
    "mark_failed_items": True
}
```

## 🔍 SEO & Keyword Guidelines

### Keyword-Integration

```python
SEO_RULES = {
    "keyword_density": {
        "min": 0.015,  # 1.5%
        "max": 0.03,   # 3%
        "optimal": 0.02  # 2%
    },
    "keyword_placement": {
        "title": "mandatory",
        "first_paragraph": "mandatory",
        "subheadings": "recommended",
        "last_paragraph": "optional"
    },
    "keyword_variations": {
        "use_synonyms": True,
        "use_plural_forms": True,
        "use_long_tail": True
    }
}
```

### Content-Struktur für SEO

```html
<!-- Template für SEO-optimierte Produktbeschreibung -->
<div class="product-description">
    <h1>{Hauptkeyword} - {Produktname}</h1>
    
    <div class="intro">
        <p>{Einleitungstext mit Hauptkeyword}</p>
    </div>
    
    <div class="features">
        <h2>Produktmerkmale</h2>
        <ul>
            <li>{Feature 1 mit Nebenkeyword}</li>
            <li>{Feature 2}</li>
            <li>{Feature 3 mit Long-Tail-Keyword}</li>
        </ul>
    </div>
    
    <div class="benefits">
        <h2>Ihre Vorteile</h2>
        <p>{Vorteilsbeschreibung mit Keywords}</p>
    </div>
    
    <div class="technical-details">
        <h2>Technische Details</h2>
        <table>
            <tr><td>Artikelnummer:</td><td>{Art.Nr.}</td></tr>
            <tr><td>{Spec 1}:</td><td>{Value 1}</td></tr>
        </table>
    </div>
    
    <div class="cta">
        <p>{Call-to-Action mit Hauptkeyword}</p>
    </div>
</div>
```

## 📡 Kommunikationsprotokolle

### Message Types

```python
MESSAGE_TYPES = {
    # Task-Management
    "TASK_ASSIGNED": "Neue Aufgabe zugewiesen",
    "TASK_ACCEPTED": "Aufgabe angenommen",
    "TASK_REJECTED": "Aufgabe abgelehnt",
    "TASK_COMPLETED": "Aufgabe abgeschlossen",
    "TASK_FAILED": "Aufgabe fehlgeschlagen",
    
    # Status-Updates
    "STATUS_REQUEST": "Status-Anfrage",
    "STATUS_UPDATE": "Status-Update",
    "PROGRESS_UPDATE": "Fortschritts-Update",
    
    # Datenübertragung
    "DATA_REQUEST": "Datenanfrage",
    "DATA_RESPONSE": "Datenantwort",
    "DATA_VALIDATION": "Datenvalidierung",
    
    # Fehlerbehandlung
    "ERROR_REPORT": "Fehlerbericht",
    "ERROR_RECOVERY": "Fehlerwiederherstellung",
    
    # Koordination
    "SYNC_REQUEST": "Synchronisierungsanfrage",
    "BATCH_READY": "Batch bereit zur Verarbeitung",
    "PIPELINE_COMPLETE": "Pipeline abgeschlossen"
}
```

### Message Format

```python
# Standard Message Structure
message = {
    "message_id": "uuid",
    "message_type": "TASK_ASSIGNED",
    "sender": "project_manager",
    "receiver": "text_writer",
    "timestamp": "2025-01-28T10:30:00Z",
    "correlation_id": "batch_123",
    "priority": "high",
    "payload": {
        "task_id": "task_456",
        "product_id": "1065516",
        "data": {...},
        "deadline": "2025-01-28T11:00:00Z"
    }
}
```

### Kommunikationsregeln

1. **Asynchrone Kommunikation**: Alle Agents kommunizieren asynchron
2. **Message Bus**: Zentrale Nachrichtenvermittlung über Redis
3. **Acknowledgments**: Jede Nachricht muss bestätigt werden
4. **Timeout Handling**: 30 Sekunden Standard-Timeout
5. **Retry Policy**: 3 Wiederholungsversuche mit exponentieller Wartezeit

## ✅ Qualitätssicherung

### Code-Qualität

```python
# Pre-Commit Hooks
PRE_COMMIT_CHECKS = [
    "black",      # Code-Formatierung
    "isort",      # Import-Sortierung
    "flake8",     # Linting
    "mypy",       # Type-Checking
    "pytest",     # Unit-Tests
]

# Test-Coverage Anforderungen
TEST_REQUIREMENTS = {
    "min_coverage": 80,  # Minimum 80% Code-Coverage
    "critical_paths": 100,  # 100% für kritische Pfade
    "integration_tests": "mandatory",
    "unit_tests": "mandatory",
    "performance_tests": "recommended"
}
```

### Text-Qualität

```python
TEXT_QUALITY_METRICS = {
    "readability": {
        "flesch_reading_ease": "60-70",  # Gut lesbar
        "avg_sentence_length": "15-20",   # Wörter
        "complex_words_ratio": "< 0.15"   # Max 15%
    },
    "seo_quality": {
        "meta_description_length": "150-160",  # Zeichen
        "title_length": "50-60",               # Zeichen
        "keyword_prominence": "high",          # In ersten 100 Wörtern
        "internal_links": "2-3",               # Pro Text
    },
    "uniqueness": {
        "min_uniqueness_score": 95,  # Mindestens 95% unique
        "plagiarism_check": "mandatory",
        "duplicate_content_check": "mandatory"
    }
}
```

### Review-Prozess

```yaml
review_workflow:
  automated_checks:
    - grammar_check: "LanguageTool API"
    - spell_check: "Hunspell DE"
    - seo_validation: "Custom SEO Validator"
    - keyword_density: "Automated Counter"
    
  manual_review_triggers:
    - quality_score: "< 85"
    - high_value_products: true
    - new_product_category: true
    - customer_specific: true
    
  approval_process:
    - level_1: "Automated approval (score > 90)"
    - level_2: "Team lead review (score 80-90)"
    - level_3: "Expert review (score < 80)"
```

## 📏 Metriken und Monitoring

```python
# Performance Metriken
PERFORMANCE_METRICS = {
    "processing_time": {
        "target_per_product": "< 30s",
        "batch_processing": "< 5min/100 products",
        "end_to_end": "< 10min/100 products"
    },
    "quality_metrics": {
        "avg_quality_score": "> 85",
        "first_time_approval": "> 90%",
        "customer_satisfaction": "> 95%"
    },
    "system_metrics": {
        "uptime": "> 99.9%",
        "error_rate": "< 1%",
        "api_response_time": "< 200ms"
    }
}

# Monitoring Dashboard
MONITORING_CONFIG = {
    "real_time_metrics": [
        "active_agents",
        "queue_length",
        "processing_rate",
        "error_count"
    ],
    "alerts": {
        "error_threshold": 5,  # Errors per minute
        "queue_threshold": 1000,  # Max queue length
        "response_time": 5000  # ms
    }
}
```

## 🚀 Deployment Guidelines

```yaml
deployment:
  environments:
    development:
      branch: "develop"
      auto_deploy: false
      testing: "comprehensive"
      
    staging:
      branch: "staging"
      auto_deploy: true
      testing: "integration + e2e"
      
    production:
      branch: "main"
      auto_deploy: false
      testing: "smoke tests"
      approval_required: true
      
  rollback_strategy:
    automatic: true
    conditions:
      - "error_rate > 5%"
      - "response_time > 10s"
      - "quality_score < 80"
```

---

**Letzte Aktualisierung:** 2025-01-28  
**Version:** 1.0.0  
**Verantwortlich:** Project Manager Coordinator