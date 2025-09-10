import argparse
import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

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


def try_search(mcp: MCPClient, base_url: str, query: str) -> Optional[str]:
    mcp.navigate(base_url, 'networkidle', 60000)
    accept_cookies(mcp)
    # Versuche Suche zu öffnen/finden
    # 1) Direktes Suchfeld
    for sel in [
        'input[type="search"]',
        'input[aria-label*="Such" i]',
        'input[placeholder*="Such" i]',
        'input[name="q"]',
    ]:
        try:
            mcp.click(sel, 2000)
            mcp.evaluate(f"document.querySelector('{sel}').value = ''")
            mcp.evaluate(f"document.querySelector('{sel}').focus()")
            # tippen per evaluate (Ersatz für type):
            for ch in query:
                mcp.evaluate(f"document.querySelector('{sel}').value += {json.dumps(ch)}")
            # Enter simulieren
            mcp.evaluate(f"document.querySelector('{sel}').form && document.querySelector('{sel}').form.submit()")
            break
        except Exception:
            continue

    # Falls noch auf Startseite, ggf. Such-Toggle klicken
    html = mcp.get_outer_html()
    if base_url.strip('/') in (mcp.navigate.__self__.base_url if hasattr(mcp.navigate.__self__, 'base_url') else ''):
        for bsel in [
            'button[aria-label*="Such" i]',
            'button:has-text("Suche")',
            'button:has-text("Search")',
        ]:
            try:
                mcp.click(bsel, 1500)
                break
            except Exception:
                pass

    # Warte kurz und suche Link, der Query enthält
    try:
        # versuche einen Link, der die gesuchte Bezeichnung enthält
        link_script = (
            "(function(q){q=q.toLowerCase();"
            "const as=Array.from(document.querySelectorAll('a[href]'));"
            "const hit=as.find(a=>a.innerText && a.innerText.toLowerCase().includes(q) || (a.getAttribute('href')||'').toLowerCase().includes(q));"
            "return hit? hit.getAttribute('href'): null;})(" + json.dumps(query) + ")"
        )
        href = mcp.evaluate(link_script)
        if href:
            if href.startswith('/'):
                href = 'https://www.skf.com' + href
            return href
    except Exception:
        pass

    # Fallback: explizite Suchseite aufrufen und dort Link suchen
    try:
        search_url = base_url.rstrip('/') + '/search?q=' + re.sub(r"\s+", "+", query)
        mcp.navigate(search_url, 'networkidle', 60000)
        accept_cookies(mcp)
        link_script = (
            "(function(q){q=q.toLowerCase();"
            "const as=Array.from(document.querySelectorAll('a[href]'));"
            "const hit=as.find(a=> (a.getAttribute('href')||'').toLowerCase().includes('productid-') && ((a.innerText||'').toLowerCase().includes(q) || (a.getAttribute('href')||'').toLowerCase().includes(q)));"
            "return hit? hit.getAttribute('href'): null;})(" + json.dumps(query) + ")"
        )
        href = mcp.evaluate(link_script)
        if href and href.startswith('/'):
            href = 'https://www.skf.com' + href
        return href
    except Exception:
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


def is_product_page(mcp: MCPClient, designation: str) -> bool:
    try:
        href = mcp.evaluate('location.href') or ''
        if '/productid-' not in str(href):
            return False
        title = mcp.evaluate('document.title') or ''
        htext = mcp.evaluate("(function(){const h=document.querySelector('h1,h2');return h?h.innerText:''})()") or ''
        def norm(s: str) -> str:
            return ''.join(ch for ch in s.lower() if ch.isalnum())
        nd = norm(designation)
        if nd and not (nd in norm(str(title)) or nd in norm(str(href)) or nd in norm(str(htext))):
            return False
        # Primäre Heuristik: cc-product-detail-page vorhanden ODER Tabellenzeilen vorhanden
        has_cc = False
        try:
            has_cc = bool(mcp.evaluate("!!document.querySelector('cc-product-detail-page')"))
        except Exception:
            has_cc = False
        if has_cc:
            return True
        # Fallback-Heuristik: technische Tabelle vorhanden
        try:
            has_rows = bool(mcp.evaluate("document.querySelectorAll('table tr').length > 5"))
        except Exception:
            has_rows = False
        return has_rows
    except Exception:
        return False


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


