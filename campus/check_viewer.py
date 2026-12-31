"""Exercise a file bundle or locally routed copy of Pages, without outside traffic."""
import argparse
import mimetypes
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
import shutil
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image,ImageChops,ImageStat
from playwright.sync_api import sync_playwright

from layout import OUT


@contextmanager
def preview_server(folder):
    """Stream on loopback. Sending a large GLB through Playwright's
    control pipe as one base64 reply can close the testing browser."""
    if folder is None:
        yield None
        return
    root=folder.resolve()

    class Asset(BaseHTTPRequestHandler):
        def log_message(self,*args):pass

        def do_GET(self):
            path=(root/(urlsplit(self.path).path.lstrip('/') or 'index.html')).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                self.send_error(404)
                return
            kind='text/javascript' if path.suffix=='.js' else mimetypes.guess_type(path)[0]
            self.send_response(200)
            self.send_header('Content-Type',kind or 'application/octet-stream')
            self.send_header('Content-Length',str(path.stat().st_size))
            self.end_headers()
            with path.open('rb') as src:shutil.copyfileobj(src,self.wfile)

    with ThreadingHTTPServer(('127.0.0.1',0),Asset) as server:
        thread=Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:yield 'http://127.0.0.1:'+str(server.server_port)+'/'
        finally:
            server.shutdown()
            thread.join()


def check_classrooms(page,view,shot,quick):
    """Verify floor selection, cutaway, interior eye, game link and walking."""
    loc=page.locator
    view('a/Teaching')
    loc('#classrooms').click()
    assert loc('#bayPins button').count()==19
    shot('hallPlan')
    loc('#bayPins [data-room="TeachD1-10"]').click()
    assert loc('#classPicker').input_value()=='TeachD1-10'
    assert '236' in loc('#classSize').inner_text()
    shot('hallSlice')
    if loc('#classGame').is_visible():
        loc('#classGame').click()
        assert page.evaluate('window.testRoomCommand')=='/tp @s 333.5 19 1249.5 124 2'
    loc('#classEye').click()
    assert page.url.endswith('#s/TeachD1-10')
    shot('hallRear')
    loc('#classWalk').click()
    assert loc('#spawn').input_value()=='TeachD1-10'
    assert loc('#pov').inner_text()=='第三人称'
    def pos():
        return list(map(float,loc('#roam').get_attribute('data-position').split(',')))
    x,y,z=pos()
    assert abs(y-1.715)<.025,(x,y,z)
    page.keyboard.down('w')
    try:
        page.wait_for_function('x=>Number(document.querySelector("#roam").dataset.position.split(",")[0])<x-1.45',arg=x)
    finally:
        page.keyboard.up('w')
    assert pos()[1]<y
    loc('#quit').click()
    assert page.url.endswith('#s/TeachD1-10')
    def progress():
        return loc('#walkProgress').evaluate('e=>e.value')
    def move(distance):
        start=progress()
        page.wait_for_function("""p=>document.querySelector('#walkProgress').value>p||
           document.querySelector('#walkingStatus').textContent==='前方受阻'""",arg=start+distance)
        assert progress()>start+distance,(start,progress(),pos(),loc('#walkingStatus').inner_text())
    loc('#fromGate').click()
    assert page.url.endswith('#g/TeachD1-10') and loc('#routeGuide').is_visible()
    loc('#tempo').click()
    move(.004)
    loc('#pauseTrip').click()
    assert loc('#pauseTrip').inner_text()=='继续'
    stops=loc('#walkLeg option').all_text_contents()
    def go(label):
        i=next(i for i,k in enumerate(stops) if label in k)
        page.select_option('#walkLeg',str(i))
        return i
    prev=go('A–B')
    if not quick:
        shot('guideAB')
        loc('#pauseTrip').click()
        move(.007)
        loc('#pauseTrip').click()
    loc('#nextLeg').click()
    assert loc('#walkLeg').input_value()==str(prev+1)
    go('从 3 层到 2 层')
    if not quick:shot('guideStair')
    go('弧廊')
    shot('guideArc')
    go('沿阶梯到后排')
    loc('#pauseTrip').click()
    page.wait_for_function("""()=>['已到达','前方受阻'].includes(document.querySelector('#walkingStatus').textContent)""")
    assert loc('#walkingStatus').inner_text()=='已到达'
    assert all(abs(a-b)<.025 for a,b in zip(pos(),[166.657,1.715,624.587]))
    shot('arrived')
    loc('#resumeFree').click()
    assert not loc('#routeGuide').is_visible() and loc('#walkBar').is_visible()
    loc('#quit').click()
    assert page.url.endswith('#s/TeachD1-10')
    loc('#classCut').click()
    loc('#classFloor').click()
    assert loc('#classPicker option').count()==20
    for k in ('TeachD1-18','TeachA3-07','TeachB6-09','TeachC2-08'):
        view('c/'+k)
        assert loc('#classPicker').input_value()==k
        if not quick or k in ('TeachC2-08','TeachD1-18'):shot(k+'Slice')
        loc('#classEye').click()
        if not quick or k=='TeachC2-08':shot(k+'Rear')
    page.fill('#search','A 座 3 层 开间 07')
    loc('#hits button').first.click()
    assert page.url.endswith('#c/TeachA3-07')
    loc('#classFloor').click()
    assert loc('#bayPins button').count()==19
    shot('regularPlan')
    page.set_viewport_size({'width':393,'height':852})
    view('c/TeachB6-04')
    assert loc('#classBar').is_visible()
    assert loc('#classBar').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
    shot('phoneSlice')
    loc('#classEye').click()
    assert page.url.endswith('#s/TeachB6-04')
    shot('phoneRear')
    view('g/Zhizhi')
    move(.002)
    loc('#pauseTrip').click()
    assert loc('#routeGuide').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
    page.select_option('#walkLeg',str(loc('#walkLeg option').count()-1))
    shot('phoneTrip')
    loc('#endTrip').click()
    page.set_viewport_size({'width':1430,'height':902})
    loc('#menu').click()
    view('a/Trio')
    assert loc('#classBar').is_hidden() and loc('#bayPins').is_hidden()


