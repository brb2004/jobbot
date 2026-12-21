import asyncio
import os

from app.ingest.sitecheck_ingest import SITES, Visit, normal_ua, verdict

SETTLE_SECONDS = 20


async def visit(browser, site: str, url: str) -> Visit:
    page = await browser.new_page(user_agent=normal_ua(browser.version))
    try:
        response = await page.goto(url, wait_until="domcontentloaded", timeout=45_000)
        await page.wait_for_timeout(SETTLE_SECONDS * 1000)
        headers = response.headers if response else {}
        status = response.status if response else None
        return Visit(site, url, status, await page.title(), await page.content(), headers.get("server", ""))
    except Exception as e:
        return Visit(site, url, None, "", "", error=type(e).__name__)
    finally:
        await page.close()


async def main() -> list[str]:
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        print(f"browser: Chromium {browser.version}, user agent: {normal_ua(browser.version)}")
        visits = [await visit(browser, site, url) for site, urls in SITES.items() for url in urls]
        await browser.close()
    return [f"| {v.site} | {v.url} | {' | '.join(verdict(v))} |" for v in visits]


if __name__ == "__main__":
    rows = asyncio.run(main())
    table = "\n".join(["| site | page | verdict | whose check |", "| --- | --- | --- | --- |", *rows])
    print(table)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(table + "\n")
