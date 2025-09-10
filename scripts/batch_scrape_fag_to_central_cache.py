import argparse
import csv
import glob
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import List


CENTRAL_PRODUCTS_DIR = Path('central-cache/fag/api/products')
CENTRAL_API_DIR = Path('central-cache/fag/api')


def load_products() -> List[dict]:
    with open('data/processed/products_classified_all.json','r',encoding='utf-8') as f:
        return json.load(f)


def load_fag_api_set() -> set:
    have = set()
    if not CENTRAL_API_DIR.exists():
        return have
    files = [p for p in CENTRAL_API_DIR.iterdir() if p.is_file() and p.suffix == '.json']
    for fp in sorted(files):
        try:
            data = json.load(open(fp,'r',encoding='utf-8'))
        except Exception:
            continue
        if isinstance(data, dict) and isinstance(data.get('results'), list):
            for r in data['results']:
                if isinstance(r, dict):
                    csvd = r.get('csv_data') or {}
                    des = (csvd.get('designation') or '').strip()
                    if des:
                        have.add(des.upper())
        elif isinstance(data, list):
            for r in data:
                if isinstance(r, dict):
                    des = (r.get('designation') or '').strip()
                    if not des:
                        csvd = (r.get('data') or {}).get('csv_data') if isinstance(r.get('data'), dict) else {}
                        des = (csvd.get('designation') or '').strip()
                    if des:
                        have.add(des.upper())
    return have


def sanitize_filename(name: str) -> str:
    return re.sub(r'[^A-Za-z0-9_.\-]+', '_', name).strip('_')


def is_probably_bearing(designation: str, desc2: str) -> bool:
    d = (designation or '').upper().strip()
    t = (desc2 or '').lower()
    EXCLUDE = (
        'schmier', 'fett', 'lubricant', 'grease', 'öl', 'zubehör', 'dichtung', 'dicht', 'abdichtung',
        'werkzeug', 'tool', 'montage', 'adapter', 'abzieher', 'hülse', 'tsn', 'v-ring', 'wellendichtring',
        'dichtscheibe', 'sealing', 'housing', 'gehäuse', 'lagergehäuse', 'ring', 'nut', 'mutter', 'frb', 'kugelkäfig'
    )
    if any(x in t for x in EXCLUDE):
        return False
    if d.startswith('LG') or d.startswith('TSN') or d.startswith('KM ') or d.startswith('MB ') or d.startswith('FRB'):
        return False
    PATTERNS = [
        r'^(60|62|63|64)\d{2}',
        r'^(213|222|223|230|231|232)\d{2}',
        r'^(NU|NJ|N|NN)\d+',
        r'^(302|303|320|322|330|331|332)\d+',
        r'^(51|52|53)\d{3}',
        r'^Y[A-Z]{1,3}\s?\d+',
        r'^1726\d+',
        r'^\d{3,4}[- ]?\d{1,4}',
    ]
    if any(re.match(p, d) for p in PATTERNS):
        return True
    if 'lager' in t or 'bearing' in t:
        return True
    return False


def main():
    ap = argparse.ArgumentParser(description='Batch-Scrape fehlende FAG-Produkte (Medias) parallel über MCP und speichere pro Artikel in central-cache.')
    ap.add_argument('--count', type=int, default=100, help='Anzahl fehlender Artikel')
    ap.add_argument('--workers', type=int, default=2, help='Anzahl paralleler Scraper (MCP-Instanzen)')
    ap.add_argument('--mcp-ports', nargs='*', default=['3000','3001','3002'], help='Ports der MCP-Server')
    ap.add_argument('--from-csv-dir', type=str, default=None, help='Optional: CSV-Verzeichnis mit FAG-Dateien (z.B. data/input/FAG). Nimmt Bezeichnungen aus Art.Bez.1.')
    ap.add_argument('--delay-per-item', type=float, default=2.0, help='Wartezeit je Artikel pro Worker (Sekunden)')
    ap.add_argument('--delay-jitter', type=float, default=1.0, help='Jitter +/- Sekunden je Artikel')
    ap.add_argument('--stagger-start-s', type=float, default=3.0, help='Verzögerung zwischen Start der Worker (Sekunden)')
    args = ap.parse_args()

    CENTRAL_PRODUCTS_DIR.mkdir(parents=True, exist_ok=True)

    missing: List[str] = []
    central_files = {p.stem.upper() for p in CENTRAL_PRODUCTS_DIR.glob('*.json')}
    if args.from_csv_dir:
        csv_dir = Path(args.from_csv_dir)
        if not csv_dir.exists():
            print(f'CSV-Verzeichnis nicht gefunden: {csv_dir}', file=sys.stderr)
            sys.exit(2)
        for fp in sorted(csv_dir.glob('*.csv')):
            with open(fp, 'r', encoding='utf-8') as f:
                r = csv.DictReader(f, delimiter=';')
                for row in r:
                    des = (row.get('Art.Bez.1') or '').strip()
                    desc2 = (row.get('Art.Bez.2') or '')
                    if not des:
                        continue
                    if not is_probably_bearing(des, desc2):
                        continue
                    if sanitize_filename(des).upper() in central_files:
                        continue
                    missing.append(des)
                    if len(missing) >= args.count:
                        break
            if len(missing) >= args.count:
                break
    else:
        products = load_products()
        fag_api = load_fag_api_set()
        for p in products:
            if (p.get('manufacturer') or '').upper() not in ('FAG','SCHAEFFLER'):
                continue
            src = p.get('source_row') or {}
            des_raw = src.get('Art.Bez.1') or p.get('full_designation') or ''
            des = str(des_raw).strip()
            desc2 = str(src.get('Art.Bez.2') or '')
            if not des:
                continue
            if not is_probably_bearing(des, desc2):
                continue
            if des.upper() in fag_api:
                continue
            if sanitize_filename(des).upper() in central_files:
                continue
            missing.append(des)
            if len(missing) >= args.count:
                break

    if not missing:
        print('Keine fehlenden FAG-Artikel gefunden (oder count=0).')
        return

    ports = args.mcp_ports[:args.workers]
    buckets: List[List[str]] = [[] for _ in ports]
    for i, des in enumerate(missing):
        buckets[i % len(ports)].append(des)

    procs = []
    for idx, (port, bucket) in enumerate(zip(ports, buckets)):
        if not bucket:
            continue
        cmd = [sys.executable, 'scripts/_run_bucket_fag.py', port, '--delay-per-item', str(args.delay_per_item), '--delay-jitter', str(args.delay_jitter)] + bucket
        procs.append(subprocess.Popen(cmd))
        if args.stagger_start_s and idx < len(ports) - 1:
            try:
                time.sleep(float(args.stagger_start_s))
            except Exception:
                pass

    exit_codes = [p.wait() for p in procs]
    if any(code != 0 for code in exit_codes):
        print('Einige Scraper sind mit Fehlern beendet.', file=sys.stderr)
        sys.exit(1)
    print('FAG Batch-Scrape abgeschlossen. Dateien unter central-cache/fag/api/products/')


if __name__ == '__main__':
    main()