def navigate_to_product(mcp: MCPClient, designation: str, lang: str = 'de') -> Optional[str]:
    fams = _guess_family(designation)
    # Encode slashes so the designation stays within one path segment
    safe = quote(designation.strip(), safe='-_.')
    for fam in fams:
        url = f'https://www.skf.com/{lang}/products/rolling-bearings/{fam}/productid-{safe}'
        try:
            mcp.navigate(url, 'networkidle', 60000)
            accept_cookies(mcp)
        except Exception:
            continue
        if is_product_page(mcp, designation):
            return url
    try:
        search_url = 'https://www.skf.com/de/search-results?q=*&search_bar=Search%20Page&searcher=all&locale=de-de&language=de&site=404&tridion_target=live&tridion_version=3&language_preset=Deutsch&system=metric'
        mcp.navigate(search_url, 'networkidle', 60000)
        accept_cookies(mcp)
        js_fill = """
        (function(q){
          const host = document.querySelector('search-input');
          let ok=false;
          if (host && host.shadowRoot){
            const inp = host.shadowRoot.querySelector('input') || host.shadowRoot.querySelector('input[type=text]');
            const btn = host.shadowRoot.querySelector('button,skf-button,button[type=submit]');
            if (inp){ inp.value=''; inp.focus(); inp.value=q; inp.dispatchEvent(new Event('input',{bubbles:true})); ok=true; if(btn){btn.click();}}
          }
          if (!ok){
            const inp2 = document.querySelector('input[type=search], input[aria-label*="Such" i], input[placeholder*="Such" i]');
            if (inp2){ inp2.value=q; inp2.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true})); ok=true; }
          }
          return ok;
        })
        """ + f"({json.dumps(designation)})"
        mcp.evaluate(js_fill)
        try:
            mcp.wait_for('a[href*="productid-"]', timeout_ms=7000)
        except Exception:
            pass
        js_pick = """
        (function(q){
          // Normalize strings by removing non-alphanumerics for robust matching
          function norm(s){return (s||'').toLowerCase().replace(/[^a-z0-9]+/g,'');}
          const qn = norm(q);
          const links=[...document.querySelectorAll('a[href*=\"productid-\"]')];
          const hit=links.find(a=>{const h=norm(a.getAttribute('href')); const t=norm(a.innerText); return h.includes(qn) || t.includes(qn);});
          if(hit){ hit.click(); return hit.getAttribute('href'); }
          return null;
        })
        """ + f"({json.dumps(designation)})"
        href = mcp.evaluate(js_pick)
        if href and href.startswith('/'):
            href = 'https://www.skf.com' + href
        if href:
            try:
                mcp.wait_for('table tr', timeout_ms=8000)
            except Exception:
                pass
            if is_product_page(mcp, designation):
                return href
    except Exception:
        return None
    return None


def parse_product_page(html: str) -> Dict[str, Any]:
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.title.get_text() if soup.title else ''
    # Hauptbild: og:image oder erstes Produktbild im Content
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

    # Übersichtslangtext + Bullet-Liste (auf Produktbereich eingeschränkt)
    overview_text = ''
    overview_bullets: List[str] = []
    # Beschränke auf Produktbereich
    host = soup.select_one('cc-product-detail-page') or soup
    content = host.select_one('.content-area.col-lg-5') or host

    # Suche nach einem Block, der die Überschrift „Übersicht“ enthält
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
    # Fallback: Bullet-Points aus Produktbereich
    if not overview_bullets:
        overview_bullets = [li.get_text(' ', strip=True) for li in content.find_all('li')]

    # Fallback für Longtext aus Produktbereich, wenn noch leer
    if not overview_text:
        blocks = [el.get_text(' ', strip=True) for el in content.select('p, span')]
        blocks = [t for t in blocks if t and len(t) > 40]
        if blocks:
            overview_text = '\n'.join(blocks[:3])

    # Menü-/Navigationspunkte und Dubletten filtern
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
        # sehr kurze, eher labelartige Punkte verwerfen
        if len(s) < 12:
            continue
        if s in seen:
            continue
        seen.add(s)
        filtered_bullets.append(s)
    overview_bullets = filtered_bullets[:10]

    # Tabellenwerte für Übersicht/Technische Daten
    def row_vals(label: str) -> Optional[List[str]]:
        for tr in soup.select('tr'):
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

    rv = row_vals('Bohrungsdurchmesser'); d_txt = choose_value(rv) if rv else None
    rv = row_vals('Außendurchmesser'); D_txt = choose_value(rv) if rv else None
    rv = row_vals('Breite'); B_txt = choose_value(rv) if rv else None
    dims = {
        'd_mm': to_float(d_txt),
        'D_mm': to_float(D_txt),
        'B_mm': to_float(B_txt),
    }
    rv = row_vals('Dynamische Tragzahl') or row_vals('Basic dynamic load rating'); C_txt = choose_value(rv) if rv else None
    rv = row_vals('Statische Tragzahl') or row_vals('Basic static load rating'); C0_txt = choose_value(rv) if rv else None
    ratings = {
        'C_kN': to_float(C_txt),
        'C0_kN': to_float(C0_txt),
    }
    rv = row_vals('Grenzdrehzahl') or row_vals('Limiting speed'); lim_txt = choose_value(rv) if rv else None
    lim = to_float(lim_txt)
    if lim is not None and lim < 1000:
        lim *= 1000
    speeds = {'limiting_rpm': lim}

    # Sammele alle „Technische Daten“-Tabellen als Key-Value (rechteste sinnvolle Spalte)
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


