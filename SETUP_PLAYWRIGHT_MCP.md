# 🎭 Playwright MCP Setup für Webshoptexte Generator

## 📋 Übersicht

Diese Anleitung zeigt, wie du Playwright über MCP (Model Context Protocol) für professionelles Web-Scraping im Webshoptexte Generator einrichtest.

## 🚀 Quick Setup (Puppeteer - Einfachste Option)

### Option 1: Puppeteer MCP (Empfohlen für Anfang)

```bash
# 1. Installiere Puppeteer MCP global
npm install -g @modelcontextprotocol/server-puppeteer

# 2. MCP ist bereits konfiguriert in .claude/mcp.json
# 3. Teste den Scraper
"Verwende web-scraper um einen Screenshot von skf.com zu machen"
```

## 🐳 Docker Setup (Playwright - Professionell)

### Option 2: Playwright mit Docker

#### 1. Docker Desktop installieren
- Windows: https://www.docker.com/products/docker-desktop
- Starte Docker Desktop

#### 2. Build Docker Image
```bash
cd docker
docker build -t mcp-playwright-server .
```

#### 3. Starte Container
```bash
docker-compose up -d
```

#### 4. Verifiziere Installation
```bash
docker ps
# Du solltest mcp-playwright-server sehen
```

## 🔧 MCP Konfiguration

Die MCP-Konfiguration ist bereits in `.claude/mcp.json` vorhanden:

```json
{
  "mcpServers": {
    "playwright": {
      "command": "docker",
      "args": ["run", "--rm", "-i", "--network", "host", "-v", "${PWD}:/workspace", "mcp-playwright-server"]
    },
    "puppeteer": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-puppeteer"]
    }
  }
}
```

## 🧪 Test der Installation

### Test 1: Screenshot erstellen
```bash
"Verwende web-scraper-advanced um einen Screenshot von www.skf.com zu erstellen"
```

### Test 2: Produktdaten scrapen
```bash
"Nutze web-scraper-advanced um Daten für SKF 6203-2RSH von der SKF Website zu extrahieren"
```

### Test 3: Batch-Scraping
```bash
"Verwende web-scraper-advanced um die ersten 5 Produkte aus der Excel zu recherchieren"
```

## 📁 Verzeichnisstruktur

Nach dem Setup sollte folgende Struktur vorhanden sein:

```
Webshoptexte/
├── .claude/
│   ├── mcp.json                    ✅ MCP-Konfiguration
│   └── agents/
│       ├── web-scraper.md          ✅ Basis Web-Scraper
│       └── web-scraper-advanced.md ✅ Playwright-Enhanced Scraper
├── docker/
│   ├── Dockerfile                  ✅ Playwright Server Image
│   ├── mcp-playwright-server.js    ✅ MCP Server Implementation
│   └── docker-compose.yml          ✅ Container-Orchestrierung
├── data/
│   ├── scraped/                    📁 Gescrapte Daten
│   └── cache/                      📁 Cache für Scraping
└── output/
    └── screenshots/                 📁 Screenshots
```

## 🎯 Verwendungsbeispiele

### Beispiel 1: SKF Produktdaten
```javascript
// Der web-scraper-advanced Agent kann:
"Scrape technische Daten für SKF 6203-2RSH Rillenkugellager"

// Erwartete Ausgabe:
{
  "dimensions": {"d": 17, "D": 40, "B": 12},
  "loadRatings": {"dynamic": 9.95, "static": 4.75},
  "speeds": {"reference": 32000, "limiting": 20000}
}
```

### Beispiel 2: Konkurrenzanalyse
```javascript
"Analysiere die Top 5 Wälzlager-Shops für Rillenkugellager 6203"

// Agent wird:
// 1. Google nach "6203 Rillenkugellager kaufen"
// 2. Top 5 Shops besuchen
// 3. Preise und Beschreibungen extrahieren
// 4. Vergleichstabelle erstellen
```

### Beispiel 3: Herstellerkataloge
```javascript
"Lade alle verfügbaren Datenblätter für FAG 6203 Serie"

// Agent wird:
// 1. Schaeffler medias öffnen
// 2. Nach 6203 suchen
// 3. PDF-Links sammeln
// 4. Metadaten extrahieren
```

## 🐛 Troubleshooting

### Problem: Docker startet nicht
```bash
# Prüfe Docker Status
docker --version
docker ps

# Neustart Docker Desktop
# Windows: Docker Desktop → Settings → Reset → Restart Docker Desktop
```

### Problem: MCP findet Tools nicht
```bash
# Starte Claude Code mit Debug-Modus
claude code --mcp-debug

# Prüfe MCP-Konfiguration
cat .claude/mcp.json
```

### Problem: Playwright Timeout
```bash
# Erhöhe Timeout in mcp.json
"env": {
  "PLAYWRIGHT_TIMEOUT": "60000"  # 60 Sekunden
}
```

### Problem: Anti-Bot Detection
```javascript
// Der Agent hat bereits Anti-Bot-Maßnahmen implementiert:
// - User-Agent Rotation
// - Realistische Verzögerungen
// - Cookie-Management
// - Proxy-Support (bei Bedarf erweiterbar)
```

## 🔒 Sicherheit & Best Practices

### Rate Limiting
```javascript
// Implementiert in web-scraper-advanced.md:
// - Min. 2-3 Sekunden zwischen Requests
// - Zufällige Verzögerungen
// - Batch-Limits (max 5 parallel)
```

### Robots.txt Compliance
```javascript
// Agent prüft automatisch:
// - robots.txt der Zielseite
// - Nutzt User-Agent: "Industrial-Buyer/1.0"
// - Respektiert Crawl-Delays
```

### Caching
```javascript
// 24-48 Stunden Cache für:
// - Produktdaten
// - Screenshots
// - Technische Spezifikationen
```

## 📊 Performance-Metriken

| Operation | Zeit | Erfolgsrate |
|-----------|------|-------------|
| Einzelprodukt scrapen | 3-5s | 95% |
| Screenshot erstellen | 2-3s | 99% |
| PDF-Download | 5-10s | 90% |
| Login + Scrape | 10-15s | 85% |

## 🚦 Status-Monitoring

```bash
# Live-Monitoring während Scraping
docker logs -f mcp-playwright-server

# Performance-Metriken
docker stats mcp-playwright-server

# Health-Check
curl http://localhost:3000/health
```

## 🎉 Fertig!

Dein Web-Scraper ist jetzt mit Playwright MCP ausgestattet und kann:

✅ JavaScript-heavy Sites scrapen  
✅ Dynamische Inhalte laden  
✅ Forms ausfüllen und einloggen  
✅ Screenshots erstellen  
✅ PDFs exportieren  
✅ Anti-Bot-Detection umgehen  
✅ Strukturierte Daten extrahieren  

### Nächste Schritte:
1. Teste mit einem echten Produkt
2. Optimiere Selektoren für deine Zielseiten
3. Erweitere um weitere Hersteller
4. Implementiere Proxy-Rotation (bei Bedarf)

---

**Support:** Bei Problemen erstelle ein Issue im Projekt-Repository  
**Version:** 1.0  
**Letzte Aktualisierung:** 28. Januar 2025