def check(folder,save,channel='msedge',web=None,quick=False,bays_only=False):
    save.mkdir(exist_ok=True,parents=True)
    with preview_server(web) as origin,sync_playwright() as api:
        browser=api.chromium.launch(channel=channel,headless=True,chromium_sandbox=True,
          args=['--disable-background-networking','--no-default-browser-check'])
        try:
            context=browser.new_context(offline=not web,viewport={'width':1430,'height':902},device_scale_factor=1)
            failures=[]
            external=[]
            if web:
                def offline(route):
                    if route.request.url.startswith(origin):route.continue_()
                    else:
                        external.append(urlsplit(route.request.url).hostname)
                        route.abort()
                context.route('**/*',offline)
            context.add_init_script("""Object.defineProperty(navigator,'clipboard',{value:{
                writeText:async text=>{window.testRoomCommand=text}
            }});""")
            page=context.new_page()
            page.set_default_timeout(90000)
            page.on('pageerror',lambda err:failures.append(str(err)[:350]))
            page.on('console',lambda msg:print('Console',msg.text[:340],flush=True)
                    if msg.type=='error' or 'WebGL' in msg.text and 'performance' not in msg.text else None)
            url=origin or (folder/'CSU.html').resolve().as_uri()
            page.goto(url,timeout=180000,wait_until='domcontentloaded')
            page.wait_for_function("()=>document.body.dataset.ready||!document.querySelector('#retry').hidden",
                                   timeout=180000)
            if not page.locator('#splash').is_hidden():raise ValueError(page.locator('#state').inner_text())
            def shot(label):
                page.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
                page.evaluate('window.__detailQuiet=performance.now()')
                page.wait_for_function("""()=>{
                    if(Number(document.body.dataset.detailLoading||0))window.__detailQuiet=performance.now();
                    return performance.now()-window.__detailQuiet>500;
                }""",polling=100,timeout=120000)
                if page.locator('#detailStatus').count():
                    assert '未加载' not in page.locator('#detailStatus').inner_text()
                path=save/(label+'.png')
                page.screenshot(path=str(path),timeout=120000)
                with Image.open(path) as image:
                    w,h=image.size
                    thumb=image.crop((int(w*.42),int(h*.23),int(w*.92),int(h*.8)))
                    st=ImageStat.Stat(thumb.convert('L'))
                    assert st.stddev[0]>2,(label,st.stddev)
                print(label,page.locator('body').get_attribute('data-view'),
                      page.locator('#note strong').inner_text(),round(st.stddev[0],1),flush=True)
            def view(key):
                page.evaluate('key=>{location.hash=key}',key)
                page.wait_for_function('key=>document.body.dataset.view===key',arg=key)
            check_classrooms(page,view,shot,quick)
            assert not failures and not external,(failures,external)
            if bays_only:
                print('Teaching room checks passed.',flush=True)
                return
            shot('atlas')
            for name in ['新校区','南校区三教','校本部图书馆','麓南一教','文法楼234','三教407','南校八食堂','桃花C栋','桃C六人间',
                         '校史馆','校友之家','素教B栋','学生素质教育中心B座',
                         '地科楼338','地信楼216','地科楼422','地球科学楼127','地质博物馆',
                         '矿物岩石厅','地球奥秘厅','箭石化石','标本1','标本 32','硅化木']:
                page.fill('#search',name)
                if not page.locator('#hits button').count():raise AssertionError('Search '+name)
            page.fill('#search','408')
            page.locator('#hits button').first.click()
            assert page.locator('#inside').input_value()=='s/Seminar'
            shot('seminar')
            page.locator('#floorOnly').click()
            assert page.locator('#floors button').count()==6
            shot('floor')
            page.locator('#floors button',has_text='3F').click()
            page.select_option('#inside','s/Immersive')
            shot('immersive')
            page.keyboard.press('w')
            page.locator('#reset').click()
            page.locator('#outside').click()
            assert page.locator('#stepIn').is_visible()
            page.mouse.click(860,452)
            assert page.locator('#stepIn').is_visible()
            if not quick:
                page.locator('#stepIn').click()
                page.select_option('#host','way/382786877')
                page.locator('#floors button',has_text='2F').click()
                page.select_option('#inside','s/Gilded')
                shot('gilded')
                page.locator('#clay').check()
                page.locator('#floorOnly').click()
                shot('clay')
                page.locator('#clay').uncheck()
                page.select_option('#host','way/289010341')
                page.locator('#floors button',has_text='B1').click()
                shot('dining')
                view('a/Trio')
                for mode in ['Campus','Lunan','Yuelu']:
                    page.locator('#tabs [data-id="'+mode+'"]').click()
                    shot(mode)
                view('s/Fan')
                shot('fan')
                for key,owner in [('Lecture',272333087),('Court',983556518),('Swim',1253865410)]:
                    view('a/'+key)
                    assert page.locator('#host').input_value()=='way/'+str(owner)
                    assert page.locator('#floorOnly').is_disabled()
                    shot(key.lower())
                view('s/Lengths')
                assert page.locator('#floors button').count()==2
                shot('pool')
                view('s/Match')
                assert page.locator('#floors button').count()==3
                shot('match')
                for name,key in [('training','a/Practice'),('volley','s/VolleyDrill'),
                                 ('drill','s/BasketDrill'),('shuttle','a/SideShuttle')]:
                    view(key)
                    assert page.locator('#inside').input_value()==key
                    assert '已收起' in page.locator('#note').inner_text()
                    shot(name)
                view('s/Match')
                assert '已收起' not in page.locator('#note').inner_text()
                shot('matchAgain')
                # Returning to match mode must also put the kits back in
                # storage and re-deploy every seat. Ignore UI on the left.
                with Image.open(save/'match.png') as before,Image.open(save/'matchAgain.png') as after:
                    delta=ImageChops.difference(before.convert('RGB'),after.convert('RGB'))
                    diff=ImageStat.Stat(delta.crop((605,60,1390,850))).mean
                    assert max(diff)<.5,('changed after training',diff)
                for tag,key,level in [('peach','a/Peach3','3F'),('wash','s/PeachWash','2F'),
                                      ('bed','s/PeachSix','3F')]:
                    view(key)
                    assert page.locator('#host').input_value()=='way/476828024'
                    assert page.locator('#floors button').count()==6
                    assert page.locator('#floors button.active').inner_text()==level
                    assert '604' in page.locator('#note').inner_text()
                    shot(tag)
                view('s/Roundtable')
                assert page.locator('#host').input_value()=='way/382796820'
                view('s/Podium')
                assert page.locator('#host').input_value()=='way/382863602'
                for tag,key,level,hint in [('tiers','s/TierRoom','1F','156'),
                        ('panel','s/PanelB','1F','讲台'),('landing','a/MuseumPass','2F','推定'),
                        ('relief','s/Relief','3F','16'),('seating','s/CouncilB','4F','天窗'),
                        ('alumni','s/CommonsB','4F','天窗')]:
                    view(key)
                    assert page.locator('#host').input_value()=='way/983566665'
                    assert page.locator('#floors button').count()==4
                    assert page.locator('#floors button.active').inner_text()==level
                    assert hint in page.locator('#note').inner_text()
                    shot(tag)
                for tag,key,owner,level,hint in [
                        ('geobend','s/EarthBend',660915680,'B1','地下室'),
                        ('earth','s/Earth338',660915680,'3F','南楼'),
                        ('lecture127','s/EarthStage',1029393709,'1F','180'),
                        ('earthmuseum','a/Geo2',1029393708,'2F','矿物岩石厅'),
                        ('fossil','s/Fossil',1029393708,'1F','骨架'),
                        ('sample01','s/Sample01',1029393708,'1F','72 × 72 × 248'),
                        ('sample18','s/Sample18',1029393708,'1F','轴序推定'),
                        ('sample32','s/Sample32',1029393708,'2F','66 × 25 × 65')]:
                    view(key)
                    assert page.locator('#host').input_value()=='way/'+str(owner)
                    assert page.locator('#floors button.active').inner_text()==level
                    assert hint in page.locator('#note').inner_text()
                    shot(tag)
                for tag,key,owner,level in [
                        ('minefloor','a/MineFloor2',218454589,'2F'),
                        ('mine223','s/Mine223',218454589,'2F'),
                        ('mine301','a/MineT301',218454589,'T301'),
                        ('mine302','s/MineT302',218454589,'T302'),
                        ('fiveclub','s/FiveClub',382863608,'2F'),
                        ('eightclub','s/EightClub',383029265,'2F'),
                        ('chemold','s/ChemOldHall',382877671,'1F')]:
                    view(key)
                    assert page.locator('#host').input_value()=='way/'+str(owner)
                    assert page.locator('#floors button.active').inner_text()==level
                    shot(tag)
                view('a/ThirdFloor')
                assert page.locator('#floors button.active').inner_text()=='3F'
            view('a/Teaching')
            page.locator('#teaching').click()
            assert page.locator('#lessonStop option').count()==22
            assert page.locator('#prevStop').is_disabled()
            page.locator('#nextStop').click()
            assert page.locator('#host').input_value()=='way/382786880'
            for key,owner,floor in [('TeachRoom',382786880,'3F'),('TeachCourt',382796822,'3F'),
                                    ('TeachSouthRoom',382796818,'3F'),('TeachHall',381902395,'2F'),
                                    ('TeachEast',381902395,'1F')]:
                page.select_option('#lessonStop',key)
                assert page.locator('#host').input_value()=='way/'+str(owner)
                assert page.locator('#floors button.active').inner_text()==floor
                if not quick or key in ('TeachRoom','TeachEast'):shot(key)
            page.select_option('#lessonStop','TeachBC')
            shot('TeachBC')
            page.locator('#walkHere').click()
            assert page.locator('#spawn').input_value()=='TeachBC'
            assert page.locator('#pov').inner_text()=='第三人称'
            def position():
                return list(map(float,page.locator('#roam').get_attribute('data-position').split(',')))
            x,y,z=position()
            assert abs(y-7.82)<.13,(x,y,z)
            page.keyboard.down('w')
            try:
                page.wait_for_function('z=>Number(document.querySelector("#roam").dataset.position.split(",")[2])>z+.45',arg=z)
            finally:page.keyboard.up('w')
            assert abs(position()[1]-y)<.08
            page.locator('#quit').click()
            assert page.locator('#lessonStop').input_value()=='TeachBC'
            page.select_option('#lessonStop','TeachExit')
            shot('TeachExit')
            page.locator('#walkHere').click()
            assert abs(position()[1]+.43)<.1
            page.keyboard.down('Shift')
            page.keyboard.down('w')
            try:
                page.wait_for_function('()=>Number(document.querySelector("#roam").dataset.position.split(",")[2])>673')
            finally:
                page.keyboard.up('w')
                page.keyboard.up('Shift')
            assert abs(position()[1]-.099)<.12,position()
            page.locator('#quit').click()
            page.locator('#nextStop').click()
            assert page.locator('#lessonStop').input_value()=='Zhizhi'
            assert page.locator('#nextStop').is_disabled()
            view('s/MineFront')
            assert '北前坪' in page.locator('#note strong').inner_text()
            shot('minefront')
            page.locator('#modes [data-mode=route]').click()
            if not quick:
                for key in ['PeachGrade','PeachSteps','CentreSteps','CentreRamp','WestRoad','WestReturn','Pocket','EarthSlope','EarthCourt','EightRoad','EightParking','MineYard','MineGate','Cycle']:
                    page.select_option('#line',key)
                    stops=page.locator('#stops button')
                    assert stops.count()==(3 if key.startswith('Earth')or key=='MineGate'else 2 if key in('EightRoad','EightParking')else 4 if key=='MineYard'else 5)
                    source={'Pocket':'gonghui.csu.edu.cn','WestRoad':'jjc.csu.edu.cn',
                            'WestReturn':'jjc.csu.edu.cn','Cycle':'hqbzb.csu.edu.cn'}.get(key,'changsha.hnsggzy.com')
                    assert page.locator(f'#sources a[href*="{source}"]').count()
                    stops.first.click()
                    start=page.locator('#grade').inner_text()
                    stops.last.click()
                    assert page.locator('#grade').inner_text()!=start
                    stops.nth(stops.count()//2).click()
                    shot(key)
            page.select_option('#line','Qiuzhi')
            assert page.locator('#line option').count()>=12
            before=page.locator('#grade').inner_text()
            page.locator('#stops button').first.click()
            assert page.locator('#grade').inner_text()!=before
            shot('profile')
            page.set_viewport_size({'width':393,'height':852})
            view('s/Forum')
            shot('mobile')
            page.locator('#menu').click()
            assert page.locator('#roomPanel').is_visible()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            view('s/TeachStage')
            assert page.locator('#lesson').is_visible()
            page.locator('#nextStop').click()
            assert page.locator('#lessonStop').input_value()=='TeachRadial'
            assert page.eval_on_selector('#lesson','e=>e.scrollWidth<=e.clientWidth+1')
            shot('phoneclass')
            view('s/Entrance')
            shot('phonegate')
            assert not failures and not external,(failures,external)
            print('OK',len(page.locator('canvas').all()),'canvas, no outside requests',flush=True)
        finally:browser.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=OUT)
    p.add_argument('--save',type=Path,required=True)
    p.add_argument('--web',type=Path)
    p.add_argument('--quick',action='store_true')
    p.add_argument('--channel',default='msedge')
    p.add_argument('--bays-only',action='store_true')
    a=p.parse_args()
    check(a.out,a.save,a.channel,a.web,a.quick,a.bays_only)
