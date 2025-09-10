import argparse
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import requests


def sanitize_filename(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.\-]+", "_", name).strip("_")


def _family_paths() -> List[str]:
    return [
        'ball-bearings/deep-groove-ball-bearings',
        'roller-bearings/spherical-roller-bearings',
        'roller-bearings/cylindrical-roller-bearings',
    ]


def _guess_family(designation: str) -> List[str]:
    d = designation.upper().strip()
    if re.match(r'^(60|62|63|64)\d{2}', d):
        return ['ball-bearings/deep-groove-ball-bearings'] + [p for p in _family_paths() if 'deep-groove' not in p]
    if re.match(r'^(213|222|223)\d{2}', d):
        return ['roller-bearings/spherical-roller-bearings'] + [p for p in _family_paths() if 'spherical' not in p]
    if re.match(r'^(NU|NJ|N|NN)\d+', d):
        return ['roller-bearings/cylindrical-roller-bearings'] + [p for p in _family_paths() if 'cylindrical' not in p]
    return _family_paths()


def build_candidate_urls(designation: str, langs: List[str]) -> List[str]:
    safe = quote(designation.strip(), safe='-_.')
    urls: List[str] = []
    for lang in langs:
        for fam in _guess_family(designation):
            urls.append(f'https://www.skf.com/{lang}/products/rolling-bearings/{fam}/productid-{safe}')
    return urls


def parse_product_page_html(html: str) -> Dict[str, Any]:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.title.get_text() if soup.title else ''
    # Bild ermitteln
    img = None
    og = soup.find('meta', attrs={'property': 'og:image'})
    if og and og.get('content'):
        img = og['content']
    if not img:
        imgtag = soup.select_one('img[src]')
        if imgtag:
            img = imgtag.get('src')
            if img and img.startswith('//'):
                img = 'https:' + img

    # Produktbereich lokalisieren
    host = soup.select_one('cc-product-detail-page') or soup
    content = host.select_one('.content-area.col-lg-5') or host

    # Übersichtstexte/Bullets
    overview_text = ''
    overview_bullets: List[str] = []
    overview_panel = None
    for h in content.find_all(['h2', 'h3']):
        t = (h.get_text(' ', strip=True) or '').lower()
        if 'übersicht' in t or 'overview' in t:
            overview_panel = h.parent
            break
    if overview_panel:
        ps = [p.get_text(' ', strip=True) for p in overview_panel.find_all('p')]
        ps = [p for p in ps if len(p) > 40]
        overview_text = '\n'.join(ps[:3])
        overview_bullets = [li.get_text(' ', strip=True) for li in overview_panel.find_all('li')]
    if not overview_bullets:
        overview_bullets = [li.get_text(' ', strip=True) for li in content.find_all('li')]
    if not overview_text:
        blocks = [el.get_text(' ', strip=True) for el in content.select('p, span')]
        blocks = [t for t in blocks if t and len(t) > 40]
        if blocks:
            overview_text = '\n'.join(blocks[:3])
    NAV_STOP = {
        'produkte', 'services', 'info', 'kontakt',
        'international – standort auswählen', 'international - standort auswählen'
    }
    filtered_bullets: List[str] = []
    seen = set()
    for b in overview_bullets:
        s = (b or '').strip()
        if not s:
            continue
        if s.lower() in NAV_STOP:
            continue
        if len(s) < 12:
            continue
        if s in seen:
            continue
        seen.add(s)
        filtered_bullets.append(s)
    overview_bullets = filtered_bullets[:10]

    # Tabellenwerte
    def row_vals(label: str) -> Optional[List[str]]:
        for tr in soup.select('table tr'):
            cells = [c.get_text(' ', strip=True) for c in tr.find_all(['th', 'td'])]
            if len(cells) >= 2 and label.lower() in (cells[0] or '').lower():
                return cells
        return None

    def choose_value(cells: List[str]) -> Optional[str]:
        if not cells or len(cells) < 2:
            return None
        candidates = list(reversed(cells[1:]))
        for v in candidates:
            t = (v or '').lower()
            if re.search(r"\d", t) and (re.search(r"mm|kn|r/min|u/min|µm|μm", t) or re.search(r"\d", t)):
                return v
        for v in candidates:
            if v:
                return v
        return None

    def to_float(num: Optional[str]) -> Optional[float]:
        if num is None:
            return None
        s = num.replace('\xa0', ' ')
        m = re.search(r"[-+]?\d{1,3}(?:[\.,]\d{3})*(?:[\.,]\d+)?|[-+]?\d+(?:[\.,]\d+)?", s)
        if not m:
            return None
        n = m.group(0)
        if ',' in n and '.' in n:
            if n.rfind(',') > n.rfind('.'):
                n = n.replace('.', '').replace(',', '.')
            else:
                n = n.replace(',', '')
        elif ',' in n:
            n = n.replace('.', '').replace(',', '.')
        try:
            return float(n)
        except Exception:
            return None

    rv = row_vals('Bohrungsdurchmesser'); d_txt = choose_value(rv) if rv else None
    rv = row_vals('Außendurchmesser'); D_txt = choose_value(rv) if rv else None
    rv = row_vals('Breite'); B_txt = choose_value(rv) if rv else None
    dims = {'d_mm': to_float(d_txt), 'D_mm': to_float(D_txt), 'B_mm': to_float(B_txt)}
    rv = row_vals('Dynamische Tragzahl') or row_vals('Basic dynamic load rating'); C_txt = choose_value(rv) if rv else None
    rv = row_vals('Statische Tragzahl') or row_vals('Basic static load rating'); C0_txt = choose_value(rv) if rv else None
    ratings = {'C_kN': to_float(C_txt), 'C0_kN': to_float(C0_txt)}
    rv = row_vals('Grenzdrehzahl') or row_vals('Limiting speed'); lim_txt = choose_value(rv) if rv else None
    lim = to_float(lim_txt)
    if lim is not None and lim < 1000:
        lim *= 1000
    speeds = {'limiting_rpm': lim}

    tech_table: Dict[str, str] = {}
    for tr in soup.select('table tr'):
        cells = [c.get_text(' ', strip=True) for c in tr.find_all(['th', 'td'])]
        if len(cells) >= 2:
            k = cells[0]
            v = choose_value(cells)
            if k and v:
                tech_table[k] = v

    return {
        'title': title,
        'image_url': img,
        'overview': {
            'long_text': overview_text,
            'bullets': overview_bullets,
        },
        'dimensions': dims,
        'ratings': ratings,
        'speeds': speeds,
        'technical_table': tech_table,
    }


