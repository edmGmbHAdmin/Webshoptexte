import argparse
import json
import re
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup

try:
    from scripts.mcp_client import MCPClient
except Exception:
    from mcp_client import MCPClient  # type: ignore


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


def parse_num(s: Optional[str]) -> Optional[float]:
    if not s:
        return None
    s = s.replace('\xa0',' ')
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


def choose_value(cells: List[str]) -> Optional[str]:
    if not cells or len(cells) < 2:
        return None
    for v in list(reversed(cells[1:])):
        t = (v or '').lower()
        if re.search(r"\d", t) and (re.search(r"mm|kn|r/min|u/min|µm|μm", t) or re.search(r"\d", t)):
            return v
    for v in list(reversed(cells[1:])):
        if v:
            return v
    return None


def scrape(url: str, designation: str, mcp: MCPClient) -> Dict[str, Any]:
    mcp.navigate(url, 'networkidle', 60000)
    accept_cookies(mcp)
    try:
        mcp.evaluate("(function(){const els=[...document.querySelectorAll('[role=\\"tab\\"]')];const e=els.find(x=>/übersicht|overview/i.test(x.innerText||'')); if(e){e.click(); return true;} return false;})()")
    except Exception:
        pass

    long_js = (
        "(function(){"
        "const box = document.querySelector('cc-product-detail-page .content-area.col-lg-5');"
        "if(!box){ return null; }"
        "const ps = Array.from(box.querySelectorAll('p'))"
        ".map(e=> (e.innerText||'').trim())"
        ".filter(t=> t && t.length>40)"
        ".slice(0,6);"
        "const lis = Array.from(box.querySelectorAll('li'))"
        ".map(e=> (e.innerText||'').trim())"
        ".filter(t=> t && t.length>15)"
        ".slice(0,10);"
        "return { paragraphs: ps, bullets: lis };"
        "})()"
    )
    img_js = (
        "(function(){"
        "const bad = /skf-logo|favicon|icon-96|apple-touch/i;"
        "function good(u){ return u && !bad.test(u); }"
        "const host = document.querySelector('cc-product-detail-page app-image-slider, app-image-slider');"
        "if(host && host.shadowRoot){"
        "  const img = host.shadowRoot.querySelector('img[src]');"
        "  if(img && good(img.src)) return img.src;"
        "}"
        "const img2 = document.querySelector('cc-product-detail-page app-image-slider img[src], app-image-slider img[src]');"
        "if(img2 && good(img2.src)) return img2.src;"
        "const og = document.querySelector('meta[property=\\\"og:image\\\"]');"
        "if(og && good(og.content)) return og.content;"
        "const any = document.querySelector('img[src]');"
        "if(any && good(any.src)) return any.src;"
        "return null;"
        "})()"
    )
    try:
        extra_long = mcp.evaluate(long_js)
    except Exception:
        extra_long = None
    try:
        extra_img = mcp.evaluate(img_js)
    except Exception:
        extra_img = None

    html = mcp.get_outer_html()
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.title.get_text() if soup.title else ''
    table = {}
    dims = {}
    ratings = {}
    speeds = {}
    for tr in soup.select('table tr'):
        cells = [c.get_text(' ', strip=True) for c in tr.find_all(['th','td'])]
        if len(cells) >= 2:
            key = cells[0]
            val = choose_value(cells)
            if key and val:
                table[key] = val
    def get_row(label: str) -> Optional[str]:
        for tr in soup.select('table tr'):
            cells = [c.get_text(' ', strip=True) for c in tr.find_all(['th','td'])]
            if len(cells) >= 2 and label.lower() in (cells[0] or '').lower():
                return choose_value(cells)
        return None
    dims['d_mm'] = parse_num(get_row('Bohrungsdurchmesser'))
    dims['D_mm'] = parse_num(get_row('Außendurchmesser'))
    dims['B_mm'] = parse_num(get_row('Breite'))
    ratings['C_kN'] = parse_num(get_row('Dynamische Tragzahl') or get_row('Basic dynamic load rating'))
    ratings['C0_kN'] = parse_num(get_row('Statische Tragzahl') or get_row('Basic static load rating'))
    lim = parse_num(get_row('Grenzdrehzahl') or get_row('Limiting speed'))
    if lim is not None and lim < 1000:
        lim *= 1000
    speeds['limiting_rpm'] = lim

    img_url = extra_img
    if not img_url:
        og = soup.find('meta', attrs={'property': 'og:image'})
        if og and og.get('content'):
            img_url = og['content']

    overview = {
        'long_text': '\n'.join(extra_long['paragraphs']) if isinstance(extra_long, dict) and extra_long.get('paragraphs') else '',
        'bullets': extra_long.get('bullets') if isinstance(extra_long, dict) else []
    }

    return {
        'title': title,
        'url': url,
        'image_url': img_url,
        'overview': overview,
        'dimensions': dims,
        'ratings': ratings,
        'speeds': speeds,
        'technical_table': table,
        'query': designation,
    }


def main():
    ap = argparse.ArgumentParser(description='Scrape einzelne SKF Produktseite mit gezieltem Langtext/Bild/Tabellen-Extrakt.')
    ap.add_argument('--url', required=True)
    ap.add_argument('--designation', required=True)
    ap.add_argument('--mcp-url', default='http://localhost:3000')
    ap.add_argument('--out', required=True)
    args = ap.parse_args()

    mcp = MCPClient(args.mcp_url)
    try:
        mcp.set_headers({'Accept-Language': 'de-DE,de;q=0.9', 'DNT':'1'})
    except Exception:
        pass

    data = scrape(args.url, args.designation, mcp)
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f'Gespeichert: {args.out}')


if __name__ == '__main__':
    main()

