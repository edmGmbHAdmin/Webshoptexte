import asyncio
import json
import os
import re
import argparse
import csv
from typing import Dict, List, Optional, Tuple

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright, Page
try:
    from scripts.mcp_client import MCPClient
except Exception:
    # Fallback, wenn als Skript direkt ausgeführt
    from mcp_client import MCPClient  # type: ignore


HTML_DIR = os.path.join('output', 'html')
Cit_DIR = os.path.join(HTML_DIR, 'citations')


LABEL_SYNONYMS = {
    'dim_bore': [
        'bohrung', 'bore diameter', 'bore d', 'd=', 'd (mm)'
    ],
    'dim_od': [
        'außendurchmesser', 'outside diameter', 'outer diameter', 'd=', 'D (mm)'
    ],
    'dim_width': [
        'breite', 'width', 'B (mm)'
    ],
    'c_dynamic': [
        'dynamische tragzahl', 'basic dynamic load rating', 'dynamic load rating', 'c (kN)'
    ],
    'c0_static': [
        'statische tragzahl', 'basic static load rating', 'static load rating', 'c0 (kN)'
    ],
    'limiting_speed': [
        'grenzdrehzahl', 'limiting speed', 'max speed'
    ],
    'reference_speed': [
        'referenzdrehzahl', 'reference speed'
    ],
}


def parse_number(text: str) -> Optional[float]:
    if not text:
        return None
    t = text.strip()
    t = t.replace('\xa0', '')
    # Find a plausible number chunk: groups of 3 with separators plus optional decimals
    m = re.search(r"[-+]?\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?|[-+]?\d+(?:[.,]\d+)?", t)
    if not m:
        return None
    num = m.group(0)
    if ',' in num and '.' in num:
        # Decide which is decimal: assume the last separator is decimal
        if num.rfind(',') > num.rfind('.'):
            # ',' is decimal, '.' are thousands
            num = num.replace('.', '').replace(',', '.')
        else:
            # '.' is decimal, ',' are thousands
            num = num.replace(',', '')
    elif ',' in num:
        # Only comma present -> treat as decimal separator
        num = num.replace('.', '').replace(',', '.')
    else:
        # Only dot or plain digits -> dot is decimal
        num = num
    try:
        return float(num)
    except Exception:
        return None


def extract_claims_from_html(html_text: str) -> Dict[str, Optional[float]]:
    claims: Dict[str, Optional[float]] = {
        'dim_bore': None,
        'dim_od': None,
        'dim_width': None,
        'c_dynamic': None,
        'c0_static': None,
        'limiting_speed': None,
        'reference_speed': None,
    }
    soup = BeautifulSoup(html_text, 'html.parser')
    text = soup.get_text(' ', strip=True)

    # Dimensions pattern like d=17 mm × D=40 mm × B=12 mm
    md = re.search(r"d\s*=\s*(\d+[\.,]?\d*)\s*mm\s*[×x]\s*D\s*=\s*(\d+[\.,]?\d*)\s*mm\s*[×x]\s*B\s*=\s*(\d+[\.,]?\d*)\s*mm", text, re.I)
    if md:
        claims['dim_bore'] = parse_number(md.group(1))
        claims['dim_od'] = parse_number(md.group(2))
        claims['dim_width'] = parse_number(md.group(3))

    # Dynamic C
    m = re.search(r"Dynamische\s+Tragzahl\s*\(\s*C\s*\)\s*[:：]?\s*([\d\.,]+)\s*kN", text, re.I)
    if m:
        claims['c_dynamic'] = parse_number(m.group(1))
    # Static C0
    m = re.search(r"Statische\s+Tragzahl\s*\(\s*C\s*₀?0?\s*\)\s*[:：]?\s*([\d\.,]+)\s*kN", text, re.I)
    if m:
        claims['c0_static'] = parse_number(m.group(1))
    # Limiting speed
    m = re.search(r"Grenzdrehzahl\s*[:：]?\s*([\d\.,]+)\s*(?:U/min|rpm)", text, re.I)
    if m:
        claims['limiting_speed'] = parse_number(m.group(1))
    # Reference speed
    m = re.search(r"Referenzdrehzahl\s*[:：]?\s*([\d\.,]+)\s*(?:U/min|rpm)", text, re.I)
    if m:
        claims['reference_speed'] = parse_number(m.group(1))

    return claims


