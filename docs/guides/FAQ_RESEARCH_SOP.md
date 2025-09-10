# SOP: FAQ-Recherche für B2B-Produkttexte (DE)

## Ziel
Kurz, relevante FAQ-Fragen je SKU aus realen Suchintentionen ableiten; Antworten bleiben faktenbasiert und stützen sich ausschließlich auf `central-cache`.

## Quellen & Tools
- Google.de: Autosuggest und „People also ask“ (PAA)
- Bing.com: Autosuggest/Related Questions (Validierung/Zweitquelle)
- EDM-Kanäle: On‑Site‑Suche, Support-/Sales‑Rückmeldungen
- Fachportale (DE): Konstruktionspraxis, Antriebstechnik, MaschinenMarkt (nur Themenfindung)
- Hinweis: Inhalte niemals kopieren; Zahlen/Fakten ausschließlich aus `central-cache` übernehmen.

## Workflow (manuell)
1) Seeds definieren (deutsch): Produktbezeichnung (exakt), Reihe, Suffixe, Funktionsbegriffe.
2) Google-Autosuggest abfragen; sinnvolle Vorschläge notieren (max. 10) und deduplizieren.
3) PAA prüfen; 2–4 wiederkehrende Themen sammeln (keine Inhalte übernehmen).
4) Bing-Related prüfen; Themen validieren oder ergänzen.
5) EDM-Insights (Support/On‑Site) querchecken; häufige Kundenfragen priorisieren.
6) Fragen formulieren: klare, vollständige Sätze in korrektem Deutsch; keine Marken-/Herstellerverweise.
7) Auswahl auf 3–5 FAQ-Fragen begrenzen (Relevanz, Klarheit, Nicht-Duplikat zu „Technische Daten“).

## Seed-Beispiele (DE)
- Suffix/Prinzip: „2rs1 vs 2z“, „2rsl dichtung“, „lagerluft cn c3“
- Produkt: „SKF 22216 EK/C3“, „6006 2RS1 C3“, „SNL 519-616 Gehäuse“
- Zubehör: „Abziehhülse AH 316“, „Spannhülse H 316“, „FRB Festring Auswahl“

## Dokumentation (leichtgewichtig)
- Notizen: `docs/research/<SKU>_faq_notes.md` (Quelle + Stichworte, keine kopierten Inhalte)
- Optional JSON: `docs/research/<SKU>_faq.json` mit Feldern `sku`, `queries`, `topics`, `selected_faq`

## Qualitätssicherung
- Keine internen Marker im HTML (z. B. „(Fallback)“)
- FAQ-Fragen sind vollständige Sätze; keine Stichworte
- Aussagen/Zahlen in Antworten ausschließlich aus `central-cache`
- Fokus bleibt auf aktuellem Artikel; Variantenhinweise sind erlaubt, aber klar abgegrenzt

## Handover an Text
- 3–5 Fragen in die HTML-Sektion „Technische FAQ“ übernehmen.
- Antworten neutral formulieren; wenn Zahlen fehlen → ohne Zahlen erklären.
