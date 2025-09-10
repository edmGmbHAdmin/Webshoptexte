import argparse
import json
import os
import re
import subprocess
import time
import sys
from pathlib import Path
from typing import List


CENTRAL_PRODUCTS_DIR = Path('central-cache/skf/api/products')


def load_products() -> List[dict]:
    with open('data/processed/products_classified_all.json','r',encoding='utf-8') as f:
        return json.load(f)


def load_skf_api_set() -> set:
    base = Path('central-cache/skf/api')
    have = set()
    if not base.exists():
        return have
    # Sammle alle JSON-Dateien direkt im api-Verzeichnis (keine Unterordner wie products/)
    files = [p for p in base.iterdir() if p.is_file() and p.suffix == '.json']
    for fp in sorted(files):
        try:
            with open(fp, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception:
            continue
        # Variante A: API-Schema mit results -> csv_data.designation
        if isinstance(data, dict) and isinstance(data.get('results'), list):
            for r in data['results']:
                des = ''
                if isinstance(r, dict):
                    csvd = r.get('csv_data') or {}
                    des = (csvd.get('designation') or '').strip()
                if des:
                    have.add(des.upper())
            continue
        # Variante B: Liste von Einträgen mit Top-Level designation
        if isinstance(data, list):
            for r in data:
                if not isinstance(r, dict):
                    continue
                des = (r.get('designation') or '').strip()
                if not des:
                    # Fallback nested csv_data
                    csvd = (r.get('data') or {}).get('csv_data') if isinstance(r.get('data'), dict) else {}
                    des = (csvd.get('designation') or '').strip()
                if des:
                    have.add(des.upper())
            continue
        # Sonst ignorieren
    return have


def sanitize_filename(name: str) -> str:
    return re.sub(r'[^A-Za-z0-9_.\-]+', '_', name).strip('_')


def is_probably_bearing(designation: str, desc2: str) -> bool:
    d = (designation or '').upper().strip()
    t = (desc2 or '').lower()
    # Exclude obvious non-bearing categories
    EXCLUDE = (
        'schmier', 'fett', 'lubricant', 'grease', 'öl', 'zubehör', 'dichtung', 'dicht', 'abdichtung',
        'werkzeug', 'tool', 'montage', 'adapter', 'abzieher', 'hülse', 'tsn', 'v-ring', 'wellendichtring',
        'dichtscheibe', 'sealing', 'housing', 'gehäuse', 'lagergehäuse'
    )
    if any(x in t for x in EXCLUDE):
        return False
    # Exclude by code prefixes commonly non-bearing
    if d.startswith('LG') or d.startswith('LGH') or d.startswith('LGF') or d.startswith('TSN'):
        return False
    # Include by common bearing code patterns
    PATTERNS = [
        r'^(60|62|63|64)\d{2}',                 # deep groove ball bearings
        r'^(213|222|223|230|231|232)\d{2}',     # spherical roller bearings
        r'^(NU|NJ|N|NN)\d+',                    # cylindrical roller bearings
        r'^(302|303|320|322|330|331|332)\d+',   # tapered roller bearings
        r'^(51|52|53)\d{3}$',                   # thrust ball bearings
        r'^Y[A-Z]{1,3}\s?\d+',                 # Y-bearing units/inserts (e.g., YET 206)
        r'^1726\d+',                            # thin section variants
        r'^\d{3,4}[- ]?\d{1,4}',               # generic numeric series like 6205-2RSH, 32012
    ]
    if any(re.match(p, d) for p in PATTERNS):
        return True
    # Fallback: textual hint that it is a bearing
    if 'lager' in t or 'bearing' in t:
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description='Batch-Scrape fehlende SKF-Produkte parallel über MCP und speichere pro Artikel in central-cache.')
    ap.add_argument('--count', type=int, default=5, help='Anzahl fehlender Artikel')
    ap.add_argument('--workers', type=int, default=3, help='Anzahl paralleler Scraper (MCP-Instanzen)')
    ap.add_argument('--mcp-ports', nargs='*', default=['3000','3001','3002'], help='Ports der MCP-Server')
    ap.add_argument('--from-csv-dir', type=str, default=None, help='Optional: CSV-Verzeichnis mit SKF-Dateien (z.B. data/input/SKF). Nimmt Bezeichnungen aus Art.Bez.1.')
    ap.add_argument('--delay-per-item', type=float, default=1.6, help='Wartezeit je Artikel pro Worker (Sekunden)')
    ap.add_argument('--delay-jitter', type=float, default=0.8, help='Jitter +/- Sekunden je Artikel')
    ap.add_argument('--stagger-start-s', type=float, default=1.5, help='Verzögerung zwischen Start der Worker (Sekunden)')
    args = ap.parse_args()

    CENTRAL_PRODUCTS_DIR.mkdir(parents=True, exist_ok=True)

    missing: List[str] = []
    if args.from_csv_dir:
        # Quelle: CSVs im Verzeichnis
        import csv, glob
        from pathlib import Path as _P
        csv_dir = _P(args.from_csv_dir)
        if not csv_dir.exists():
            print(f'CSV-Verzeichnis nicht gefunden: {csv_dir}', file=sys.stderr)
            sys.exit(2)
        # Sammle Bezeichnungen in sortierter Reihenfolge über alle CSVs
        central_files = {p.stem.upper() for p in CENTRAL_PRODUCTS_DIR.glob('*.json')}
        for fp in sorted(glob.glob(str(csv_dir / '*.csv'))):
            with open(fp, 'r', encoding='utf-8') as f:
                r = csv.DictReader(f, delimiter=';')
                for row in r:
                    des = (row.get('Art.Bez.1') or '').strip()
                    desc2 = (row.get('Art.Bez.2') or '')
                    if not des:
                        continue
                    if not is_probably_bearing(des, desc2):
                        continue
                    # Überspringe bereits vorhandene Dateien in central-cache
                    name = sanitize_filename(des).upper()
                    if name in central_files:
                        continue
                    missing.append(des)
                    if len(missing) >= args.count:
                        break
            if len(missing) >= args.count:
                break
    else:
        # Standardquelle: processed products + SKF API Vergleich
        products = load_products()
        skf_api = load_skf_api_set()
        central_files = {p.stem.upper() for p in CENTRAL_PRODUCTS_DIR.glob('*.json')}
        for p in products:
            if (p.get('manufacturer') or '').upper() != 'SKF':
                continue
            src = p.get('source_row') or {}
            des_raw = src.get('Art.Bez.1') or p.get('full_designation') or ''
            des = str(des_raw).strip()
            desc2 = str(src.get('Art.Bez.2') or '')
            if not des:
                continue
            # Skip non-bearing categories
            if not is_probably_bearing(des, desc2):
                continue
            if des.upper() in skf_api:
                continue
            if sanitize_filename(des).upper() in central_files:
                continue
            missing.append(des)
            if len(missing) >= args.count:
                break

    if not missing:
        print('Keine fehlenden SKF-Artikel gefunden (oder count=0).')
        return

    # Round-Robin auf Worker verteilen
    ports = args.mcp_ports[:args.workers]
    buckets: List[List[str]] = [[] for _ in ports]
    for i, des in enumerate(missing):
        buckets[i % len(ports)].append(des)

    procs = []
    for idx, (port, bucket) in enumerate(zip(ports, buckets)):
        if not bucket:
            continue
        # Erzeuge eine Kommandozeile, die nacheinander die Artikel dieses Buckets scrapt
        cmd = [sys.executable, 'scripts/_run_bucket.py', port, '--delay-per-item', str(args.delay_per_item), '--delay-jitter', str(args.delay_jitter)] + bucket
        procs.append(subprocess.Popen(cmd))
        # Worker-Start staffeln, um gleichzeitige Peaks zu vermeiden
        if args.stagger_start_s and idx < len(ports) - 1:
            try:
                time.sleep(float(args.stagger_start_s))
            except Exception:
                pass

    # Warten bis alle fertig
    exit_codes = [p.wait() for p in procs]
    if any(code != 0 for code in exit_codes):
        print('Einige Scraper sind mit Fehlern beendet.', file=sys.stderr)
        sys.exit(1)
    print('Batch-Scrape abgeschlossen. Dateien unter central-cache/skf/api/products/')


if __name__ == '__main__':
    main()
