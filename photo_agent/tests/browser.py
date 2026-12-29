"""Optional Edge test on a local HTML report. No server and no network."""
import argparse
import json
from pathlib import Path
import tempfile

from playwright.sync_api import sync_playwright


def load_images(locator):
    # A closed evidence section can contain the only images on the page. Force
    # lazy loads for the test, then wait with a deadline and without string eval.
    count = locator.evaluate_all("""nodes=>new Promise(resolve=>{
        nodes.forEach(img=>img.loading='eager')
        const until=performance.now()+8000
        function check(){
            const pending=nodes.filter(img=>!img.complete||img.naturalWidth===0)
            if(!pending.length||performance.now()>=until)resolve(pending.length)
            else setTimeout(check,50)
        }
        check()
    })""")
    assert not count, f"{count} image(s) did not load"


def mark(page, shots, width):
    """Interact with a draft only. The downloaded file never changes the photo store."""
    # Use a building photo. Moving a road survey to a building must fail.
    buildings = page.locator("#photos .card").filter(has=page.locator(
        'button[data-object^="way/"],button[data-object^="relation/"]'))
    button = buildings.locator("button[data-edit]").first
    if not button.count():
        return
    button.click()
    load_images(page.locator("#sourceView"))
    page.locator("#targetQuery").fill("采矿楼")
    # The mining building and its two access routes must remain distinct.
    assert page.locator("#targetPick").input_value() == ""
    page.locator("#targetPick").select_option("way/218454589")
    page.locator("#sectionText").fill("北立面")
    page.locator("#pointName").fill("check01")
    for field, val in zip(("eastM", "northM", "heightM"), ("-200", "360", "3.5")):
        page.locator("#"+field).fill(val)
    page.locator("#testPoint").check()
    page.locator("#zoomIn").click()
    page.locator("#sourceView").click(position={"x": 130, "y": 82})
    page.locator("#putPoint").click()
    assert "check01" in page.locator("#pointList").inner_text()
    assert page.locator('.pin.check[data-pin="check01"]').count() == 1
    if shots:
        page.screenshot(path=shots / f"annotate{width}.png")
    assert page.locator("#annotator").evaluate("d=>d.scrollWidth<=d.clientWidth+1")
    page.locator("#saveDraft").click()
    assert page.locator("#annotator").is_hidden()
    with page.expect_download() as ev:
        page.locator("#exportNotes").click()
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "draft.json"
        ev.value.save_as(dest)
        export = json.loads(dest.read_bytes())
    item, = export["photos"]
    assert item["target"] == "way/218454589" and item["section"] == "北立面"
    assert not {"consent", "allow_api", "path", "lat"}.intersection(item)
    p = item["anchors"][-1]
    assert p["id"] == "check01" and p["check"] and p["xyz"] == [-200, 360, 3.5]
    assert all(0 < a < 1 for a in p["uv"])
    if shots:
        (shots / f"draft{width}.json").write_text(json.dumps(export), encoding="utf-8")


def check(path, shots):
    errors, blocked = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True)
        try:
            for width, height in ((1440, 920), (390, 844)):
                print(path, width, flush=True)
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
                    load_images(page.locator("#photos img"))
                    mark(page, shots, width)
                    if page.locator("#photos button[data-object]").count():
                        page.locator("#photos button[data-object]").first.click()
                        assert page.locator("#mapPage").is_visible()
                page.locator("button[data-page=history]").click()
                if page.locator("#historyPage img").count():
                    load_images(page.locator("#historyPage img"))
                    if shots:
                        page.screenshot(path=shots / f"review{width}.png")
                projected = page.locator("#historyPage details").filter(has_text="在照片上复核几何投影")
                if projected.count():
                    projected.first.locator("summary").click()
                    assert projected.first.locator("svg").count() >= 2
                    assert projected.first.locator("svg polygon").count() >= 4
                    if shots:
                        projected.first.screenshot(path=shots/f"projection{width}.png")
                sheets = page.locator("#historyPage .opening")
                if sheets.count():
                    sheets.first.locator("summary").click()
                    assert "原玻璃净开口" in sheets.first.inner_text()
                    if shots:
                        sheets.first.screenshot(path=shots/f"opening{width}.png")
                surveys = page.locator("#historyPage .survey")
                if surveys.count():
                    surveys.first.locator("summary").click()
                    assert surveys.first.locator("tbody tr").count() >= 4
                    assert surveys.first.locator(".survey-scroll").evaluate("d=>d.scrollWidth<=d.clientWidth+1")
                    assert "独立检查" in surveys.first.locator("tbody tr.reserved").first.inner_text()
                    if shots:
                        surveys.first.screenshot(path=shots/f"survey{width}.png")
                assert "基线" in page.locator("#historyPage").inner_text()
                assert page.evaluate("document.documentElement.scrollWidth") <= width+1
                page.close()
        finally:
            browser.close()
    assert not errors and not blocked, (errors, blocked)
    print(path, "desktop/mobile OK, 0 external requests", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("paths", nargs="+", type=Path)
    p.add_argument("--shots", type=Path)
    a = p.parse_args()
    for i, path in enumerate(a.paths):
        check(path, a.shots if not i else None)
