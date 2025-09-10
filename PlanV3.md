Natürlich! Hier ist ein ausführlicher, professioneller Projektplan, der auf den zuvor identifizierten Schwächen deines Systems aufbaut und alle nötigen Gegenmaßnahmen integriert. Die Gliederung folgt einem realistischen Projektmanagement-Vorgehen, wie man es aus komplexen Softwareprojekten kennt.


---

📋 Projektplan: Automatisierte Webshop-Textgenerierung mit Claude Code Agents

🧭 1. Zieldefinition

Vision:
Ein agentenbasiertes System, das Artikelinformationen aus einer Excel-Datei verarbeitet, gruppiert, recherchiert und vollautomatisch suchmaschinenoptimierte Webshop-Texte erstellt – qualitativ geprüft, modular aufgebaut, transparent dokumentiert und sicher betrieben.


---

🧩 2. Systemübersicht (Ist-Zustand & Soll-Zustand)

Komponente Ist-Zustand Soll-Zustand (Ziel)

Agenten-Architektur Erste Ideen zu Agenten vorhanden Vollständige, dokumentierte Rollenarchitektur mit Verantwortlichkeiten
Claude Code Struktur kein definiertes Setup Struktur mit CLAUDE.md, Datei-Standards, Logging & Testing eingerichtet
MCP-Kommunikation nicht festgelegt Zentrale Koordination, sichere Kommunikation, kein Redundanzproblem
Sicherheit nicht spezifiziert Validierung, Input-Sanitation, prompt injection Prevention
Qualitätssicherung manuell TDD, visuelles Feedback, CI/CD, Debugging durch eigene Agents



---

🧠 3. Risiken & Schwächen (mit Lösungsansätzen)

Schwäche Maßnahme

Fehlende Rollenklärung Einführung einer klaren Agenten-Taxonomie (siehe Punkt 4)
Kein Prompting-Standard Erstellung einer CLAUDE.md inkl. Coding-Guidelines
Sicherheitslücken (z. B. Prompt Injection) Security Agent implementieren + Prompt-Cleaning-Library nutzen
Fehlende Kontextdisziplin Regelmäßiges Kontextmanagement über /clear + begrenzte Sub-Agent-Kontexte
Kein automatisches Testing Integration von Testing-Agent + TDD
Unklarer Speicherort für generierte Daten Einführung einer definierten Verzeichnisstruktur + Naming Conventions
Halluzinationen bei Code Einführung eines Expert-Review-Agent
Unklare Ziele bei Langläufern (Goal Drift) Regelmäßiger Status-Check durch GoalValidator-Agent



---

🧱 4. Agenten-Architektur (Zielstruktur)

graph TD
    A[Primary Agent (Projektmanager)]
    A --> B1(Analyse-Agent)
    A --> B2(Keyword-Agent)
    A --> B3(Research-Agent)
    A --> B4(Text-Generator-Agent)
    A --> B5(Expert-Review-Agent)
    A --> B6(Debugger-Agent)
    A --> B7(Status/Progress-Agent)
    A --> B8(Security-Agent)
    A --> B9(GoalValidator-Agent)
    A --> C(MCP-Server)

    C --> D1[Memory Server]
    C --> D2[Filesystem Server]
    C --> D3[Testing Server]
    C --> D4[Puppeteer Server (Visual Checks)]


---

🛠️ 5. Technische Infrastruktur

✅ Verzeichnisstruktur

/project-root/
│
├── CLAUDE.md → Doku zu Code-Stil, Prompts, Branching, Testing
├── /agents/ → Einzelne Sub-Agent-Logiken
├── /templates/ → Textbausteine für Artikelgruppen & Serien
├── /output/ → generierte Texte
├── /logs/ → Fehler, Debug, Ergebnisse
└── /tests/ → Unit-Tests für Agentenlogik

✅ Dateibenennung

Artikelgruppen: group_<hersteller>_<gruppe>.md

Einzelprodukte: item_<gruppe>_<seriennummer>.md

Keyword-Dateien: keywords_<gruppe>.json

Statusberichte: status_YYYYMMDD.md


---

🧪 6. Testing & Qualitätssicherung

Maßnahme Beschreibung

🧠 TDD-Agent Sub-Agent erzeugt automatisch Unit-Tests für Logiken (Text-Checks, Regelsysteme)
👁️ Puppeteer Visual Agent Validiert HTML/Markdown-Output auf Formatierungsprobleme
⚠️ Expert-Review-Agent Bewertet finale Texte (Fachlichkeit, Orthografie, SEO-Konformität)
🐛 Debugger-Agent Analysiert Fehler bei Sub-Agent-Antworten oder Datenverarbeitung
⏱️ Status-Agent Gibt Fortschritt aus (Wie viele Artikelgruppen abgeschlossen, welche fehlen etc.)



---

🛡️ 7. Sicherheit & Wartbarkeit

Maßnahmen:

Prompt-Sanitizer: Entfernt potenziell gefährliche Nutzereingaben vor Agentenausführung

Sub-Agent-Sandboxing: Jeder Agent arbeitet in isoliertem Kontext

Security-Agent: Prüft auf kritische Abhängigkeiten, veraltete Libraries

File Access Layer: Kein direkter Zugriff auf Pfade ohne Authentifizierung



---

📆 8. Zeitplan (Milestones)

Woche Ziel/Maßnahme

1 Erstellung CLAUDE.md, Definition Agentenstruktur
2 MCP-Server einrichten (Filesystem, Testing, Puppeteer, Memory)
3 Implementierung Analyse-, Research- und Keyword-Agent
4 Implementierung Textgenerator + Tests
5 Integration von Debugger, Status-Agent, Visual Checks
6 End-to-End-Test mit ausgewählten Excel-Daten
7 QA-Optimierung, Halluzinationskontrolle, Expert-Review einführen
8 System Live setzen, Feedbackschleifen einbauen



---

🧾 9. Nächste Schritte

1. 📁 CLAUDE.md anlegen mit Stilregeln, Promptformate, Naming und Agentenzuständigkeiten


2. 🧠 Prompt für Primary-Agent definieren (inkl. Agent-Generierung & MCP-Konfiguration)


3. 🧪 Prompt für TDD-Agent vorbereiten (mit Unit-Test-Beispielen)


4. 🧰 MCP-Server: Liste mit Priorität (Filesystem, Memory, Puppeteer, GitHub etc.)


5. 📉 Projekt-Dashboard entwerfen (Visualisierung des Fortschritts durch Status-Agent)

