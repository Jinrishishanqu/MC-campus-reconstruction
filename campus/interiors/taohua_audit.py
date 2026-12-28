"""Independent probes on the GLB, including the actual furniture triangles."""
from collections import Counter
from math import ceil
import numpy as np
from model import enu
from . import taohua_plan as p
from .audit import Faces


def stair_points(n,z):
    w,d=p.WELL
    for x in p.STAIRS:
        if n==6 and x==-1.8:continue
        rise=(p.FLOOR[n] if n<6 else p.ROOF)-z
        dx=w*.25*(1 if x<0 else -1)
        k=ceil(rise/.349)
        for i in range(k):
            v=(d-1.57)*(i+.5)/k
            h=rise*.5*(i+1)/k
            yield p.at(x+dx,p.START+v,z+h)
            yield p.at(x-dx,p.START+d-1.57-v,z+h+rise/2)
        for u in (-.843,0,.843):yield p.at(x+u,p.START+d-.789,z+rise/2)
        for v in np.linspace(2.235,4.542,6):yield p.at(x,v,z)


def entry():
    edges={}
    for s,j,_,edge in p.entrance_steps():
        x,y=np.mean(edge if len(edge)==2 else [edge[13]],axis=0)
        edges[s,j]=(x,y)
        if j==0:inner=y+.55
        else:inner=edges[s,j-1][1]
        yield p.at(x,(y+inner)/2,p.LANDING*(6-j)/6)
    for s in (-1,1):
        x=s*29.914
        for i in range(6):
            yield p.at(x,-2.466+.30*(i+.5),p.LANDING*(i+1)/6)
        for v in (-.5,.48,1.418):yield p.at(x,v,p.LANDING)
        for u in (29.62,29.126):yield p.at(s*u,1.42,p.LANDING)
        yield p.at(28.784*s,1.42,p.FLOOR[0])
        for y in (-7.133,-6.427,-5.593,-4.959):
            yield p.at(26.1*s,y,p.LANDING)
        for y in (-12.063,-11.39,-10.513,-9.66):
            yield p.at(1.12*s,y,p.LANDING)
        for y in (-9.442,-8.792,-7.11,-4.634,-2.715):
            yield p.at(1.12*s,y,p.FLOOR[0])


def passages(n,z):
    for x in np.linspace(-27.18,27.18,143):
        for d in (-.29,0.,.29):yield p.at(x,-.9+d,z)
    for b in p.rooms(n):
        a=b.door*b.side
        # Enter through the offset door, turn between lockers and the
        # partition, clear the first ladder, then follow the centre aisle.
        for d in (-.217,0.,.217):
            for v in [-.752,-.349,0.,.301,.643,1.11,1.539,1.927,2.416,2.637]:
                yield b.point(a+d,v,z)
            for v,f in [(2.825,.71),(2.97,.524),(3.161,.33),(3.598,.08)]:
                yield b.point(f*a+d,v,z)
            for v in np.arange(3.83,b.depth-.18,.273):yield b.point(d,v,z)
            if b.balcony:
                yield b.point(d,b.depth,z+.014)
                for v in np.arange(.284,b.balcony-.2,.334):
                    yield b.point(d,b.depth+v,z-p.P['balcony_drop'])


def inspect(g,props):
    owner='way/'+str(p.OWNER)
    shell=[i for i,e in enumerate(props) if e.get('osm')==owner]
    assert len(shell)==1 and abs(props[shell[0]]['base_m']-p.BASE)<.01
    counts=Counter()
    shape=Counter()
    errors=[]
    for n,z in enumerate(p.FLOOR,1):
        scope=[i for i,e in enumerate(props) if e.get('parent_osm')==owner and e.get('storey')==n]
        upper=[i for i,e in enumerate(props) if e.get('parent_osm')==owner and
               e.get('storey')==n+1 and not e.get('family')]
        beds=[i for i in scope if props[i].get('family')=='tcbeds']
        rooms=[i for i in scope if props[i].get('family')=='tcroom']
        laundry=[i for i in scope if props[i].get('family')=='tcwasher']
        assert len(laundry)==(6 if n==2 else 0)
        expected={(b.side,b.grid):b for b in p.rooms(n)}
        assert len(expected)==len(beds)==len(rooms)
        for i in rooms:
            e=props[i]
            b=expected.pop((e['side'],e['bay']))
            assert bool(e['duty'])==b.duty
            assert np.linalg.norm(enu(g.offset[i])-p.at(b.x,b.y,z))<.001
        for i in beds:
            e=props[i]
            shape[e['beds']]+=1
            assert e['duty']==(e['beds']==2)
            points=np.vstack([enu(g.world(i,k)) for k in g.parts(i)])
            # Check the full height of every repeated
            # frame. A metadata-only bed or a floating frame cannot pass.
            assert abs(points[:,2].max()-p.BASE-z-p.P['bed_size'][2])<.002
            assert abs(points[:,2].min()-p.BASE-z)<.002
            u,v=p.local(*points[:,:2].T)
            a,b=p.local(*enu(g.offset[i])[:2])
            for r in range(1 if e['beds']==2 else 2):
                s=(1 if b>0 else -1)*(1 if r==0 else -1)
                for j in range(2 if e['beds']==2 else e['beds']//2):
                    dx=a+s*1.216
                    dy=b+(1 if b>0 else -1)*(3.82+2.1*j)
                    inside=(abs(u-dx)<.51)&(abs(v-dy)<1.068)
                    assert inside.sum()>190 and np.ptp(points[inside,2])>2.16
                    counts['frame_checks']+=1
        counts['washers']+=len(laundry)
        surf=Faces(g,shell+scope+upper)
        for name,stream in [('passage',passages(n,z)),('stair',stair_points(n,z)),
                            ('entry',entry() if n==1 else ())]:
            pts=list(stream)
            if not pts:continue
            counts[name]+=len(pts)
            try:errors.append(surf.inspect(pts,clearance=1.95))
            except AssertionError as exc:raise AssertionError((n,name,*exc.args)) from None
        del surf
    assert shape=={2:1,4:82,6:48} and counts['frame_checks']==618
    return dict(rooms=shape[4]+shape[6],six=shape[6],four=shape[4],duty=shape[2],
                student_beds=shape[6]*6+shape[4]*4,checks=counts,
                max_support_delta_m=round(max(errors),6))


def site(surface):
    foot=[(x,-14.36) for x in np.linspace(-5.173,5.173,22)]
    for s in (-1,1):
        foot.extend([(s*29.92,-2.574),(s*25.355,-9.894)])
    samples=np.asarray([p.at(x,y)[:2] for x,y in foot])
    z=surface.query(samples,['site'])
    assert np.max(abs(z-p.BASE))<.02,z
    return dict(feet=len(foot),max_delta_m=round(float(np.max(abs(z-p.BASE))),5))
