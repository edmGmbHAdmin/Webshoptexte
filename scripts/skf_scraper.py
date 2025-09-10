import asyncio
import re
import sys
from typing import Any, Dict, List, Optional

from bs4 import BeautifulSoup
from playwright.async_api import async_playwright, Page


SKF_ACCEPT_BTN = '#onetrust-accept-btn-handler'


async def accept_cookies(page: Page) -> None:
    selectors = [
        SKF_ACCEPT_BTN,
        'button:has-text("Alle akzeptieren")',
        'button:has-text("Accept all")',
        'button:has-text("Akzeptieren")',
        'button:has-text("Zustimmen")',
    ]
    for sel in selectors:
        try:
            loc = page.locator(sel)
            if await loc.count() > 0:
                await loc.first.click(timeout=2000)
                await page.wait_for_timeout(400)
                break
        except Exception:
            continue


async def robust_goto(page: Page, url: str, timeout_ms: int = 60000) -> None:
    for wait in ('domcontentloaded', 'load', 'networkidle'):
        try:
            await page.goto(url, wait_until=wait, timeout=timeout_ms)
            return
        except Exception:
            continue
    # Final attempt default
    await page.goto(url, timeout=timeout_ms)


def extract_overview_text(html: str) -> str:
    soup = BeautifulSoup(html, 'html.parser')
    # Try structured sections first
    for sel in [
        'section:has(h2:-soup-contains("Overview")), section:has(h2:-soup-contains("Übersicht"))',
        'section:has(h3:-soup-contains("Overview")), section:has(h3:-soup-contains("Übersicht"))',
    ]:
        try:
            sec = soup.select_one(sel)  # type: ignore[arg-type]
            if sec:
                txt = sec.get_text('\n', strip=True)
                if txt:
                    return txt
        except Exception:
            pass
    # Fallback: first substantial paragraph after the main title
    title = soup.find(['h1', 'h2'])
    if title:
        # look forward for paragraphs
        nxt = title.find_next()
        collected: List[str] = []
        hops = 0
        while nxt and hops < 50 and len('\n'.join(collected)) < 1200:
            if nxt.name in ('p', 'li'):
                t = nxt.get_text(' ', strip=True)
                if t and len(t) > 40:
                    collected.append(t)
            nxt = nxt.find_next()
            hops += 1
        if collected:
            return '\n'.join(collected)
    # Global fallback
    body = soup.get_text('\n', strip=True)
    # trim to a reasonable chunk
    return '\n'.join(body.split('\n')[:30])


def extract_technical_table(html: str) -> List[List[str]]:
    soup = BeautifulSoup(html, 'html.parser')
    table = soup.find('table')
    rows_out: List[List[str]] = []
    if table:
        for tr in table.find_all('tr'):
            cells = [c.get_text(' ', strip=True) for c in tr.find_all(['th', 'td'])]
            if cells:
                rows_out.append(cells)
    return rows_out


async def scrape_skf(url: str) -> Dict[str, Any]:
    async with async_playwright() as p:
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
        await robust_goto(page, url, timeout_ms=70000)
        await accept_cookies(page)
        await page.wait_for_timeout(1500)
        # If tabs exist, try clicking the ones we care about to render content
        for tab_text in ('Übersicht', 'Overview', 'Technische Daten', 'Technical specification'):
            try:
                loc = page.locator(f'[role="tab"]:has-text("{tab_text}")')
                if await loc.count() > 0:
                    await loc.first.click(timeout=2000)
                    await page.wait_for_timeout(600)
            except Exception:
                pass

        html = await page.content()
        title = (await page.title()) or ''
        overview = extract_overview_text(html)
        tech_rows = extract_technical_table(html)

        # Extract prominent numeric specs (labels vary but SKF uses English labels reliably)
        def grab(label: str) -> Optional[str]:
            return None
        try:
            # Use DOM to get closest container text for labels (English and German)
            async def near_text_any(labels) -> Optional[str]:
                for label in labels:
                    try:
                        l = page.locator(f'text={label}')
                        if await l.count() == 0:
                            continue
                        txt = await l.first.evaluate('(e)=>e.closest("tr,li,div,section")?.innerText')
                        if txt:
                            return txt
                    except Exception:
                        continue
                return None
            basic_dyn = await near_text_any([
                'Basic dynamic load rating',
                'Dynamische Tragzahl',
                'Dynamische Tragzahl (C)',
                'Dynamische Tragzahl, C',
            ])
            basic_stat = await near_text_any([
                'Basic static load rating',
                'Statische Tragzahl',
                'Statische Tragzahl (C0)',
                'Statische Tragzahl, C0',
                'Statische Tragzahl (C₀)',
            ])
            limiting = await near_text_any([
                'Limiting speed',
                'Grenzdrehzahl',
            ])
        except Exception:
            basic_dyn = basic_stat = limiting = None

        await context.close(); await browser.close()

    return {
        'url': url,
        'title': title,
        'overview': overview,
        'technical_table': tech_rows,
        'labels': {
            'basic_dynamic_load_rating': basic_dyn,
            'basic_static_load_rating': basic_stat,
            'limiting_speed': limiting,
        },
    }


async def main() -> None:
    url = sys.argv[1] if len(sys.argv) > 1 else ''
    if not url:
        print('Usage: python scripts/skf_scraper.py <url>', file=sys.stderr)
        sys.exit(1)
    # Fallback to group URL if page struggles
    try:
        data = await scrape_skf(url)
    except Exception:
        m = re.search(r"productid-([A-Za-z0-9_.-]+)", url)
        if not m:
            raise
        pid = m.group(1)
        alt = f'https://www.skf.com/group/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-{pid}'
        data = await scrape_skf(alt)
    import json
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    asyncio.run(main())
