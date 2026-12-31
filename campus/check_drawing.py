"""Count actual WebGL submissions at the same 19 views, entirely on loopback."""
import argparse
import json
from pathlib import Path
from statistics import median

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

from check_viewer import preview_server
from layout import ROOT

VIEWS = ('p/TeachD1-10', 's/TeachD1-10', 's/TeachD1-18', 's/TeachA4-04', 's/TeachA3-14',
         's/TeachAisle', 's/TeachStair', 's/TeachCourt', 's/TeachAB', 's/TeachBC',
         's/TeachC2-08', 's/TeachEast', 's/TeachExit', 's/Zhizhi', 's/MineFront',
         's/Mine218', 's/PortalD', 's/Third', 's/Gate')

# Instrument only this test tab. Include instances, all material groups and
# the unindexed overview, and keep this separate from CPU walking timings.
COUNTER = """(() => {
  const gl=WebGL2RenderingContext.prototype;
  window.work={calls:0,tri:0};
  for(const key of ['drawElements','drawElementsInstanced','drawArrays','drawArraysInstanced']){
    const raw=gl[key],indexed=key.includes('Elements'),batch=key.endsWith('Instanced');
    gl[key]=function(...args){
      if(args[0]===this.TRIANGLES)window.work.tri+=args[indexed?1:2]*(batch?args.at(-1):1)/3;
      window.work.calls++;
      return raw.apply(this,args);
    };
  }
})();"""

MEASURE = """async()=>{
  const frame=()=>new Promise(r=>requestAnimationFrame(r));
  const rows=[];
  for(let i=0;i<6;i++){
    await frame();
    window.work={calls:0,tri:0};
    window.dispatchEvent(new Event('resize'));
    await frame();
    if(i>=2)rows.push(window.work);
  }
  return rows;
}"""


def capture(page, folder):
    rows = {}
    for key in VIEWS:
        page.evaluate("key=>location.hash=key", key)
        page.wait_for_function('key=>document.body.dataset.view===key && document.body.dataset.ready', arg=key)
        page.evaluate('window.quiet=performance.now()')
        page.wait_for_function("""()=>{
          if(+document.body.dataset.detailLoading)window.quiet=performance.now();
          return performance.now()-window.quiet>500;
        }""", polling=100)
        if page.locator('#detailStatus').count():
            assert '未加载' not in page.locator('#detailStatus').inner_text()
        samples = page.evaluate(MEASURE)
        counts = {k: int(median(s[k] for s in samples)) for k in ('calls','tri')}
        assert min(counts.values()) > 0, (key, counts)
        rows[key] = counts
        page.screenshot(path=str(folder/(key.replace('/', '-')+'.png')))
        print(key, counts, flush=True)
    (folder/'stats.json').write_text(json.dumps(rows, indent=2)+'\n', encoding='utf8')
    return rows


def compare(before, after, rows):
    baseline = json.loads((before/'stats.json').read_bytes())
    assert baseline.keys() == rows.keys()
    for field in ('tri','calls'):
        total = lambda values: sum(r[field] for r in values.values())
        old, new = total(baseline), total(rows)
        print(field, old, '->', new, f'{100*(1-new/old):.1f}% reduction')
    for key in rows:
        path = key.replace('/','-')+'.png'
        with Image.open(before/path) as a, Image.open(after/path) as b:
            assert a.size == b.size
            diff = ImageChops.difference(a.convert('RGB'), b.convert('RGB'))
            stats = ImageStat.Stat(diff)
            print(key, 'max channel delta', max(high for _,high in diff.getextrema()),
                  'mean abs delta', round(max(stats.mean), 5))


def run(web, folder, full, channel):
    folder.mkdir(parents=True, exist_ok=True)
    with preview_server(web) as origin, sync_playwright() as api:
        browser = api.chromium.launch(channel=channel, headless=True, chromium_sandbox=True,
                                      args=['--disable-background-networking','--no-default-browser-check'])
        try:
            context = browser.new_context(viewport={'width':1420, 'height':880}, device_scale_factor=1)
            context.route('**/*', lambda r:r.continue_() if r.request.url.startswith(origin) else r.abort())
            context.add_init_script(COUNTER)
            page = context.new_page()
            errors = []
            page.on('pageerror', lambda error:errors.append(str(error)[:200]))
            page.set_default_timeout(120000)
            page.goto(origin+('?full=1' if full else '')+'#'+VIEWS[0], wait_until='domcontentloaded')
            rows = capture(page, folder)
            assert not errors, errors
            return rows
        finally:
            browser.close()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--web', type=Path, default=ROOT/'docs')
    p.add_argument('--save', type=Path, required=True)
    p.add_argument('--compare', type=Path, help='Prior output for the same model and loading mode')
    p.add_argument('--full', action='store_true', help='Load the entire GLB, as in the offline file')
    p.add_argument('--channel', default='msedge')
    args = p.parse_args()
    values = run(args.web, args.save, args.full, args.channel)
    if args.compare:
        compare(args.compare, args.save, values)
