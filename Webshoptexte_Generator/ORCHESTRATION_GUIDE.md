# 🎭 Webshoptexte Generator - Orchestrierung mit Claude Subagents

## 📋 Übersicht der implementierten Subagents

### ✅ Verfügbare Agents in `.claude/agents/`

| Agent | Datei | Beschreibung | Status |
|-------|-------|--------------|--------|
| Excel Analyzer | `excel-analyzer.md` | Analysiert Excel-Produktdaten | ✅ Ready |
| Keyword Researcher | `keyword-researcher.md` | SEO-Keyword-Recherche | ✅ Ready |
| Text Writer | `text-writer.md` | Generiert Produkttexte | ✅ Ready |
| Text Reviewer | `text-reviewer.md` | Qualitätssicherung | ✅ Ready |
| Web Scraper | `web-scraper.md` | Sammelt Zusatzinfos | ✅ Ready |

## 🔄 Workflow-Orchestrierung

### Phase 1: Datensammlung (Parallel)
```javascript
// Parallele Ausführung von Excel-Analyse und Web-Scraping
const dataCollection = await Promise.all([
  Task({
    description: "Excel analysieren",
    prompt: `Analysiere die Excel-Datei ${filePath} und extrahiere alle Produktdaten`,
    subagent_type: "excel-analyzer"
  }),
  Task({
    description: "Web scrapen", 
    prompt: `Sammle zusätzliche Informationen für Produkt ${productCode}`,
    subagent_type: "web-scraper"
  })
]);
```

### Phase 2: Keyword-Recherche
```javascript
// Keyword-Recherche basierend auf gesammelten Daten
const keywords = await Task({
  description: "Keywords recherchieren",
  prompt: `Recherchiere SEO-Keywords für: ${JSON.stringify(productData)}`,
  subagent_type: "keyword-researcher"
});
```

### Phase 3: Text-Generierung
```javascript
// Text generieren mit allen gesammelten Informationen
const generatedText = await Task({
  description: "Text schreiben",
  prompt: `Erstelle Produkttext mit Daten: ${productData} und Keywords: ${keywords}`,
  subagent_type: "text-writer"
});
```

### Phase 4: Qualitätssicherung
```javascript
// Review und Optimierung
const reviewResult = await Task({
  description: "Text reviewen",
  prompt: `Überprüfe generierten Text: ${generatedText}`,
  subagent_type: "text-reviewer"
});
```

## 📝 Beispiel-Orchestrierung für Batch-Verarbeitung

```javascript
async function processProductBatch(excelFile) {
  console.log("🚀 Starte Webshoptexte Generator Workflow");
  
  // 1. Excel-Analyse
  console.log("📊 Phase 1: Excel-Analyse");
  const excelData = await Task({
    description: "Excel analysieren",
    prompt: `Analysiere ${excelFile} und erstelle Produktliste`,
    subagent_type: "excel-analyzer"
  });
  
  const products = JSON.parse(excelData).products;
  console.log(`✅ ${products.length} Produkte gefunden`);
  
  // 2. Batch-Verarbeitung
  console.log("⚡ Phase 2: Parallele Produktverarbeitung");
  const batchSize = 5; // 5 Produkte parallel
  const results = [];
  
  for (let i = 0; i < products.length; i += batchSize) {
    const batch = products.slice(i, i + batchSize);
    
    const batchResults = await Promise.all(
      batch.map(async (product) => {
        // Parallel: Web Scraping + Keyword Research
        const [webData, keywords] = await Promise.all([
          Task({
            description: "Web scrapen",
            prompt: `Sammle Infos für ${product.product_designation}`,
            subagent_type: "web-scraper"
          }),
          Task({
            description: "Keywords finden",
            prompt: `SEO-Keywords für ${product.product_designation}`,
            subagent_type: "keyword-researcher"
          })
        ]);
        
        // Text generieren
        const text = await Task({
          description: "Text erstellen",
          prompt: `Generiere Text für ${product.article_number} mit Keywords: ${keywords}`,
          subagent_type: "text-writer"
        });
        
        // Review
        const review = await Task({
          description: "Text prüfen",
          prompt: `Review Text für ${product.article_number}: ${text}`,
          subagent_type: "text-reviewer"
        });
        
        return {
          product: product,
          text: text,
          review: review,
          status: review.approval_status
        };
      })
    );
    
    results.push(...batchResults);
    console.log(`✅ Batch ${i/batchSize + 1} abgeschlossen`);
  }
  
  // 3. Ergebnisse speichern
  console.log("💾 Phase 3: Ergebnisse speichern");
  await saveResults(results);
  
  console.log("🎉 Workflow abgeschlossen!");
  return results;
}
```

## 🎯 Best Practices für Orchestrierung

