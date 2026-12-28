"""Derive an exhibit view from the actual GLB transform, never a second position list."""
from math import hypot


def index(nodes):
    exhibits={}
    for node in nodes:
        e=node['extras']
        if e.get('family')!='specimen':continue
        k=e['specimen_no']
        key='Sample'+str(k).zfill(2)
        assert key not in exhibits
        assert e['parent_osm']=='way/1029393708'
        assert node.get('scale',[1,1,1])==[1,1,1]
        x,z,v=node['translation']
        a,b,c,d=node.get('rotation',[0,0,0,1])
        # The display face points along +Z in glTF. Express the horizontal
        # component at the exhibit in scene east/north coordinates.
        u,w=2*(a*c+b*d),2*(a*a+b*b)-1
        assert abs(hypot(u,w)-1)<1e-5
        width,depth,h=[float(s)/100 for s in e['nominal_cm'].split(' × ')]
        # The near face stays below the lower edge of a tall cabinet.
        radius=max(1.179,depth*.5+max(width*1.02,h*.919)+.638)
        if k in [8,10]:radius=min(radius,2.686)
        height=z+max(h*.612,.473)
        target=z+h*.472
        lens=min(51,max(16,16.16*(radius-.242*depth)/max(h,.88*width)))
        eye=[round(x+u*radius,4),round(-v+w*radius,4),round(height,4)]
        aim=[round(x,4),round(-v,4),round(target,4)]
        title=f'标本 {k:02d} · '+e['assembly']
        note=f"第 {e['bid_lot']} 包，模型宽、深、高为 "+e['nominal_cm']+' 厘米。'
        if '推定' in e['orientation']:note+=e['orientation']+'。'
        note+='依据拟采购规格建模，颜色、造型和展位为示意。'
        exhibits[key]=(e['storey'],title,eye,aim,round(lens,2),note)
    return dict(sorted(exhibits.items()))
