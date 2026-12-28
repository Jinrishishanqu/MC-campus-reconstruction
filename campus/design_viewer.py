"""Portable viewer for independent models. Uses the bundled Three.js."""
import base64,json,argparse
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def js(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')


def write(folder):
    folder=folder.resolve()
    entries={}
    for k,title in [('YLCROSS','交叉学科报告厅与构件'),('LNCAD','公共教学楼局部与构件'),
                    ('XDCAD','潇湘宿舍景观构件'),('PHOTO','院系室内实景拟合')]:
        model=(folder/(k+'.glb')).read_bytes()
        meta=json.loads((folder/(k+'.json')).read_bytes())
        entries[k]=dict(title=title,model=base64.b64encode(model).decode(),meta=meta)
    def uri(path):return 'data:text/javascript;base64,'+base64.b64encode(path.read_bytes()).decode()
    engine=uri(ROOT/'docs/assets/three.js')
    orbit=(ROOT/'docs/assets/orbit.js').read_text('utf8').replace("'./three.js'","'three'")
    orbit='data:text/javascript;base64,'+base64.b64encode(orbit.encode()).decode()
    template=(Path(__file__).with_name('design_viewer.html')).read_text('utf8')
    html=template.replace('@@IMPORT@@',js({'imports':{'three':engine,'orbit':orbit}})).replace('@@DATA@@',js(entries))
    (folder/'index.html').write_text(html,'utf8')
    print('Portable design viewer',len(html.encode()),list(entries))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=Path('build/designs'))
    write(ap.parse_args().out)