async def accept_cookies(page: Page) -> None:
    selectors = [
        '#onetrust-accept-btn-handler',
        'button:has-text("Alle akzeptieren")',
        'button:has-text("Akzept")',
        'button:has-text("Accept all")',
        'button:has-text("Accept")',
        'button:has-text("Agree")',
        'button:has-text("Zustimmen")',
        'button:has-text("OK")',
        '[data-testid*="cookie"] button',
        '[class*="cookie"] button',
        'role=button[name="Accept"]',
    ]
    for sel in selectors:
        try:
            btn = page.locator(sel)
            if await btn.count() > 0:
                # Click the first visible button
                await btn.first.click(timeout=2000)
                await page.wait_for_timeout(500)
                break
        except Exception:
            continue


def text_kv_pairs(soup: BeautifulSoup) -> Dict[str, str]:
    pairs: Dict[str, str] = {}
    # Parse table rows as key/value
    for tr in soup.select('table tr'):
        cells = [c.get_text(' ', strip=True) for c in tr.find_all(['th', 'td'])]
        if len(cells) >= 2:
            key = cells[0].lower()
            val = cells[1]
            pairs[key] = val
    # Definition lists
    for dl in soup.select('dl'):
        dts = dl.find_all('dt')
        dds = dl.find_all('dd')
        for dt, dd in zip(dts, dds):
            pairs[dt.get_text(' ', strip=True).lower()] = dd.get_text(' ', strip=True)
    return pairs


def extract_specs_from_page(html: str) -> Dict[str, Optional[float]]:
    soup = BeautifulSoup(html, 'html.parser')
    pairs = text_kv_pairs(soup)
    got: Dict[str, Optional[float]] = {k: None for k in LABEL_SYNONYMS.keys()}

    def match_first(keys: List[str]) -> Optional[str]:
        for k, v in pairs.items():
            for needle in keys:
                if needle in k:
                    return v
        # Also try scanning raw text lines as fallback
        full_text = soup.get_text('\n', strip=True).lower()
        for needle in keys:
            # Capture the first numeric following the needle on the same line
            m = re.search(rf"{re.escape(needle)}[^\n\r]*?(\d[\d\.,]*)", full_text)
            if m:
                return m.group(1)
        return None

    for field, synonyms in LABEL_SYNONYMS.items():
        raw = match_first(synonyms)
        if raw:
            got[field] = parse_number(raw)

    # Heuristics on raw text for tricky pages
    full = soup.get_text('\n', strip=True)
    full_lower = full.lower()
    if not got.get('c0_static') or got.get('c0_static') == 0.0:
        m = re.search(r"(?:statische|static)[^\n]*?(?:c\s*0|c0)[^\n]*?(\d[\d\.,]*)\s*k?n?", full_lower, re.I)
        if m:
            got['c0_static'] = parse_number(m.group(1))
    if not got.get('c_dynamic'):
        m = re.search(r"(?:dynamische|dynamic)[^\n]*?(?:c[^0]|\bc\b)[^\n]*?(\d[\d\.,]*)\s*k?n?", full_lower, re.I)
        if m:
            got['c_dynamic'] = parse_number(m.group(1))
    if not got.get('limiting_speed'):
        m = re.search(r"(?:grenzdrehzahl|limiting speed)[^\n]*?(\d[\d\.,]*)\s*(?:u/min|rpm|r/min)", full_lower, re.I)
        if m:
            got['limiting_speed'] = parse_number(m.group(1))

    return got


