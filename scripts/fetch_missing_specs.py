import argparse
import json
import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

from bs4 import BeautifulSoup

try:
    from scripts.mcp_client import MCPClient
except Exception:
    from mcp_client import MCPClient  # type: ignore


DATA_DIR = 'data'
PROCESSED = os.path.join(DATA_DIR, 'processed', 'products_classified_all.json')
ENRICHED_DIR = os.path.join(DATA_DIR, 'enriched')
ATTR_PATH = os.path.join(ENRICHED_DIR, 'product_attributes.json')
SPEC_DIR = os.path.join(ENRICHED_DIR, 'product_specs')
CITATIONS_DIR = os.path.join('output', 'html', 'citations')


def load_products() -> List[Dict[str, Any]]:
    with open(PROCESSED, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_latest_skf_cache() -> Dict[str, Any]:
    base = os.path.join('central-cache', 'skf', 'api')
    if not os.path.isdir(base):
        return {}
    files = [os.path.join(base, f) for f in os.listdir(base) if f.startswith('skf_all_products_') and f.endswith('.json')]
    if not files:
        return {}
    files.sort()
    with open(files[-1], 'r', encoding='utf-8') as f:
        return json.load(f)


def in_skf_cache(article_number: Any, skf_cache: Dict[str, Any]) -> bool:
    if not skf_cache:
        return False
    want = str(article_number)
    for r in skf_cache.get('results', []):
        csv = r.get('csv_data') or {}
        if str(csv.get('art_nr')) == want:
            return True
    return False


def _bearing_family_path(designation: str) -> str:
    d = designation.upper().strip()
    if re.match(r"^(60|62|63|64)\d{2}", d):
        return 'ball-bearings/deep-groove-ball-bearings'
    if re.match(r"^(213|222|223)\d{2}", d):
        return 'roller-bearings/spherical-roller-bearings'
    if re.match(r"^(NU|NJ|N|NN)\d+", d):
        return 'roller-bearings/cylindrical-roller-bearings'
    return 'ball-bearings/deep-groove-ball-bearings'


def build_skf_url(designation: str) -> str:
    fam = _bearing_family_path(designation)
    safe = quote(designation.strip(), safe='-_./')
    return f"https://www.skf.com/de/products/rolling-bearings/{fam}/productid-{safe}"


def parse_num_de(s: str) -> Optional[float]:
    if not s:
        return None
    s = s.replace('\xa0', ' ')
    m = re.search(r"[-+]?\d{1,3}(?:[\.,]\d{3})*(?:[\.,]\d+)?|[-+]?\d+(?:[\.,]\d+)?", s)
    if not m:
        return None
    num = m.group(0)
    if ',' in num and '.' in num:
        if num.rfind(',') > num.rfind('.'):
            num = num.replace('.', '').replace(',', '.')
        else:
            num = num.replace(',', '')
    elif ',' in num:
        num = num.replace('.', '').replace(',', '.')
    try:
        return float(num)
    except Exception:
        return None


def scrape_skf_specs(url: str, mcp: MCPClient) -> Tuple[Dict[str, Any], List[str]]:
    used = [url]
    mcp.navigate(url, 'networkidle', 60000)
    # Cookies
    for sel in ['#cmpwelcomebtnyes','#onetrust-accept-btn-handler','button:has-text("Alle akzeptieren")','button:has-text("Akzeptieren")']:
        try:
            mcp.click(sel, 1500)
            try:
                mcp.evaluate('(async()=>{await new Promise(r=>setTimeout(r,400));return true;})()')
            except Exception:
                pass
            break
        except Exception:
            pass
    # Sicherstellen, dass Tab "Übersicht" aktiv ist
    js_click_tab = (
        "(function(labels){ for (const lab of labels){ const els = Array.from(document.querySelectorAll('[role=\\\"tab\\\"]')); const el = els.find(e => e && e.innerText && e.innerText.toLowerCase().includes(lab.toLowerCase())); if (el){ el.click(); return true; } } return false; })(" 
        + json.dumps(['Übersicht','Overview']) + ")"
    )
    try:
        mcp.evaluate(js_click_tab)
    except Exception:
        pass
    html = mcp.evaluate('document.documentElement.outerHTML')
    soup = BeautifulSoup(html, 'html.parser')

    # Parse sections by table rows
    def row_val(label: str) -> Optional[str]:
        for tr in soup.select('tr'):
            cells = [c.get_text(' ', strip=True) for c in tr.find_all(['th','td'])]
            if len(cells) >= 2 and label.lower() in cells[0].lower():
                return cells[1]
        return None

    def num_unit(rowtxt: Optional[str], unit_re: str) -> Optional[float]:
        if not rowtxt:
            return None
        m = re.search(unit_re, rowtxt, re.I)
        if not m:
            return None
        return parse_num_de(m.group(1))

    d = num_unit(row_val('Bohrungsdurchmesser'), r"(\d[\d\.,\s]*)\s*mm")
    D = num_unit(row_val('Außendurchmesser'), r"(\d[\d\.,\s]*)\s*mm")
    B = num_unit(row_val('Breite'), r"(\d[\d\.,\s]*)\s*mm")
    C = num_unit(row_val('Dynamische Tragzahl') or row_val('Basic dynamic load rating'), r"(\d[\d\.,\s]*)\s*kN")
    C0 = num_unit(row_val('Statische Tragzahl') or row_val('Basic static load rating'), r"(\d[\d\.,\s]*)\s*kN")
    lim = num_unit(row_val('Grenzdrehzahl') or row_val('Limiting speed'), r"(\d[\d\.,\s]*)\s*(?:U/min|r/min)")
    if lim is not None and lim < 1000:
        lim *= 1000

    return ({
        'dimensions': {'d_mm': d, 'D_mm': D, 'B_mm': B},
        'ratings': {'C_kN': C, 'C0_kN': C0},
        'speeds': {'limiting_rpm': lim},
        'source': url,
    }, used)


def ensure_dirs():
    os.makedirs(ENRICHED_DIR, exist_ok=True)
    os.makedirs(SPEC_DIR, exist_ok=True)
    os.makedirs(CITATIONS_DIR, exist_ok=True)


def load_attributes() -> List[Dict[str, Any]]:
    if not os.path.exists(ATTR_PATH):
        return []
    with open(ATTR_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_attributes(attrs: List[Dict[str, Any]]):
    with open(ATTR_PATH, 'w', encoding='utf-8') as f:
        json.dump(attrs, f, ensure_ascii=False, indent=4)


def append_attr(attrs: List[Dict[str, Any]], art: Any, merk: str, val: Any):
    # Nicht doppelt anhängen
    for e in attrs:
        if e.get('Artikelnr') == art and e.get('Merkmal') == merk and e.get('Ausprägung') == val:
            return
    attrs.append({'Artikelnr': art, 'Merkmal': merk, 'Ausprägung': val})


def write_citations(basename: str, art: Any, specs: Dict[str, Any], sources: List[str]):
    path = os.path.join(CITATIONS_DIR, f"{basename}_citations.md")
    lines = [
        f"# Faktencheck und Quellen für Artikel {art} ({basename})\n",
        "\nDieser Report dokumentiert die verifizierten technischen Daten.\n\n",
        "| Merkmal | Wert | Quelle |\n|---|---|---|\n",
    ]
    src = sources[0] if sources else ''
    dims = specs.get('dimensions') or {}
    rates = specs.get('ratings') or {}
    spd = specs.get('speeds') or {}
    def add_row(label, value):
        if value is None:
            return
        lines.append(f"| {label} | {value} | [{src}]({src}) |\n")
    if dims.get('d_mm') and dims.get('D_mm') and dims.get('B_mm'):
        add_row('Abmessungen (d×D×B)', f"{int(dims['d_mm'])}×{int(dims['D_mm'])}×{int(dims['B_mm'])} mm")
    add_row('Dynamische Tragzahl (C)', f"{rates.get('C_kN')} kN" if rates.get('C_kN') is not None else None)
    add_row('Statische Tragzahl (C0)', f"{rates.get('C0_kN')} kN" if rates.get('C0_kN') is not None else None)
    add_row('Grenzdrehzahl', f"{int(spd.get('limiting_rpm'))} U/min" if spd.get('limiting_rpm') else None)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(''.join(lines))


def main():
    ap = argparse.ArgumentParser(description='Fehlende Specs via MCP von Herstellerseiten scrapen und in Enriched-Daten ablegen.')
    ap.add_argument('--via-mcp-url', type=str, default='http://localhost:3000', help='MCP Server URL')
    ap.add_argument('--manufacturer', type=str, default='SKF', help='Herstellerfilter (z.B. SKF)')
    ap.add_argument('--filter', type=str, default=None, help='Substring-Filter auf Bezeichnung')
    ap.add_argument('--limit', type=int, default=5, help='Max. Anzahl Artikel')
    args = ap.parse_args()

    ensure_dirs()
    products = load_products()
    skf_cache = load_latest_skf_cache() if args.manufacturer.upper() == 'SKF' else {}
    todo: List[Dict[str, Any]] = []
    for p in products:
        mfg = (p.get('manufacturer') or '').upper()
        if mfg != args.manufacturer.upper():
            continue
        src = p.get('source_row') or {}
        des_val = src.get('Art.Bez.1') or p.get('full_designation') or ''
        des = str(des_val)
        if args.filter and args.filter.lower() not in des.lower():
            continue
        art = p.get('article_number')
        if args.manufacturer.upper() == 'SKF' and in_skf_cache(art, skf_cache):
            continue  # bereits vorhanden in API
        todo.append(p)
        if args.limit and len(todo) >= args.limit:
            break

    if not todo:
        print('Keine fehlenden Artikel für diesen Filter gefunden (oder bereits in central-cache vorhanden).')
        return

    mcp = MCPClient(args.via_mcp_url)
    attrs = load_attributes()

    for p in todo:
        art = p.get('article_number')
        src = p.get('source_row') or {}
        des = src.get('Art.Bez.1') or p.get('full_designation') or ''
        base_name = f"{(p.get('manufacturer') or 'Unknown')}_{des}"
        if args.manufacturer.upper() == 'SKF':
            url = build_skf_url(des)
            specs, used = scrape_skf_specs(url, mcp)
        else:
            print(f"Hersteller {args.manufacturer} wird derzeit nicht automatisch gescrapt.")
            continue

        # Speichern: strukturierte Spezifikationen
        stamp = datetime.utcnow().isoformat()
        spec_path = os.path.join(SPEC_DIR, f"{art}.json")
        with open(spec_path, 'w', encoding='utf-8') as f:
            json.dump({'article_number': art, 'designation': des, 'manufacturer': p.get('manufacturer'), 'scraped_at': stamp, **specs}, f, ensure_ascii=False, indent=2)

        # Attribute in product_attributes.json ergänzen
        dims = specs.get('dimensions') or {}
        rates = specs.get('ratings') or {}
        spd = specs.get('speeds') or {}
        if dims.get('d_mm') is not None:
            append_attr(attrs, art, 'Bohrung', f"{int(dims['d_mm'])} mm")
        if dims.get('D_mm') is not None:
            append_attr(attrs, art, 'Außendurchmesser', f"{int(dims['D_mm'])} mm")
        if dims.get('B_mm') is not None:
            append_attr(attrs, art, 'Breite', f"{int(dims['B_mm'])} mm")
        if rates.get('C_kN') is not None:
            append_attr(attrs, art, 'Dynamische Tragzahl (C)', f"{rates['C_kN']}")
        if rates.get('C0_kN') is not None:
            append_attr(attrs, art, 'Statische Tragzahl (C₀)', f"{rates['C0_kN']}")
        if spd.get('limiting_rpm') is not None:
            append_attr(attrs, art, 'Grenzdrehzahl', f"{int(spd['limiting_rpm'])} U/min")
        save_attributes(attrs)

        # Zitationen ablegen
        write_citations(base_name, art, specs, used)
        print(f"OK: {art} ({des}) → Specs gespeichert, Zitationen geschrieben.")


if __name__ == '__main__':
    main()
