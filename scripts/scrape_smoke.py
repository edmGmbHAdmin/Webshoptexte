import asyncio
from playwright.async_api import async_playwright


async def main():
    url = "https://example.com/"
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        resp = await page.goto(url, timeout=30000)
        title = await page.title()
        print("status:", resp.status if resp else None)
        print("title:", title)
        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())

