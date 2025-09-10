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
    ap = argparse.ArgumentParser(description='Scrape eine Liste von SKF-Bezeichnungen sequentiell über einen MCP-Port.')
    ap.add_argument('mcp_port', help='MCP Port, z.B. 3000')
    ap.add_argument('designation', nargs='+', help='Eine oder mehrere Bezeichnungen')
    ap.add_argument('--delay-per-item', type=float, default=float(os.environ.get('SCRAPE_DELAY_S', '1.2')), help='Basiswartezeit pro Artikel (Sekunden)')
    ap.add_argument('--delay-jitter', type=float, default=float(os.environ.get('SCRAPE_JITTER_S', '0.6')), help='Zufallsjitter +/- in Sekunden')
    args = ap.parse_args()

    port = str(args.mcp_port)
    items = list(args.designation)
    for des in items:
        out = Path('central-cache/skf/api/products') / f'{sanitize_filename(des)}.json'
        out.parent.mkdir(parents=True, exist_ok=True)
        # 1) Primär: MCP-Scraper
        cmd = [sys.executable, 'scripts/skf_search_scrape.py', '--query', des, '--mcp-url', f'http://localhost:{port}', '--out', str(out)]
        proc = subprocess.run(cmd)
        # 2) Optionaler Fallback: Nur wenn explizit erlaubt per Env ALLOW_HTTP_FALLBACK=1
        proc2 = subprocess.CompletedProcess(cmd, 0)
        if (proc.returncode != 0 or not out.exists()) and os.environ.get('ALLOW_HTTP_FALLBACK') == '1':
            http_cmd = [sys.executable, 'scripts/skf_scrape_http.py', '--query', des, '--outdir', str(out.parent)]
            proc2 = subprocess.run(http_cmd)
        # Auswertung
        if (proc.returncode != 0 and (proc2.returncode != 0 or os.environ.get('ALLOW_HTTP_FALLBACK') != '1')) or not out.exists():
            # Fehler protokollieren, aber weiter machen
            err_dir = Path('central-cache/skf/api/products_errors')
            err_dir.mkdir(parents=True, exist_ok=True)
            with open(err_dir / f'{sanitize_filename(des)}.log','w',encoding='utf-8') as f:
                tried = ' + HTTP fallback' if os.environ.get('ALLOW_HTTP_FALLBACK') == '1' else ''
                f.write(f'ERROR scraping {des} (MCP port {port}{tried})\n')
            print(f'Fehler beim Scrapen von {des}, weiter mit nächstem.', file=sys.stderr)
        else:
            print(f'OK: {des} -> {out}')
        # Rate limiting mit Jitter
        base = max(0.0, float(args.delay_per_item))
        jit = max(0.0, float(args.delay_jitter))
        wait = base + random.uniform(-jit, jit)
        if wait < 0.2:
            wait = 0.2
        time.sleep(wait)


if __name__ == '__main__':
    main()
