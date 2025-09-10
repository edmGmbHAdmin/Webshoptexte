# Projekt: Erstellung von Webshop-Texten mit Cloud Code Agents

## Überblick
Wir nutzen Cloud Code Agents, um automatisiert hochwertige Webshop-Texte für unsere Artikel zu erstellen.

## Agent-Struktur
- **Primary Agent:** Koordiniert die Aufgaben der Sub-Agents.
- **Sub-Agents:**
  - **Analyse-Agent:** Analysiert die Artikeldaten und gruppiert sie.
  - **Keyword-Agent:** Findet klickstarke Keywords, z.B. über den Google Keyword Planner.
  - **Research-Agent:** Holt sich relevante Informationen direkt von den Herstellerseiten.
  - **Expert-Agent:** Überprüft die fertigen Texte auf inhaltliche Korrektheit.

## Arbeitsweise
- Der Primary Agent steuert die Kommunikation über einen MCP-Server, um doppelte Datenverarbeitung zu vermeiden.
- Zunächst wird ein allgemeiner Text für die Artikelgruppe erstellt, der dann für spezifische Serien, wie etwa 6200, um individuelle Details ergänzt wird.
- Am Ende erfolgt eine finale Überprüfung durch den Expert-Agent, der sicherstellt, dass alle Texte korrekt und hochwertig sind.
