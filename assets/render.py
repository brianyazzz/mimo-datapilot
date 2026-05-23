import asyncio
from playwright.async_api import async_playwright

FILES = [("s1.html","01-hero.png"),("s2.html","02-cli-demo.png"),("s3.html","03-architecture.png"),("s4.html","04-token-usage.png"),("s5.html","05-validation.png")]

async def render():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for src, dst in FILES:
            page = await browser.new_page(viewport={"width":1400,"height":900})
            await page.goto(f"file:///root/mimo-datapilot/assets/{src}", wait_until="load")
            await page.wait_for_timeout(1500)
            await page.screenshot(path=f"/root/mimo-datapilot/assets/screenshots/{dst}", full_page=True)
            await page.close()
            print(f"✅ {dst}")
        await browser.close()

asyncio.run(render())
