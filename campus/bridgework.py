"""Continuous decks along the mapped carriageways, with separate low roads."""
from math import atan2,ceil
import numpy as np
import shapely as sh
from geometry import Mesh
from siteplan import ROADS
from crossings import BELT


def build(ways,bridges,ground):
    expected={i for i,_line,_width in ways}
    assert expected=={i for span in bridges for i in span.ids}
    for span in bridges:
        refs=' / '.join('way/'+str(i) for i in span.ids)+' / OSM / XDCAD'
        if span.key in ('Yudai','MidNorth','MidSouth'):
            refs+=' / B-MUSEUM / LOWER-05 / LOWER-06'
        elif span.key=='PondWalk':refs+=' / NIGHT-08'
        m=Mesh(ROADS,span.title+' · 桥面、栏板与桥墩',bridge_key=span.key,
               basis='地图桥线、工程总图和地形校核',refs=refs,
               notes='名称沿用地图或用路段描述。桥跨按两端道路衔接，竖曲线、分跨、净宽、栏杆与墩台为估计。')
        deck(m,span,ground)
        m.finish()


def deck(m,b,ground):
    length=b.axis.length
    r=b.width*.5
    # Use the same sections for the wearing surface and both parapets.
    # Long, very thin triangles across a bend would otherwise cut the crown.
    n=ceil(length/2.47)
    s=np.linspace(0.,length,n*2+1)
    centre=b.station(s)
    normal=b.station(s,1)-centre
    def edge(offset,h):
        return centre+normal*offset+[0.,0.,h]
    def join(a,b,key):
        count=len(a)
        m.add(np.vstack((a,b)).tolist(),
              [(i,i+1,i+count+1,i+count) for i in range(count-1)],key)
    walk=b.key in ('Zhizhi','PondWalk','Qiuzhen')
    top='paver' if walk else 'road'
    thick=.45 if walk else .63
    join(edge(-r,0),edge(r,0),top)
    join(edge(r,-thick),edge(-r,-thick),'base')
    for k in (0,-1):
        points=[edge(w,h)[k] for w,h in ((-r,0),(-r,-thick),(r,-thick),(r,0))]
        m.face(points if k==0 else points[::-1],'base')
    if b.key=='PondWalk':
        # A diagonal shoreline can cut across either side of a square end.
        # Overlap the land by a short sill beneath the landing.
        for j in (0,-1):
            x,y,h=centre[j]
            m.block(x,y,1.62,b.width+.11,h-.66,h-.002,'paver',
                    atan2(-normal[j,0],normal[j,1]))
    for side in [-1,1]:
        w=side*r
        a=edge(w,0)
        d=edge(w,-thick)
        if side<0:join(d,a,'base')
        else:join(a,d,'base')
        for u,v,h,mat in ((0,.325,.173,'stone'),(.029,.295,.199,'coping')):
            a,bv=sorted([w-side*u,w-side*v])
            join(edge(a,h),edge(bv,h),mat)
            join(edge(a,.0),edge(a,h),mat)
            join(edge(bv,h),edge(bv,.0),mat)
        # Independent balusters, coping and horizontal rails.
        z,w=.17,side*(r-.157)
        rail=edge(w,z)
        for j,(p,q) in enumerate(zip(rail,rail[1:])):
            angle=atan2(q[1]-p[1],q[0]-p[0])
            for e in (p,q) if j==len(rail)-2 else (p,):
                x,y,h=e
                m.block(x,y,.158,.19,h,h+1.027,'coping',angle)
                m.block(x,y,.226,.239,h+1.026,h+1.091,'tile',angle)
                m.block(x,y,.221,.246,h,h+.139,'stone',angle)
            for dh,w0,mat in ((.199,.078,'stone'),(.829,.114,'coping')):
                m.beam(p+[0,0,dh],q+[0,0,dh],w0,mat)
            for a in (.25,.5,.75):
                x,y,h=p+(q-p)*a
                m.block(x,y,.056,.073,h+.208,h+.815,'metal',angle)
        # A narrower continuous beam just inside the edge, and a drip line.
        for w,h,l,v,mat in ((side*(r-.51),-thick-.13,.51,.29,'base'),
                            (side*(r+.016),-.129,.07,.172,'tile')):
            line=edge(w,h)
            for p,q in zip(line,line[1:]):m.beam(p,q,l,mat,v)
    if not walk:
        for j in range(1,len(centre)-1,6):
            m.beam(centre[j]+[0,0,.006],centre[min(j+2,len(s)-1)]+[0,0,.006],.12,'lane',.009)
    # Keep the lower traffic lanes free. Supports are indicative only.
    for k in np.linspace(0,len(s)-1,ceil(length/15.5)+1).round().astype(int)[1:-1]:
        a=centre[k]
        if BELT.distance(sh.Point(a[:2]))<r+1.15:continue
        direction=centre[k+1]-centre[k-1]
        angle=atan2(*direction[1::-1])
        cap=a[2]-thick-.24
        m.block(*a[:2],1.44,b.width-.98,cap-.52,cap,'base',angle)
        for side in (-1,1):
            x,y,_=a+side*r*.49*normal[k]
            low=min(ground(x,y)-1.64,-4.97)
            m.block(x,y,1.18,1.09,low,cap-.467,'base',angle)
            m.block(x,y,1.56,1.48,cap-.924,cap-.518,'stone',angle)
