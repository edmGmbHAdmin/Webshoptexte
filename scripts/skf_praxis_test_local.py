import asyncio
import os
import json
from typing import List

from playwright.async_api import async_playwright

ARTICLES_DEFAULT = [
    '608-2RSH',
    '6203-2RSH',
    '6206-2RS1',
    '6012-2RS1',
    '6303-2RSH',
]


def product_url(designation: str, lang: str = 'de') -> str:
    safe = ''.join(ch if ch.isalnum() or ch in '._-' else '-' for ch in designation)
    return f'https://www.skf.com/{lang}/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-{safe}'


async def run(articles: List[str], out_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(locale='de-DE', viewport={'width': 1366, 'height': 900})
        page = await context.new_page()
        for des in articles:
            url = product_url(des)
            await page.goto(url, wait_until='networkidle', timeout=60000)
            # Cookies
            for sel in ['#cmpwelcomebtnyes','#onetrust-accept-btn-handler','button:has-text("Alle akzeptieren")','button:has-text("Akzeptieren")','button:has-text("Accept all")']:
                try:
                    if await page.locator(sel).count()>0:
                        await page.locator(sel).first.click(timeout=1500)
                        await page.wait_for_timeout(400)
                        break
                except Exception:
                    pass
            # Übersicht
            try:
                loc = page.locator('[role="tab"]')
                cnt = await loc.count()
                for i in range(cnt):
                    t = (await loc.nth(i).inner_text() or '').lower()
                    if 'übersicht' in t or 'overview' in t:
                        await loc.nth(i).click()
                        break
            except Exception:
                pass
            overview_png = os.path.join(out_dir, f'{des}_overview.png')
            await page.screenshot(path=overview_png, full_page=True)
            # Technische Daten
            try:
                loc = page.locator('[role="tab"]')
                cnt = await loc.count()
                for i in range(cnt):
                    t = (await loc.nth(i).inner_text() or '').lower()
                    if 'technische daten' in t or 'technical' in t:
                        await loc.nth(i).click()
                        break
            except Exception:
                pass
            technical_png = os.path.join(out_dir, f'{des}_technical.png')
            await page.screenshot(path=technical_png, full_page=True)

            # Einfache JSON (Titel + Tabelle)
            title = await page.title()
            table = {}
            trs = page.locator('table tr')
            try:
                rc = await trs.count()
                for i in range(rc):
                    row = trs.nth(i)
                    cells = row.locator('th,td')
                    c = await cells.count()
                    if c >= 2:
                        k = (await cells.nth(0).inner_text() or '').strip()
                        v = (await cells.nth(1).inner_text() or '').strip()
                        if k and v:
                            table[k] = v
            except Exception:
                pass
            data_path = os.path.join(out_dir, f'{des}.json')
            with open(data_path, 'w', encoding='utf-8') as f:
                json.dump({"url": url, "title": title, "table": table}, f, ensure_ascii=False, indent=2)
            results.append({"designation": des, "url": url, "overview_png": overview_png, "technical_png": technical_png, "json": data_path})
        await context.close(); await browser.close()
    index_path = os.path.join(out_dir, 'index.json')
    with open(index_path, 'w', encoding='utf-8') as f:
        json.dump({"results": results}, f, ensure_ascii=False, indent=2)
    print(f'Praxis-Test (lokal) abgeschlossen: {index_path}')


if __name__ == '__main__':
    asyncio.run(run(ARTICLES_DEFAULT, 'output/screenshots'))
