"""Exercise the single-file comparison without network or system clipboard access."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

from review import CAMERAS, CLOSEUPS, POINTS


def check(base, screenshots=None, channel='msedge'):
    if screenshots:
        screenshots.mkdir(parents=True, exist_ok=True)
    roads = json.loads((base/'验收.json').read_bytes())['roads']
    passed = [r for r in roads if r['risers'] == 0]
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=channel, headless=True, chromium_sandbox=True,
                                    args=['--disable-background-networking','--no-default-browser-check'])
        try:
            c = browser.new_context(offline=True, viewport={'width':1440,'height':950})
            c.add_init_script("""Object.defineProperty(navigator,'clipboard',{value:{
                writeText: async s=>{window.testCommand=s}
            }}); document.execCommand=()=>false;""")
            page = c.new_page()
            failures = []
            page.on('pageerror', lambda e: failures.append(str(e)))
            page.on('console', lambda e: failures.append(e.text) if e.type == 'error' else None)
            page.on('request', lambda q: failures.append(q.url[:100]) if q.url.startswith('http') else None)
            loc = page.locator
            page.set_default_timeout(9000)
            url = (base/'复原对照.html').resolve().as_uri()
            page.goto(url, timeout=60000)
            assert not failures, failures
            assert loc('#views button').count() == len(CAMERAS)
            assert loc('#details button').count() == len(CLOSEUPS)
            assert loc('#destinations .line').count() == len(POINTS)
            assert loc('#trails polyline').count() == 8

            def snapshot(name, full=False):
                if screenshots:
                    page.screenshot(path=str(screenshots/(name+'.png')), full_page=full)

            def fit():
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), page.viewport_size

            def select(key):
                loc('#views button[data-key="'+key+'"]').click()
                assert loc('#heading').text_content() == CAMERAS[key][0]
                assert page.url.endswith('#'+key)

            snapshot('desktop', True)
            box = loc('#range').bounding_box()
            page.mouse.move(box['x']+box['width']/2, box['y']+box['height']/2)
            page.mouse.down()
            page.mouse.move(box['x']+box['width']*.73, box['y']+box['height']/2, steps=4)
            page.mouse.up()
            assert 70 <= int(loc('#range').input_value()) <= 77
            assert page.evaluate("getComputedStyle(frame).getPropertyValue('--split')") == loc('#range').input_value()+'%'
            loc('#range').press('ArrowLeft')
            loc('#copy').click()
            assert page.evaluate('window.testCommand') == '/function csu:caikuang'
            for key in CAMERAS:
                select(key)
                loc('[data-mode="split"]').click()
                page.evaluate("Promise.all([...document.querySelectorAll('#frame img')].map(e=>e.decode()))")
                assert loc('#source').is_visible() and loc('#blocks').is_visible()
                loc('[data-mode="source"]').click()
                assert loc('#source').is_visible() and not loc('#blocks').is_visible()
                loc('[data-mode="blocks"]').click()
                assert not loc('#source').is_visible() and loc('#blocks').is_visible()
                eye = loc('[data-mode="player"]')
                assert eye.is_disabled() == (key in ('MineLab','MineRoof'))
                if eye.is_enabled():
                    eye.click()
                    page.evaluate("document.querySelector('#blocks').decode()")
                    assert loc('#frame').evaluate("el=>el.classList.contains('eye')")
                assert loc('#copy').is_visible() == (key!='MineRoof')
            loc('#next').click()
            assert page.url.endswith('#MineFront')
            loc('#prev').click()
            assert page.url.endswith('#PeachLounge')
            loc('[data-mode="split"]').click()
            loc('.pin[data-key="Mine223"] text').click()
            assert page.url.endswith('#Mine223')
            loc('#copy').click()
            assert page.evaluate('window.testCommand') == '/function csu:caikuang_223'
            for floor in ('1','2','0'):
                loc('[data-floor="'+floor+'"]').click()
                assert loc('#trails .dim').count() == {'1':3,'2':5,'0':0}[floor]
                assert loc('#sections g[display="inline"]').count() == int(floor!='0')
            loc('#enlarge').click()
            assert loc('#planModal').is_visible() and '76' in loc('#cutstatus').text_content()
            assert loc('#doorSteps circle[display="inline"]').count() == 2
            assert not loc('.pin[data-key="MineEntry"]').is_visible()
            assert not loc('.pin[data-key="MineLab"]').is_visible()
            snapshot('second')
            loc('[data-floor="1"]').click()
            assert '68' in loc('#cutstatus').text_content()
            assert loc('#doorSteps circle[display="inline"]').count() == 1
            assert loc('.pin[data-key="MineEntry"]').is_visible()
            assert not loc('.pin[data-key="Mine223"]').is_visible()
            snapshot('first')
            loc('#enlarge').click()
            loc('#maphome #plan').wait_for()
            loc('[data-floor="0"]').click()
            for b in loc('#details button').all():
                b.click()
                assert loc('#zoom').is_visible()
                page.evaluate("document.querySelector('#large').decode()")
                page.keyboard.press('Escape')
            loc('#roads summary').click()
            assert loc('#body tr').count() == len(roads)-len(passed)
            loc('#status').select_option('pass')
            assert loc('#body tr').count() == len(passed)
            loc('#campus').select_option('校区间')
            assert loc('#body tr').count() == sum(r['campus']=='校区间' for r in passed)
            loc('#status').select_option('')
            loc('#campus').select_option('')
            assert loc('#body tr').count() == len(roads)
            loc('#status').select_option('review')
            loc('#rooms summary').click()
            assert loc('#issues .line').count() == 5
            loc('#travel summary').click()
            loc('#destinations button').first.click()
            assert page.evaluate('window.testCommand') == '/function csu:xiaoxiang'
            page.evaluate("()=>{navigator.clipboard.writeText=async()=>{throw new Error('offline')}}")
            loc('#destinations button').first.click()
            assert page.evaluate("getSelection().toString()") == '/function csu:xiaoxiang'
            select('MineFront')
            for w in (1280, 980, 768, 390, 340, 320):
                page.set_viewport_size({'width':w,'height':850})
                page.evaluate("scrollTo(0,0)")
                fit()
                if w in (390,1280):
                    snapshot('layout-'+str(w), True)
                select('MineCourt')
                fit()
                select('MineFront')
            page.goto(url+'#Mine218')
            page.reload()
            assert loc('#heading').text_content() == CAMERAS['Mine218'][0]
            loc('#enlarge').click()
            assert loc('#planbox').evaluate("el=>el.scrollWidth>el.clientWidth && el.scrollLeft>0")
            snapshot('mobile-plan')
            loc('#planModal .pin[data-key="Mine223"] text').click()
            assert page.url.endswith('#Mine223')
            loc('#maphome #plan').wait_for()
            loc('a[href="#travel"]').click()
            assert loc('#travel').evaluate("el=>el.open")
            assert not failures, failures
            print('Offline review OK:',len(CAMERAS),'pairs,',len(CLOSEUPS),'details,',len(POINTS),
                  'commands, route and floor controls, layout 320-1440 px.')
        finally:
            browser.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('release', type=Path)
    ap.add_argument('--screenshots', type=Path)
    ap.add_argument('--channel', default='msedge')
    args = ap.parse_args()
    check(args.release, args.screenshots, args.channel)