async def fetch_and_extract(url: str, page: Page) -> Dict[str, Optional[float]]:
    await page.goto(url, wait_until='networkidle', timeout=60000)
    await accept_cookies(page)
    # Give the page some time to render dynamic content
    await page.wait_for_timeout(1500)
    # Try to wait for likely spec containers
    for sel in ['table', 'dl', 'section', 'div']:
        try:
            await page.wait_for_selector(sel, timeout=3000)
            break
        except Exception:
            continue
    # Site-specific: SKF product pages expose labels we can target directly
    if 'skf.com' in url:
        got: Dict[str, Optional[float]] = {k: None for k in LABEL_SYNONYMS.keys()}
        async def grab(label: str) -> Optional[float]:
            try:
                loc = page.locator(f'text={label}')
                if await loc.count() == 0:
                    return None
                txt = await loc.first.evaluate('(e) => e.closest("tr,li,div,section")?.innerText')
                if not txt:
                    return None
                return parse_number(txt)
            except Exception:
                return None
        got['c0_static'] = await grab('Basic static load rating')
        got['c_dynamic'] = await grab('Basic dynamic load rating')
        # Speeds can appear as r/min; map to limiting_speed
        try:
            loc = page.locator('text=Limiting speed')
            if await loc.count() > 0:
                txt = await loc.first.evaluate('(e) => e.closest("tr,li,div,section")?.innerText')
                got['limiting_speed'] = parse_number(txt or '')
        except Exception:
            pass
        # Dimensions may be listed separately; keep generic extraction fallback too
        html = await page.content()
        generic = extract_specs_from_page(html)
        for k, v in generic.items():
            if got.get(k) is None and v is not None:
                got[k] = v
        return got

    # Site-specific: Schaeffler Medias (FAG/INA)
    if 'schaeffler' in url or 'medias' in url:
        got: Dict[str, Optional[float]] = {k: None for k in LABEL_SYNONYMS.keys()}
        async def near_text_any(labels: List[str]) -> Optional[float]:
            for label in labels:
                try:
                    l = page.locator(f'text={label}')
                    if await l.count() == 0:
                        continue
                    txt = await l.first.evaluate('(e)=>e.closest("tr,li,div,section,dl,dd,dt")?.innerText')
                    if txt:
                        val = parse_number(txt)
                        if val is not None:
                            return val
                except Exception:
                    continue
            return None
        got['c_dynamic'] = await near_text_any([
            'Dynamische Tragzahl', 'Dynamische Tragzahl (C)', 'Basic dynamic load rating', 'C (kN)'
        ])
        got['c0_static'] = await near_text_any([
            'Statische Tragzahl', 'Statische Tragzahl (C0)', 'Basic static load rating', 'C0 (kN)'
        ])
        got['limiting_speed'] = await near_text_any([
            'Grenzdrehzahl', 'Limiting speed'
        ])
        html = await page.content()
        generic = extract_specs_from_page(html)
        for k, v in generic.items():
            if got.get(k) is None and v is not None:
                got[k] = v
        return got

    html = await page.content()
    return extract_specs_from_page(html)


