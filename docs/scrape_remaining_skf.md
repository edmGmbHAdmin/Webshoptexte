# Scrape alle fehlenden SKF‑Lager (Codex Prompt)

Diese Anleitung kann 1:1 in einem zweiten Codex‑Terminal ausgeführt werden. Sie startet die MCP‑Container (Ports 3000/3001/3002), zieht fehlenden Longtext nach und scrapt iterativ alle fehlenden SKF‑Lager aus `data/processed/products_classified_all.json`, die nicht bereits in `central-cache/skf/api/skf_all_products_*.json` gelistet sind. Nicht‑Lager (z. B. Schmierstoffe/Zubehör/Dichtungen) werden automatisch gefiltert. Am Ende erfolgt eine Kurzstatistik; anschließend werden die Container gestoppt.

## Voraussetzungen

- Repo befindet sich im Arbeitsverzeichnis
- Virtuelle Umgebung `.venv` ist vorhanden (mit `requests`, `bs4` etc.)
- Docker ist installiert und lauffähig

## Prompt (zum Einfügen in Codex Terminal)

Ziel: Starte MCP (3000/3001/3002), führe Longtext‑Backfill aus und scrape alle fehlenden SKF‑Lager aus `data/processed/products_classified_all.json`, die nicht in `central-cache/skf/api/skf_all_products_*.json` gelistet sind. Wiederhole den Batch in 300er‑Schritten, bis „Keine fehlenden SKF-Artikel“ erscheint. Zeige danach eine kurze Ergebnisstatistik und stoppe die Container.

Schritte:

1) MCP starten und prüfen

```bash
cd docker
docker compose up -d
sleep 3
docker ps --format 'table {{.Names}}\t{{.Ports}}'
curl -fsS http://localhost:3000/health || true
curl -fsS http://localhost:3001/health || true
curl -fsS http://localhost:3002/health || true
cd ..
```

2) Virtuelle Umgebung aktivieren

```bash
source .venv/bin/activate
```

3) Longtext‑Backfill (bestehende JSONs mit fehlendem/zu kurzem Longtext)

```bash
python scripts/backfill_longtext.py --workers 3 --mcp-ports 3000 3001 3002 --limit 1000
```

4) Batch‑Scrape in Schleife, bis keine fehlenden SKF‑Artikel mehr gefunden

```bash
bash -lc 'set -e; MAX=10; for i in $(seq 1 $MAX); do \
  echo "Pass $i"; \
  OUT=$(python scripts/batch_scrape_to_central_cache.py --count 300 --workers 3 --mcp-ports 3000 3001 3002 2>&1 | tee "/tmp/batch_$i.log"); \
  if echo "$OUT" | grep -q "Keine fehlenden SKF-Artikel"; then echo "Fertig: keine fehlenden mehr."; break; fi; \
done'
```

5) Optional: Longtext‑Backfill erneut (für gerade neu hinzugekommene Dateien)

```bash
python scripts/backfill_longtext.py --workers 3 --mcp-ports 3000 3001 3002 --limit 1000
```

6) Ergebnisstatistik

```bash
bash -lc 'echo "Products:"; ls -1 central-cache/skf/api/products | wc -l; echo "Errors:"; ls -1 central-cache/skf/api/products_errors 2>/dev/null | wc -l'
```

7) MCP‑Container stoppen

```bash
cd docker
docker compose down
```

## Hinweise

- Das Batch‑Skript filtert Nicht‑Lager (Schmierstoffe, Zubehör, Dichtungen etc.) automatisch.
- Longtext und Bullets werden aus dem Produktbereich extrahiert und von globalen Menüeinträgen bereinigt.
- Falls du nur einen einzigen Batch laufen lassen willst, genügt:

```bash
source .venv/bin/activate
python scripts/batch_scrape_to_central_cache.py --count 300 --workers 3 --mcp-ports 3000 3001 3002
```

