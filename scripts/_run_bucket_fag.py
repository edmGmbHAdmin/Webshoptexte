import sys
import json
import os
import random
import time
import argparse
from pathlib import Path
import subprocess


def sanitize_filename(name: str) -> str:
    import re
    return re.sub(r'[^A-Za-z0-9_.\-]+', '_', name).strip('_')


def main():
    ap = argparse.ArgumentParser(description='Scrape eine Liste von FAG-Bezeichnungen sequentiell über einen MCP-Port.')
    ap.add_argument('mcp_port', help='MCP Port, z.B. 3000')
    ap.add_argument('designation', nargs='+', help='Eine oder mehrere Bezeichnungen')
    ap.add_argument('--delay-per-item', type=float, default=float(os.environ.get('SCRAPE_DELAY_S', '1.6')), help='Basiswartezeit pro Artikel (Sekunden)')
    ap.add_argument('--delay-jitter', type=float, default=float(os.environ.get('SCRAPE_JITTER_S', '0.8')), help='Zufallsjitter +/- in Sekunden')
    args = ap.parse_args()

    port = str(args.mcp_port)
    items = list(args.designation)
    for des in items:
        out = Path('central-cache/fag/api/products') / f'{sanitize_filename(des)}.json'
        out.parent.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, 'scripts/fag_search_scrape.py', '--query', des, '--mcp-url', f'http://localhost:{port}', '--out', str(out)]
        proc = subprocess.run(cmd)
        if proc.returncode != 0 or not out.exists():
            err_dir = Path('central-cache/fag/api/products_errors')
            err_dir.mkdir(parents=True, exist_ok=True)
            with open(err_dir / f'{sanitize_filename(des)}.log','w',encoding='utf-8') as f:
                f.write(f'ERROR scraping {des} (MCP port {port})\n')
            print(f'Fehler beim Scrapen von {des}, weiter mit nächstem.', file=sys.stderr)
        else:
            print(f'OK: {des} -> {out}')
        # Rate limit mit Jitter
        base = max(0.0, float(args.delay_per_item))
        jit = max(0.0, float(args.delay_jitter))
        wait = base + random.uniform(-jit, jit)
        if wait < 0.2:
            wait = 0.2
        time.sleep(wait)


if __name__ == '__main__':
    main()