async def fetch_and_extract_via_mcp(url: str, mcp: MCPClient) -> Dict[str, Optional[float]]:
    mcp.navigate(url, wait_until='networkidle', timeout_ms=60000)
    # Accept cookies
    for sel in [
        '#onetrust-accept-btn-handler',
        'button:has-text("Alle akzeptieren")',
        'button:has-text("Accept all")',
        'button:has-text("Akzeptieren")',
        'button:has-text("Zustimmen")',
    ]:
        try:
            mcp.click(sel, timeout_ms=1500)
            break
        except Exception:
            pass
    try:
        mcp.wait_for('table', timeout_ms=3000)
    except Exception:
        pass

    # SKF-specific labels via JS evaluation near text
    got: Dict[str, Optional[float]] = {k: None for k in LABEL_SYNONYMS.keys()}

    def near_text_js(label: str) -> str:
        return (
            "(function(label){label=label.toLowerCase();"
            "const els=[...document.querySelectorAll('*')].filter(e=>e && e.innerText && e.innerText.toLowerCase().includes(label));"
            "for(const el of els){const row=el.closest('tr,li,div,section'); if(row){return row.innerText;}}"
            "return null;})(" + json.dumps(label) + ")"
        )

    if 'skf.com' in url:
        for label, key in [
            ('Basic dynamic load rating', 'c_dynamic'),
            ('Dynamische Tragzahl', 'c_dynamic'),
            ('Basic static load rating', 'c0_static'),
            ('Statische Tragzahl', 'c0_static'),
            ('Limiting speed', 'limiting_speed'),
            ('Grenzdrehzahl', 'limiting_speed'),
        ]:
            try:
                txt = mcp.evaluate(near_text_js(label)) or ''
                val = parse_number(str(txt)) if txt else None
                if val is not None and got.get(key) is None:
                    got[key] = val
            except Exception:
                pass
    # Generic extraction on full HTML
    html = mcp.get_outer_html()
    generic = extract_specs_from_page(html)
    for k, v in generic.items():
        if got.get(k) is None and v is not None:
            got[k] = v
    return got


def associated_citation_urls(basename: str) -> List[str]:
    cit_name = f"{basename}_citations.md"
    path = os.path.join(Cit_DIR, cit_name)
    urls: List[str] = []
    if not os.path.exists(path):
        return urls
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            m = re.search(r"\((https?://[^)]+)\)", line)
            if m:
                urls.append(m.group(1))
    # De-duplicate, keep order
    seen = set()
    uniq = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            uniq.append(u)
    return uniq


def compare_claims_to_specs(claims: Dict[str, Optional[float]], scraped: Dict[str, Optional[float]]) -> List[Tuple[str, Optional[float], Optional[float], str]]:
    results = []
    for k in claims.keys():
        cv = claims.get(k)
        sv = scraped.get(k)
        status = 'N/A'
        if cv is None and sv is None:
            status = 'no-data'
        elif cv is None and sv is not None:
            status = 'found-only-online'
        elif cv is not None and sv is None:
            status = 'claim-only'
        else:
            # numeric comparison with tolerance
            tol = 0.05  # 5% tolerance by default
            if k in ('limiting_speed', 'reference_speed'):
                tol = 0.10  # more tolerant for speeds seen across sources
            if cv == 0:
                status = 'mismatch'
            else:
                diff = abs(cv - sv) / max(cv, 1e-9)
                status = 'match' if diff <= tol else 'mismatch'
        results.append((k, cv, sv, status))
    return results


async def verify_one(html_path: str, page: Optional[Page], mcp: Optional[MCPClient]) -> Tuple[str, Dict[str, Optional[float]], Dict[str, Optional[float]], List[Tuple[str, Optional[float], Optional[float], str]], List[str]]:
    base = os.path.basename(html_path)
    basename = os.path.splitext(base)[0]
    with open(html_path, 'r', encoding='utf-8') as f:
        html_text = f.read()
    claims = extract_claims_from_html(html_text)
    urls = associated_citation_urls(basename)
    if not urls:
        print(f"[skip] {basename}: no citation URLs")
        return basename, claims, {k: None for k in claims}, [], []
    # Try each URL until we get at least some fields
    best_specs: Dict[str, Optional[float]] = {k: None for k in claims.keys()}
    used_urls: List[str] = []
    for url in urls:
        try:
            if mcp is not None:
                specs = await asyncio.get_event_loop().run_in_executor(None, fetch_and_extract_via_mcp, url, mcp)  # type: ignore[arg-type]
            else:
                specs = await fetch_and_extract(url, page)  # type: ignore[arg-type]
            # merge by preferring existing values and filling missing
            for k, v in specs.items():
                if v is not None and best_specs.get(k) is None:
                    best_specs[k] = v
                    if url not in used_urls:
                        used_urls.append(url)
        except Exception as e:
            print(f"[warn] {basename}: fetch failed {url}: {e}")
            continue
    results = compare_claims_to_specs(claims, best_specs)
    print(f"\n=== Verification: {basename} ===")
    for k, cv, sv, status in results:
        print(f" - {k}: claim={cv} online={sv} -> {status}")
    return basename, claims, best_specs, results, used_urls


