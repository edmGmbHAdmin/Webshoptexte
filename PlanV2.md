# Projekt: Erstellung von Webshop-Texten mit Cloud Code Agents

## Überblick
Ziel des Projekts ist es, automatisiert hochwertige Texte für unseren Webshop zu erstellen. Dabei nutzen wir Cloud Code Agents, die über einen MCP-Server koordiniert werden.

## Agent-Struktur

### Primary Agent
- Koordiniert die Aufgaben und Kommunikation aller Sub-Agents.

### Sub-Agents
- **Analyse-Agent:** Analysiert die Artikeldaten und gruppiert sie nach Hersteller und Artikelgruppe.
- **Keyword-Agent:** Recherchiert klickstarke Keywords, z.B. über den Google Keyword Planner, um die Texte SEO-optimiert zu gestalten.
- **Research-Agent:** Sammelt detaillierte Informationen von den Herstellerseiten, sowohl für die Artikelgruppe als auch für die spezifischen Produkte.
- **Text-Generator-Agent:** Erstellt auf Basis der gesammelten Daten hochwertige und ansprechende Webshop-Texte.
- **Expert-Agent:** Überprüft die fertigen Texte, um sicherzustellen, dass sie fachlich korrekt und qualitativ hochwertig sind.

## Arbeitsweise
- Der Primary Agent steuert die Zusammenarbeit über den MCP-Server, um doppelte Arbeit zu vermeiden und den Prozess effizient zu gestalten.
- Zuerst wird ein allgemeiner Text für die jeweilige Artikelgruppe verfasst und anschließend um spezifische Details der einzelnen Produkte ergänzt.
- Alle Texte werden abschließend durch den Expert-Agent geprüft, um eine hohe Qualität sicherzustellen.