def fetch_first_ok(session: requests.Session, urls: List[str]) -> Optional[requests.Response]:
    for url in urls:
        try:
            r = session.get(url, timeout=20)
            if r.status_code == 200 and 'productid-' in r.url:
                return r
        except Exception:
            continue
    return None


def main():
    ap = argparse.ArgumentParser(description='SKF Produktseite via HTTP laden und in central-cache Schema speichern (ohne MCP).')
    ap.add_argument('--query', required=True, help='Bezeichnung, z. B. 6200-2RSH')
    ap.add_argument('--outdir', default='central-cache/skf/api/products', help='Zielverzeichnis für JSON-Ausgabe')
    ap.add_argument('--langs', nargs='*', default=['de', 'at', 'group'], help='Sprach-/Pfadpräfixe, Reihenfolge als Fallback')
    args = ap.parse_args()

    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'de-DE,de;q=0.9,en;q=0.8',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    })

    urls = build_candidate_urls(args.query, args.langs)
    resp = fetch_first_ok(session, urls)
    if not resp:
        print(json.dumps({"error": "product page not found", "query": args.query}))
        raise SystemExit(2)

    data = parse_product_page_html(resp.text)
    data['url'] = resp.url
    data['query'] = args.query
    data['nav_origin'] = 'http'

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    out_path = outdir / f"{sanitize_filename(args.query)}.json"
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f'Saved: {out_path}')


if __name__ == '__main__':
    main()
