"""Open the four independent references without any network requests."""
from pathlib import Path
import argparse
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat

def check(folder):
    root=folder.resolve()
    errors=[];outside=[]
    save=root/'checks';save.mkdir(exist_ok=True)
    with sync_playwright()as p:
        browser=p.chromium.launch(channel='msedge',headless=True,
            args=['--allow-file-access-from-files','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
        try:
            page=browser.new_page(viewport={'width':1360,'height':900})
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.on('request',lambda r:outside.append(r.url)if r.url.startswith(('http:','https:'))else None)
            page.goto((root/'index.html').as_uri(),wait_until='load',timeout=120000)
            for key in ('YLCROSS','LNCAD','XDCAD','PHOTO'):
                page.select_option('#model',key)
                page.wait_for_function('key=>document.body.dataset.ready===key',arg=key,timeout=60000)
                page.wait_for_timeout(350)
                page.screenshot(path=str(save/(key+'.png')))
                with Image.open(save/(key+'.png'))as im:
                    assert ImageStat.Stat(im.crop((430,200,1250,850)).convert('L')).stddev[0]>2
            page.select_option('#room','55')
            page.wait_for_timeout(200)
            page.screenshot(path=str(save/'A222.png'))
            page.set_viewport_size({'width':393,'height':852})
            page.wait_for_function('document.documentElement.scrollWidth<=innerWidth',timeout=10000)
            page.screenshot(path=str(save/'phone.png'))
            assert not errors and not outside,(errors,outside)
            print('Four models, room selection and phone layout pass. No outside requests.')
        finally:browser.close()

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=Path('build/designs'))
    check(ap.parse_args().out)
