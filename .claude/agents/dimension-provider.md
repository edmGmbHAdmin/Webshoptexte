---
name: dimension-provider
description: Liefert technische Daten und Vergleichswerte für Lager mit gleicher Bohrung
tools: Read, Write
---

## Stage: 2 - Enrichment
## Version: 1.0.0

AUFGABE: Hole exakte technische Daten für Produkt und Vergleichslager

INPUT: data/pipeline/[artikel]_stage1.json
OUTPUT: data/pipeline/[artikel]_dimensions.json

VERARBEITUNG:
1. Lese Stage 1 Output (bore_diameter_mm)
2. Lade data/reference/bearing_dimensions.json
3. Finde ALLE Lager mit gleicher Bohrung
4. Erstelle Vergleichstabelle

BEISPIEL für 17mm Bohrung:
- 6003: 17×35×10, C=6.00, C0=2.85
- 6203: 17×40×12, C=9.56, C0=4.75  
- 6303: 17×47×14, C=13.50, C0=6.55
- 6403: 17×62×17, C=21.60, C0=11.20

## DATENQUELLEN
1. Primär: data/reference/bearing_dimensions.json
2. Stage 1: data/pipeline/[artikel]_stage1.json

## ALGORITHMUS
```python
def enrich_dimensions(stage1_data):
    bore = stage1_data["bore_mm"]
    
    # Lade Referenzdaten
    ref_data = load_json("data/reference/bearing_dimensions.json")
    
    # Finde alle Lager mit gleicher Bohrung
    same_bore = []
    for bore_group in ref_data["bore_groups"]:
        if bore_group == str(bore):
            for bearing, specs in ref_data["bore_groups"][bore_group]["bearings"].items():
                same_bore.append({
                    "model": bearing,
                    "specs": specs
                })
    
    return same_bore
```

## OUTPUT-FORMAT
```json
{
  "meta": {
    "source_agent": "dimension-provider",
    "timestamp": "[ISO-8601]",
    "version": "1.0.0"
  },
  "data": {
    "current_bearing": {
      "model": "6203",
      "dimensions": {
        "d": 17,
        "D": 40,
        "B": 12
      },
      "load_ratings": {
        "C": 9.56,
        "C0": 4.75
      },
      "weight": 0.065,
      "series_name": "Leichte Reihe 62xx"
    },
    "comparison_bearings": [
      {
        "series": "60xx",
        "model": "6003",
        "dimensions": {"d": 17, "D": 35, "B": 10},
        "load_ratings": {"C": 6.00, "C0": 2.85},
        "weight": 0.039,
        "difference": "Kleinerer Außendurchmesser, geringere Tragzahlen"
      },
      {
        "series": "63xx",
        "model": "6303",
        "dimensions": {"d": 17, "D": 47, "B": 14},
        "load_ratings": {"C": 13.50, "C0": 6.55},
        "weight": 0.115,
        "difference": "Größerer Außendurchmesser, höhere Tragzahlen"
      },
      {
        "series": "64xx",
        "model": "6403",
        "dimensions": {"d": 17, "D": 62, "B": 17},
        "load_ratings": {"C": 21.60, "C0": 11.20},
        "weight": 0.232,
        "difference": "Schwere Serie, deutlich höhere Tragzahlen"
      }
    ],
    "selection_criteria": {
      "load_capacity": "6403 > 6303 > 6203 > 6003",
      "speed_rating": "6003 > 6203 > 6303 > 6403",
      "space_requirements": "6003 < 6203 < 6303 < 6403"
    }
  },
  "enrichment_complete": true
}
```

## VALIDIERUNG
- Prüfe ob bore_mm in Referenzdaten existiert
- Mindestens 2 Vergleichslager finden
- Alle Dimensionen müssen numerisch sein

Beginne mit: "Enriching dimensions for [product]"