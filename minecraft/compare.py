"""Offline comparison of two sets rendered with the same Preview and poses."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
import numpy as np
from PIL import Image
from palette import linear, lab

VIEWS = {
    'Xiaoxiang':'潇湘 · 玉带河与 D 座', 'Courts':'潇湘 · 球场与跑道', 'Lunan':'麓南 · 教学楼',
    'Mining':'岳麓山 · 采矿楼', 'ChemOldHall':'岳麓山 · 化学楼走廊',
    'FiveClub':'麓南 · 五舍活动室', 'EightClub':'麓南 · 八舍活动室',
    'Gate':'岳麓山 · 牌楼', 'PortalD':'潇湘 · 东侧草坡', 'MineWindow':'采矿楼 · 窗台',
    'MineHall':'采矿楼 · 门厅', 'Mine218':'采矿楼 · 218', 'Match':'潇湘 · 体育馆',
    'Class101':'教室 · 101', 'Reading':'阅览室', 'BookRows':'岳麓山 · 图书馆',
}


def measure(path):
    with Image.open(path) as image:
        rgb=np.asarray(image,dtype=np.float32)[::4,::4,:3]
    # Skip the constant background. This measures rendered appearance, not
    # terrain area or unique block types. Water and glazing are composited.
    rgb=rgb[np.any(rgb!=[173,209,243],axis=-1)]
    l=lab(linear(rgb/255.))
    return dict(chroma=float(np.linalg.norm(l[:,1:],axis=1).mean()),lightness=float(l[:,0].mean()))


def pairs(before,after,out,architecture=False):
    def poses(root):
        return {s.split()[0]:s.split()[1:6] for s in (root/'spots.tsv').read_text().splitlines()}
    left,right=poses(before),poses(after)
    rows=[]
    images=[]
    keys = list(VIEWS)
    if architecture:
        first = ['MineWindow','Class101','Mining','Lunan','PortalD']
        keys = first + [k for k in keys if k not in first]
    for key in keys:
        title = VIEWS[key]
        if left.get(key)!=right.get(key) and key not in {'Xiaoxiang','Lunan','Mining','Courts','MineWindow'}:
            if architecture:
                print('Skipping changed camera',key)
                continue
            raise ValueError('Render both versions using the same spots.tsv for '+key)
        files=[d/'previews'/(key+'.png') for d in (before,after)]
        a,b=map(measure,files)
        rows.append(dict(key=key,name=title,before=a,after=b,change=100*(b['chroma']/a['chroma']-1)))
        images.append(['data:image/png;base64,'+b64encode(p.read_bytes()).decode('ascii') for p in files])
    print('views',len(rows),'median chroma change %',round(float(np.median([r['change'] for r in rows])),1))
    for r in rows:
        print(r['key'],round(r['change'],1))
    out.mkdir(parents=True,exist_ok=True)
    (out/'comparison.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8')
    template=Path(__file__).with_name('compare.html').read_text(encoding='utf8')
    if architecture:
        template=(template.replace('自然色版','建筑细化版').replace('上一版','自然色版')
                  .replace('三校区方块模型对比','三校区建筑细节对比')
                  .replace('平均色度取自 Oklab 色彩空间，跳过纯天空背景，每隔 4 像素取样。数值越低，颜色越接近灰色。',
                           '采矿楼近景可看窗框和窗台。切换到教室看半砖桌板、支脚和座椅。预览采用材质均色，建筑细化版额外计算构件形状与钢窗装饰。')
                  .replace('<output id="metric">','<output id="metric" hidden>'))
    page=template.replace('/*VIEWS*/',json.dumps(rows,ensure_ascii=False)).replace('/*IMAGES*/',json.dumps(images))
    (out/'对比.html').write_text(page,encoding='utf8')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for name in ('before','after','out'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--architecture',action='store_true',help='Compare natural and architectural builds')
    a=parser.parse_args()
    pairs(a.before,a.after,a.out,a.architecture)
