---
name: start-workflow
description: Startet den kompletten Webshoptexte-Generierungs-Workflow mit dem Orchestrator
---

Sage: "Verwende den workflow-orchestrator Agent um den kompletten Webshoptexte-Generierungs-Workflow für die Datei $ARGUMENTS zu starten. Der Orchestrator soll alle Phasen sequenziell durchlaufen und einen finalen Report erstellen."

Der Workflow wird:
1. Die Excel-Datei analysieren
2. Web-Scraping für zusätzliche Produktinfos durchführen  
3. SEO-Keywords recherchieren
4. Optimierte Produkttexte generieren
5. Qualitätssicherung durchführen
6. Finale Excel-Datei mit allen Texten erstellen

Beispiel-Verwendung:
```
/start-workflow Produktdaten.xlsx
```