def main():
    ap = argparse.ArgumentParser(description='SKF Produktsuche + Artikelseite scrapen (Übersicht, Technische Daten, Bildlink).')
    ap.add_argument('--query', required=True, help='Bezeichnung, z. B. 608-2RSH')
    ap.add_argument('--mcp-url', default=os.environ.get('MCP_URL', 'http://localhost:3000'))
    ap.add_argument('--lang', default='de', help='Sprachpfad (de|en)')
    ap.add_argument('--out', default=None, help='Pfad zum Speichern der JSON-Ergebnisse')
    args = ap.parse_args()

    mcp = MCPClient(args.mcp_url)
    # Best Practice: explizite Sprach-Header setzen
    try:
        mcp.set_headers({
            'Accept-Language': 'de-DE,de;q=0.9',
            'DNT': '1',
        })
    except Exception:
        pass
    href = navigate_to_product(mcp, args.query, lang=args.lang)
    origin = 'resolved' if href else 'not_found'
    if not href:
        print(json.dumps({"error":"product page not found","query":args.query}))
        raise SystemExit(2)
    # Übersicht aktivieren
    try:
        mcp.evaluate("(function(){const els=[...document.querySelectorAll('[role=\\\"tab\\\"]')];const e=els.find(x=>/übersicht|overview/i.test(x.innerText||'')); if(e){e.click(); return true;} return false;})()")
    except Exception:
        pass

    # Zusätzliche Extraktion (Langtext + Bild) vor dem statischen HTML-Parse
    long_js = (
        "(function(){"
        "const box = document.querySelector('cc-product-detail-page .content-area.col-lg-5');"
        "if(!box){ return null; }"
        "const texts = Array.from(box.querySelectorAll('p, span'))"
        ".map(e=> (e.innerText||'').trim())"
        ".filter(t=> t && t.length>40);"
        "const ps = texts.slice(0,6);"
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
    extra_long = None
    extra_img = None
    try:
        extra_long = mcp.evaluate(long_js)
    except Exception:
        extra_long = None
    try:
        extra_img = mcp.evaluate(img_js)
    except Exception:
        extra_img = None

    html = mcp.get_outer_html()
    data = parse_product_page(html)
    data['url'] = href
    data['query'] = args.query
    data['nav_origin'] = origin

    # Merge zusätzliche Langtexte/Bullets/Bild
    try:
        if isinstance(extra_long, dict):
            js_pars = extra_long.get('paragraphs') or []
            js_bul = extra_long.get('bullets') or []
            if js_pars and not (data.get('overview') or {}).get('long_text'):
                data.setdefault('overview', {})['long_text'] = '\n'.join(js_pars)
            if js_bul:
                exist = (data.get('overview') or {}).get('bullets') or []
                NAV_STOP = {
                    'produkte', 'services', 'info', 'kontakt',
                    'international – standort auswählen', 'international - standort auswählen'
                }
                clean_js: List[str] = []
                for t in js_bul:
                    s = (t or '').strip()
                    if not s:
                        continue
                    if s.lower() in NAV_STOP:
                        continue
                    if len(s) < 12:
                        continue
                    clean_js.append(s)

                merged: List[str] = []
                seen = set()
                for lst in (clean_js, exist):
                    for t in lst:
                        k = (t or '').strip()
                        if k and k not in seen:
                            seen.add(k)
                            merged.append(k)
                data.setdefault('overview', {})['bullets'] = merged[:10]
        if isinstance(extra_img, str):
            import re as _re
            bad = _re.compile(r'skf-logo|favicon|icon-96|apple-touch', _re.I)
            cur = data.get('image_url')
            if (not cur) or (isinstance(cur, str) and bad.search(cur)):
                data['image_url'] = extra_img
    except Exception:
        pass

    if args.out:
        with open(args.out, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f'Gespeichert: {args.out}')
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
