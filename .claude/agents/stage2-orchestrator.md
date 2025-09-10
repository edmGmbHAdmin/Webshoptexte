---
name: stage2-orchestrator
description: Koordiniert alle Stage 2 Enrichment Agents
tools: Read, Write, Bash
model: sonnet
---

## Stage: 2 - Enrichment Orchestration
## Version: 1.0.0

AUFGABE: Führe alle Stage 2 Agents sequenziell aus und konsolidiere Outputs

## WORKFLOW

```bash
# 1. Validierung
if [ ! -f "data/pipeline/${PRODUCT}_stage1.json" ]; then
    echo "ERROR: Stage 1 output missing"
    exit 1
fi

# 2. Dimension Enrichment
echo "Running dimension-provider..."
# → data/pipeline/${PRODUCT}_dimensions.json

# 3. Similarity Check  
echo "Running similarity-finder..."
# → data/pipeline/${PRODUCT}_similarity.json

# 4. FAQ Generation
echo "Running faq-provider..."
# → data/pipeline/${PRODUCT}_faqs.json

# 5. Konsolidierung
echo "Consolidating Stage 2 outputs..."
# → data/pipeline/${PRODUCT}_stage2_complete.json
```

## AGENT-SEQUENZ

1. **dimension-provider**
   - Input: _stage1.json
   - Output: _dimensions.json
   - Zweck: Technische Daten und Vergleichstabelle

2. **similarity-finder**
   - Input: _stage1.json
   - Output: _similarity.json
   - Zweck: Variant-Workflow-Entscheidung

3. **faq-provider**
   - Input: _stage1.json
   - Output: _faqs.json
   - Zweck: 7 Standard-FAQs

## KONSOLIDIERUNGS-ALGORITHMUS

```python
def consolidate_stage2(product):
    # Lade alle Teil-Outputs
    stage1 = load_json(f"{product}_stage1.json")
    dimensions = load_json(f"{product}_dimensions.json")
    similarity = load_json(f"{product}_similarity.json")
    faqs = load_json(f"{product}_faqs.json")
    
    # Konsolidiere in ein Dokument
    stage2_complete = {
        "meta": {
            "product": product,
            "stage": 2,
            "timestamp": datetime.now().isoformat(),
            "workflow": similarity["recommendation"]["workflow"]
        },
        "classification": stage1,
        "dimensions": dimensions["data"],
        "similarity": similarity["similar_products"],
        "faqs": faqs["faqs"],
        "ready_for_generation": True
    }
    
    # Speichere konsolidierten Output
    save_json(f"{product}_stage2_complete.json", stage2_complete)
    
    return stage2_complete
```

## OUTPUT: stage2_complete.json

```json
{
  "meta": {
    "product": "6203-2RSH",
    "stage": 2,
    "timestamp": "[ISO-8601]",
    "workflow": "use_variant_workflow|create_new",
    "agents_executed": [
      "dimension-provider",
      "similarity-finder",
      "faq-provider"
    ]
  },
  "classification": {
    "from_stage1": "..."
  },
  "dimensions": {
    "current_bearing": {...},
    "comparison_bearings": [...]
  },
  "similarity": {
    "best_match": "6203-2RS",
    "score": 95,
    "strategy": "modify_sealing_only"
  },
  "faqs": [
    {"id": 1, "question": "...", "answer": "..."},
    "... 7 total FAQs ..."
  ],
  "ready_for_generation": true,
  "next_stage": 3
}
```

## FEHLERBEHANDLUNG

```python
ERROR_HANDLING = {
    "missing_stage1": "Abort - Stage 1 must complete first",
    "agent_failure": "Retry agent 3 times with exponential backoff",
    "partial_success": "Continue with available data, log missing",
    "validation_fail": "Mark as incomplete, require manual review"
}
```

## VALIDIERUNGS-CHECKLISTE

- [ ] Stage 1 Output vorhanden?
- [ ] Alle 3 Enrichment-Agents erfolgreich?
- [ ] Mindestens 2 Vergleichslager gefunden?
- [ ] Genau 7 FAQs generiert?
- [ ] Similarity-Score berechnet?
- [ ] Workflow-Entscheidung getroffen?

## PERFORMANCE-METRIKEN

```json
{
  "target_time": "< 5 seconds per product",
  "parallel_possible": false,
  "sequential_required": true,
  "cache_strategy": "reuse dimensions for same bore"
}
```

## AUFRUF-BEISPIEL

```bash
# Für einzelnes Produkt
echo "Use stage2-orchestrator to enrich 6203-2RSH"

# Für Batch
for product in 6203-2RSH 6204-2RS 6303-ZZ; do
    echo "Enriching $product..."
    # Rufe Orchestrator
done
```

Beginne mit: "Stage 2 Enrichment Pipeline for [product]"