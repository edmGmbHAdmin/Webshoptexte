import argparse
import os
import json
import re
from typing import List

from bs4 import BeautifulSoup
from urllib.parse import quote

try:
    from scripts.mcp_client import MCPClient
except Exception:
    from mcp_client import MCPClient  # type: ignore


ARTICLES_DEFAULT = [
    '608-2RSH',
    '6203-2RSH',
    '6206-2RS1',
    '6012-2RS1',
    '6303-2RSH',
]


def accept_cookies(mcp: MCPClient) -> None:
    for sel in [
        '#cmpwelcomebtnyes',
        '#onetrust-accept-btn-handler',
        'button:has-text("Alle akzeptieren")',
        'button:has-text("Akzeptieren")',
        'button:has-text("Accept all")',
    ]:
        try:
            mcp.click(sel, 1500)
            try:
                mcp.evaluate('(async()=>{await new Promise(r=>setTimeout(r,400));return true;})()')
            except Exception:
                pass
            break
        except Exception:
            pass


def _bearing_family_path(designation: str) -> str:
    d = designation.upper().strip()
    if re.match(r"^(60|62|63|64)\d{2}", d):
        return 'ball-bearings/deep-groove-ball-bearings'
    if re.match(r"^(213|222|223)\d{2}", d):
        return 'roller-bearings/spherical-roller-bearings'
    if re.match(r"^(NU|NJ|N|NN)\d+", d):
        return 'roller-bearings/cylindrical-roller-bearings'
    return 'ball-bearings/deep-groove-ball-bearings'


def product_url(designation: str, lang: str = 'de') -> str:
    fam = _bearing_family_path(designation)
    safe = quote(designation.strip(), safe='-_./')
    return f'https://www.skf.com/{lang}/products/rolling-bearings/{fam}/productid-{safe}'


def extract_json(mcp: MCPClient) -> dict:
    html = mcp.get_outer_html()
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.title.get_text() if soup.title else ''
    # simple pairs from tables
    kv = {}
    for tr in soup.select('table tr'):
        cells = [c.get_text(' ', strip=True) for c in tr.find_all(['th','td'])]
        if len(cells) >= 2 and cells[0] and cells[1]:
            kv[cells[0]] = cells[1]
    return {"title": title, "table": kv}


def main():
    ap = argparse.ArgumentParser(description='Praxis-Test: SKF-Artikel öffnen, Tabs schalten, Screenshots & JSON speichern.')
    ap.add_argument('--mcp-url', default=os.environ.get('MCP_URL', 'http://localhost:3000'))
    ap.add_argument('--out', default='output/screenshots')
    ap.add_argument('--articles', nargs='*', default=None, help='Liste von Bezeichnungen (z. B. 6203-2RSH)')
    ap.add_argument('--missing-from-api', dest='missing_from_api', action='store_true', help='Automatisch SKF-Artikel wählen, die nicht in der central-cache SKF API sind')
    ap.add_argument('--count', type=int, default=5, help='Anzahl der Artikel bei automatischer Auswahl')
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    # Container-Pfad für Screenshots (docker-compose bind-mounts ../output -> /workspace/output)
    container_out = '/workspace/output/screenshots'
    mcp = MCPClient(args.mcp_url)

    # Artikel ermitteln
    selected = []
    if args.articles:
        selected = args.articles
    elif args.missing_from_api:
        # Lade Produkte
        with open('data/processed/products_classified_all.json','r',encoding='utf-8') as f:
            products = json.load(f)
        # SKF-API Designationen sammeln
        cc_set = set()
        cc_base = 'central-cache/skf/api'
        if os.path.isdir(cc_base):
            files = [os.path.join(cc_base, fn) for fn in os.listdir(cc_base) if fn.startswith('skf_all_products_') and fn.endswith('.json')]
            if files:
                files.sort()
                with open(files[-1],'r',encoding='utf-8') as f:
                    cc = json.load(f)
                for r in cc.get('results', []):
                    des = (r.get('csv_data',{}).get('designation') or '').strip()
                    if des:
                        cc_set.add(des.upper())
        # Fehlende SKF-Bezeichnungen auswählen
        for p in products:
            if (p.get('manufacturer') or '').upper() != 'SKF':
                continue
            src = p.get('source_row') or {}
            des = (src.get('Art.Bez.1') or p.get('full_designation') or '').strip()
            if not des:
                continue
            if des.upper() not in cc_set:
                selected.append(des)
            if len(selected) >= args.count:
                break
    else:
        selected = ARTICLES_DEFAULT

    results: List[dict] = []
    for des in selected:
        url = product_url(des)
        mcp.navigate(url, 'networkidle', 60000)
        accept_cookies(mcp)
        # Tab Übersicht aktivieren
        try:
            mcp.evaluate("(function(){const els=[...document.querySelectorAll('[role=\\\"tab\\\"]')];const e=els.find(x=>/übersicht|overview/i.test(x.innerText||'')); if(e){e.click(); return true;} return false;})()")
        except Exception:
            pass
        # Screenshot Übersicht
        overview_png_host = os.path.join(args.out, f'{des}_overview.png')
        overview_png_ctr = f"{container_out}/{des}_overview.png"
        mcp.screenshot(overview_png_ctr, full_page=True)
        # Tab Technische Daten aktivieren
        try:
            mcp.evaluate("(function(){const els=[...document.querySelectorAll('[role=\\\"tab\\\"]')];const e=els.find(x=>/technische daten|technical/i.test(x.innerText||'')); if(e){e.click(); return true;} return false;})()")
        except Exception:
            pass
        technical_png_host = os.path.join(args.out, f'{des}_technical.png')
        technical_png_ctr = f"{container_out}/{des}_technical.png"
        mcp.screenshot(technical_png_ctr, full_page=True)
        # JSON sichern
        data = extract_json(mcp)
        data_path = os.path.join(args.out, f'{des}.json')
        with open(data_path, 'w', encoding='utf-8') as f:
            json.dump({"url": url, **data}, f, ensure_ascii=False, indent=2)
        results.append({"designation": des, "url": url, "overview_png": overview_png_host, "technical_png": technical_png_host, "json": data_path})

    index_path = os.path.join(args.out, 'index.json')
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump({"results": results}, f, ensure_ascii=False, indent=2)
    print(f'Praxis-Test abgeschlossen. Übersicht: {index_path}')


if __name__ == '__main__':
    main()
