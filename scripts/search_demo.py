import asyncio
from playwright.async_api import async_playwright


async def accept_cookies(page):
    selectors = [
        '#onetrust-accept-btn-handler',
        'button:has-text("Alle akzeptieren")',
        'button:has-text("Accept all")',
        'button:has-text("Accept")',
        'button:has-text("Agree")',
        'button:has-text("OK")',
    ]
    for sel in selectors:
        try:
            btn = page.locator(sel)
            if await btn.count() > 0:
                await btn.first.click(timeout=2000)
                await page.wait_for_timeout(300)
                break
        except Exception:
            pass


async def search_on_site(url: str, query: str):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, wait_until='domcontentloaded', timeout=45000)
        await accept_cookies(page)
        # try common search selectors
        selectors = [
            'input[type="search"]',
            'input[name="q"]',
            'input[placeholder*="Search"]',
            'input[placeholder*="Suche"]',
            'input[aria-label*="Search" i]'
        ]
        for sel in selectors:
            try:
                if await page.locator(sel).count() > 0:
                    box = page.locator(sel).first
                    await box.click()
                    await box.fill(query)
                    await box.press('Enter')
                    break
            except Exception:
                continue
        await page.wait_for_timeout(2000)
        print('Search URL:', page.url)
        # click first result if available
        try:
            # heuristic: first link containing the query text
            link = page.locator(f'a:has-text("{query}")').first
            if await link.count() == 0:
                link = page.locator('a[href][role!=button]').first
            href = await link.get_attribute('href')
            print('First result href:', href)
        except Exception as e:
            print('No result link:', e)
        await browser.close()


if __name__ == '__main__':
    asyncio.run(search_on_site('https://www.skf.com', '6203-2RSH'))

