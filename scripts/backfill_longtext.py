import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import List


def sanitize_filename(name: str) -> str:
    return re.sub(r'[^A-Za-z0-9_.\-]+', '_', name).strip('_')


def find_candidates(base_dir: Path) -> List[str]:
    items: List[str] = []
    for p in sorted((base_dir / 'products').glob('*.json')):
        try:
            with open(p, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception:
            continue
        q = (data.get('query') or '').strip()
        if not q:
            # derive from filename as last resort
            q = p.stem.replace('_', ' ')
        ov = data.get('overview') or {}
        lt = (ov.get('long_text') or '').strip()
        # Candidate if long_text missing or very short
        if len(lt) < 40 and q:
            items.append(q)
    return items


def main():
    ap = argparse.ArgumentParser(description='Backfill: Re-scrape existing product JSONs that miss long_text.')
    ap.add_argument('--mcp-ports', nargs='*', default=['3000','3001','3002'], help='Ports of MCP servers')
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--limit', type=int, default=200, help='Max items to process')
    args = ap.parse_args()

    base = Path('central-cache/skf/api')
    candidates = find_candidates(base)
    if not candidates:
        print('No candidates for long_text backfill found.')
        return
    items = candidates[: args.limit]
    print(f'Backfilling long_text for {len(items)} items...')

    ports = args.mcp_ports[: args.workers]
    buckets: List[List[str]] = [[] for _ in ports]
    for i, des in enumerate(items):
        buckets[i % len(ports)].append(des)

    procs = []
    for port, bucket in zip(ports, buckets):
        if not bucket:
            continue
        cmd = [sys.executable, 'scripts/_run_bucket.py', port] + bucket
        procs.append(subprocess.Popen(cmd))

    exit_codes = [p.wait() for p in procs]
    if any(code != 0 for code in exit_codes):
        print('Some backfill jobs ended with errors.', file=sys.stderr)
        sys.exit(1)
    print('Backfill complete.')


if __name__ == '__main__':
    main()

