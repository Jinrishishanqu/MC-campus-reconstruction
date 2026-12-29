"""Optional Edge test on a local HTML report. No server and no network."""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


def check(path, shots):
    errors, blocked = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        try:
            for width, height in ((1440, 920), (390, 844)):
                page = browser.new_page(viewport=dict(width=width, height=height), offline=True)
                page.set_default_timeout(8000)
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("request", lambda req: blocked.append(req.url) if req.url.startswith("http") else None)
                page.goto(path.resolve().as_uri(), wait_until="load")
                page.locator("#list button").first.wait_for()
                assert page.locator("#list button").count() == 362
                if shots:
                    shots.mkdir(exist_ok=True, parents=True)
                    page.screenshot(path=shots / f"map{width}.png")
                page.locator("#search").fill("采矿楼")
                assert page.locator("#list button").count() == 1
                assert "T301" in page.locator("#inspect").inner_text()
                page.locator("#plus").click()
                page.locator("#minus").click()
                page.locator("#search").fill("")
                page.locator("#campus").select_option("LN")
                assert page.locator("#list button").count() == 107
                page.locator("#kind").select_option("terrain")
                page.locator("#list button").first.click()
                page.locator("#canvas").click()
                assert "地形" in page.locator("#inspect").inner_text()
                page.locator("button[data-page=photos]").click()
                page.locator("#state").select_option("unassigned")
                page.locator("#state").select_option("")
                if page.locator("#photos img").count():
                    page.locator("#photos img").first.evaluate("img=>img.decode()")
                    page.locator("#photos button[data-object]").first.click()
                    assert page.locator("#mapPage").is_visible()
                page.locator("button[data-page=history]").click()
                if page.locator("#historyPage img").count():
                    page.locator("#historyPage img").first.evaluate("img=>img.decode()")
                assert "基线" in page.locator("#historyPage").inner_text()
                assert page.evaluate("document.documentElement.scrollWidth") <= width+1
                page.close()
        finally:
            browser.close()
    assert not errors and not blocked, (errors, blocked)
    print(path, "desktop/mobile OK, 0 external requests")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("paths", nargs="+", type=Path)
    p.add_argument("--shots", type=Path)
    a = p.parse_args()
    for i, path in enumerate(a.paths):
        check(path, a.shots if not i else None)