async def main(sample_limit: int = 3, out_dir: Optional[str] = None, csv_path: Optional[str] = None, flt: Optional[str] = None, via_mcp: bool = False, mcp_url: Optional[str] = None) -> None:
    # choose a few HTML files with citations
    cits = [n for n in os.listdir(Cit_DIR) if n.endswith('_citations.md')]
    # map to corresponding html basenames present
    basenames = [n[:-len('_citations.md')] for n in cits]
    htmls = []
    for b in basenames:
        hp = os.path.join(HTML_DIR, f"{b}.html")
        if os.path.exists(hp):
            htmls.append(hp)
    htmls.sort()
    if flt is None:
        flt = os.environ.get('FILTER')
    if flt:
        htmls = [p for p in htmls if flt.lower() in os.path.basename(p).lower()]
    if sample_limit:
        htmls = htmls[:sample_limit]

    # Prepare outputs
    if out_dir is None:
        out_dir = os.path.join('output', 'verification')
    os.makedirs(out_dir, exist_ok=True)
    if csv_path is None:
        csv_path = os.path.join(out_dir, 'verification_summary.csv')

    mcp_client: Optional[MCPClient] = MCPClient(mcp_url) if via_mcp else None

    async with async_playwright() as p:
        if via_mcp:
            browser = None
            context = None
            page = None
        else:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=(
                    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) '
                    'Chrome/119.0.0.0 Safari/537.36'
                ),
                locale='de-DE',
                viewport={'width': 1366, 'height': 900},
            )
            page = await context.new_page()

        rows_csv: List[List[str]] = [['product', 'field', 'claim', 'online', 'status', 'sources']]
        for hp in htmls:
            basename, claims, scraped, results, used_urls = await verify_one(hp, page, mcp_client)
            # Persist per-product JSON
            prod_json_path = os.path.join(out_dir, f'{basename}.json')
            with open(prod_json_path, 'w', encoding='utf-8') as jf:
                json.dump({
                    'product': basename,
                    'claims': claims,
                    'scraped': scraped,
                    'results': [{
                        'field': k,
                        'claim': cv,
                        'online': sv,
                        'status': st,
                    } for (k, cv, sv, st) in results],
                    'sources': used_urls,
                }, jf, ensure_ascii=False, indent=2)
            srcs = ' '.join(used_urls)
            for k, cv, sv, st in results:
                rows_csv.append([
                    basename,
                    k,
                    '' if cv is None else str(cv),
                    '' if sv is None else str(sv),
                    st,
                    srcs,
                ])

        with open(csv_path, 'w', encoding='utf-8', newline='') as cf:
            writer = csv.writer(cf)
            writer.writerows(rows_csv)

        if not via_mcp:
            await context.close()
            await browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Verify product HTML specs against cited sources.')
    parser.add_argument('--limit', type=int, default=int(os.environ.get('SAMPLE_LIMIT', '3')), help='Max products to verify')
    parser.add_argument('--filter', type=str, default=os.environ.get('FILTER'), help='Substring filter for product basenames')
    parser.add_argument('--out-dir', type=str, default=None, help='Directory to store JSON/CSV reports')
    parser.add_argument('--csv', type=str, default=None, help='Path to write aggregate CSV')
    parser.add_argument('--via-mcp', action='store_true', help='Use MCP Playwright server at --mcp-url instead of local browser')
    parser.add_argument('--mcp-url', type=str, default=os.environ.get('MCP_URL', 'http://localhost:3000'), help='MCP server base URL')
    args = parser.parse_args()
    asyncio.run(main(sample_limit=args.limit, out_dir=args.out_dir, csv_path=args.csv, flt=args.filter, via_mcp=args.via_mcp, mcp_url=args.mcp_url))
