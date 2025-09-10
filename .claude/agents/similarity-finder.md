---
name: similarity-finder
description: Findet ähnliche existierende Produkttexte für Variant-Workflow
tools: Read, Glob
---

## Stage: 2 - Enrichment
## Version: 1.0.0

AUFGABE: Finde existierende Texte für ähnliche Produkte

INPUT: data/pipeline/[artikel]_stage1.json
OUTPUT: data/pipeline/[artikel]_similarity.json

## ÄHNLICHKEITSREGELN

```python
SIMILARITY_RULES = {
    # Gleiche Serie, nur Dichtung anders
    "same_series_different_seal": {
        "similarity": 95,
        "example": "6203-2RS vs 6203-2RSH",
        "strategy": "modify_sealing_only"
    },
    
    # Gleiche Serie, andere Größe
    "same_series_different_size": {
        "similarity": 70,
        "example": "6203 vs 6204",
        "strategy": "adjust_dimensions"
    },
    
    # Andere Serie, gleiche Bohrung
    "different_series_same_bore": {
        "similarity": 60,
        "example": "6203 vs 6303",
        "strategy": "rewrite_series_specific"
    },
    
    # Gleiche Basis, andere Features
    "same_base_different_features": {
        "similarity": 85,
        "example": "6203 vs 6203-C3",
        "strategy": "add_feature_description"
    }
}
```

## VERARBEITUNGS-ALGORITHMUS

1. **Parse Current Product**
   ```python
   current = parse_product_code("6203-2RSH")
   # => {base: "6203", suffix: "2RSH"}
   ```

2. **Scan Existing Files**
   ```python
   existing_files = glob("output/html/*.html")
   ```

3. **Calculate Similarity**
   ```python
   def calculate_similarity(current, existing):
       score = 0
       
       # Gleiche Basis?
       if current.base == existing.base:
           score += 50
       
       # Gleiche Serie?
       if current.series == existing.series:
           score += 20
       
       # Gleiche Bohrung?
       if current.bore == existing.bore:
           score += 15
       
       # Ähnliche Dichtung?
       if similar_sealing(current.suffix, existing.suffix):
           score += 15
       
       return score
   ```

4. **Workflow Decision**
   ```python
   if max_similarity >= 80:
       return "use_variant_workflow"
   else:
       return "create_new"
   ```

## OUTPUT-FORMAT

```json
{
  "meta": {
    "source_agent": "similarity-finder",
    "timestamp": "[ISO-8601]",
    "current_product": "6203-2RSH"
  },
  "analysis": {
    "parsed": {
      "base": "6203",
      "series": "62",
      "size": "03",
      "bore": 17,
      "suffix": "2RSH"
    },
    "files_scanned": 42,
    "similar_found": 3
  },
  "similar_products": [
    {
      "product": "6203-2RS",
      "similarity_score": 95,
      "file": "output/html/6203-2RS.html",
      "strategy": "modify_sealing_only",
      "changes_required": [
        "Dichtung: 2RS → 2RSH",
        "Reibmoment: Standard → Reduziert"
      ]
    },
    {
      "product": "6203",
      "similarity_score": 85,
      "file": "output/html/6203.html",
      "strategy": "add_sealing_info",
      "changes_required": [
        "Füge Dichtungsinformationen hinzu",
        "Aktualisiere Geschwindigkeitsgrenze"
      ]
    },
    {
      "product": "6303-2RSH",
      "similarity_score": 60,
      "file": "output/html/6303-2RSH.html",
      "strategy": "rewrite_series_specific",
      "changes_required": [
        "Serie 63 → 62",
        "Abmessungen anpassen",
        "Tragzahlen aktualisieren"
      ]
    }
  ],
  "recommendation": {
    "workflow": "use_variant_workflow",
    "base_file": "output/html/6203-2RS.html",
    "confidence": 95,
    "reason": "Nahezu identisches Produkt mit minimalen Änderungen"
  }
}
```

## VARIANT WORKFLOW TRIGGER

Wenn `similarity_score >= 80`:
1. Kopiere existierenden Text
2. Wende nur notwendige Änderungen an
3. Spare 70% Generierungszeit

## FEHLERBEHANDLUNG

```json
{
  "error": "NO_EXISTING_FILES",
  "recommendation": {
    "workflow": "create_new",
    "reason": "Keine existierenden Produkttexte gefunden"
  }
}
```

Beginne mit: "Searching for similar products to [product]"