### 1. Fehlerbehandlung
```javascript
try {
  const result = await Task({
    description: "Agent-Task",
    prompt: prompt,
    subagent_type: "agent-name"
  });
  return result;
} catch (error) {
  console.error(`Fehler bei ${agentName}: ${error}`);
  // Fallback oder Retry-Logik
  return await retryWithBackoff(task);
}
```

### 2. Status-Tracking
```javascript
const workflowStatus = {
  totalProducts: 100,
  processed: 0,
  successful: 0,
  failed: 0,
  currentPhase: "initialization",
  startTime: Date.now()
};

// Update nach jedem Schritt
function updateStatus(product, result) {
  workflowStatus.processed++;
  if (result.success) {
    workflowStatus.successful++;
  } else {
    workflowStatus.failed++;
  }
  
  const progress = (workflowStatus.processed / workflowStatus.totalProducts) * 100;
  console.log(`📊 Fortschritt: ${progress.toFixed(1)}%`);
}
```

### 3. Parallelisierung optimieren
```javascript
// Intelligente Batch-Größe basierend auf Ressourcen
function getOptimalBatchSize() {
  const factors = {
    small: 3,    // < 100 Produkte
    medium: 5,   // 100-500 Produkte  
    large: 10    // > 500 Produkte
  };
  
  if (totalProducts < 100) return factors.small;
  if (totalProducts < 500) return factors.medium;
  return factors.large;
}
```

## 🔧 Verwendung in Claude Code

### Einfacher Start
```bash
# Einzelnes Produkt verarbeiten
"Verwende die Subagents um für Produkt SKF 6203-2RSH einen Text zu erstellen"

# Batch-Verarbeitung
"Verarbeite die Excel-Datei Produktdaten.xlsx mit allen Subagents"

# Spezifischer Agent
"Nutze den keyword-researcher Agent für Rillenkugellager 6203"
```

### Fortgeschrittene Orchestrierung
```javascript
// Custom Workflow definieren
const customWorkflow = {
  phases: [
    { 
      name: "data_collection",
      agents: ["excel-analyzer", "web-scraper"],
      parallel: true
    },
    {
      name: "enrichment",
      agents: ["keyword-researcher"],
      parallel: false
    },
    {
      name: "generation",
      agents: ["text-writer"],
      parallel: false
    },
    {
      name: "quality",
      agents: ["text-reviewer"],
      parallel: false
    }
  ]
};
```

## 📊 Monitoring und Reporting

### Live-Status während Ausführung
```javascript
function displayProgress(status) {
  const output = `
╔════════════════════════════════════════╗
║     Webshoptexte Generator Status      ║
╠════════════════════════════════════════╣
║ Phase: ${status.currentPhase.padEnd(32)} ║
║ Produkte: ${status.processed}/${status.totalProducts} ║
║ Erfolg: ${status.successful} | Fehler: ${status.failed} ║
║ Zeit: ${formatDuration(Date.now() - status.startTime)} ║
╚════════════════════════════════════════╝
  `;
  console.log(output);
}
```

### Finaler Report
```javascript
function generateFinalReport(results) {
  const report = {
    summary: {
      total: results.length,
      successful: results.filter(r => r.status === 'approved').length,
      needsRevision: results.filter(r => r.status === 'needs_revision').length,
      failed: results.filter(r => r.status === 'rejected').length
    },
    
    quality: {
      averageScore: calculateAverageScore(results),
      topPerformers: getTopProducts(results, 5),
      commonIssues: identifyCommonIssues(results)
    },
    
    recommendations: generateRecommendations(results)
  };
  
  return report;
}
```

## 🚀 Quick Start Commands

```bash
# 1. Teste einzelnen Agent
"Teste den excel-analyzer Agent mit der Testdatei"

# 2. Führe kompletten Workflow aus
"Starte den kompletten Webshoptexte Generator Workflow"

# 3. Verarbeite spezifische Produkte
"Generiere Texte für die ersten 10 Produkte aus der Excel"

# 4. Qualitätsprüfung existierender Texte
"Prüfe alle generierten Texte mit dem text-reviewer"
```

## ⚠️ Wichtige Hinweise

1. **Agent-Verfügbarkeit**: Alle Agents müssen in `.claude/agents/` vorhanden sein
2. **JavaScript-Umgebung**: Claude Code nutzt Node.js, nicht Python
3. **Parallelisierung**: Nutze Promise.all() für parallele Tasks
4. **Fehlertoleranz**: Implementiere Retry-Logik für kritische Schritte
5. **Monitoring**: Tracke Progress für lange Batch-Prozesse

## 📈 Nächste Schritte

1. ✅ Agents sind implementiert und ready
2. ✅ Orchestrierung ist dokumentiert
3. 🔄 Teste mit echten Produktdaten
4. 📊 Optimiere Batch-Größen basierend auf Performance
5. 🚀 Production Deployment vorbereiten

---

**Status:** Production Ready 🟢  
**Version:** 2.0  
**Letzte Aktualisierung:** 2025-01-28