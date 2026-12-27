"""Room-specific reconstructions. In this frame the screen is on the +v wall."""
from math import pi
import numpy as np

from .core import room,shift,panel,passage,item,ceiling_grid,pipe
from . import academic as a


def wall_to(l,p,q,z,top,depth=.156):
    x,y=p
    u,v=q
    if abs(x-u)<.01:l.block(x,(v+y)/2,depth,abs(v-y),z,top,'roomwall')
    elif abs(y-v)<.01:l.block((u+x)/2,y,abs(u-x),depth,z,top,'roomwall')
    else:l.beam((x,y,(top+z)/2),(u,v,(top+z)/2),depth,'roomwall',top-z)


def lobby_door(l,x0,x1,y,face,z,top,label='',doors=()):
    """Corridor-side wall. Passage swings into the room, away from the corridor."""
    holes=[(x,1.406,z,z+2.32) for x in doors]
    panel(l,x0,x1,y,z,top+.1,holes=holes)
    for x in doors:
        p=shift(l,x,y,pi if face<0 else 0)
        passage(p,0,0,z,1.406,2.32)
        if label:
            w=max(.492,len(label)*.127+.124)
            p.block(0,-.108,w,.062,z+2.395,z+2.663,'indigo')
            p.sign(label,0,-.143,z+2.532,.122,'pearl',spacing=1.092)
    # Skirting is split at openings.
    start=x0
    for x in sorted(doors)+[x1+.769]:
        gap=x-.769-start
        if gap>.058:l.block(start+gap/2,y,gap,.188,z,z+.117,'base')
        start=x+.769


def curtains(l,x,y0,y1,z,t,finish='linen'):
    """Alternating rounded folds under a recessed track."""
    l.block(x,(y0+y1)/2,.155,y1-y0,t-.145,t-.071,'pewter')
    n=int((y1-y0)/.181)
    for j in range(n):
        p=y0+j*(y1-y0)/n
        q=p+.5*(y1-y0)/n
        r=2*q-p
        for a,b,sign in [(p,q,1),(q,r,-1)]:
            l.face([(x-.069*sign,a,z+.162),(x+.069*sign,b,z+.185),
                    (x+.041*sign,b,t-.128),(x-.041*sign,a,t-.13)],finish)


def aircon(l,x,y,z):
    l.block(x,y,.602,.508,z,z+.114,'base')
    l.block(x,y,.619,.496,z+.107,z+1.983,'pearl')
    l.block(x,y-.257,.529,.026,z+1.47,z+1.917,'console')
    for i in range(9):
        l.block(x,y-.275,.523,.032,z+1.484+i*.049,z+1.511+i*.049,'acwhite')
    l.block(x,y-.252,.106,.027,z+1.259,z+1.351,'greychair')
    for j in range(8):l.block(x,y-.255,.469,.039,z+.204+.034*j,z+.221+.034*j,'acwhite')


def equipment(l,w,d,z,t,kind):
    board=kind in ('chalk','modern','101','403')
    twin=kind in ('221','329')
    dark=kind in ('407','123','329','221','six','520')
    if kind in ('407','123','520','329','221'):
        side=1 if kind in ('407','520') else -1
        curtains(l,side*(w/2-.264),.436,d-.322,z,t,'creambrick' if kind=='407' else 'linen')
        aircon(l,side*(w/2-.842),d-.467,z)
    if kind=='408':aircon(l,-w/2+.481,d-.528,z)
    if dark:
        back='auditoriumwood' if kind in ('329','123') else 'plantfibre'
        span=w if kind!='123' else min(w,8.909)
        l.block(0,d-.047,span,.071,z,t,back)
        for x in np.arange(-span/2+.129,span/2-.046,.151):
            l.block(x,d-.089,.013,.021,z+.022,t-.039,'walnut' if back=='auditoriumwood' else 'wallpanel')
        l.block(0,d-.113,span,.147,z+.026,z+.158,'walnut')
    if board:
        wide=min(5.04,w-1.22)
        l.block(0,d-.144,wide+.162,.133,z+.944,z+2.554,'pewter')
        l.block(0,d-.221,wide,.035,z+1.013,z+2.487,'chalkboard')
        l.block(0,d-.249,wide+.131,.138,z+.941,z+.987,'inox')
        for i in range(3):l.block(.121+i*.221,d-.279,.089,.021,z+.987,z+1.006,'milk')
        l.block(-.589,d-.26,.214,.087,z+.986,z+1.045,'walnut')
        if kind!='chalk':
            a.display(l,0,d-.304,z+1.01,wide*.49,1.478,'blackboard')
            a.speaker(l,-w*.406,d-.216,t-.655)
        l.block(-.031,d-1.227,1.774,.589,z,z+.057,'base')
        l.block(-.031,d-1.227,1.687,.533,z+.047,z+.958,'vintagedesk')
        l.block(-.031,d-1.227,1.847,.682,z+.948,z+1.016,'deskedge')
    elif kind=='408':
        wide=min(7.74,w-1.241)
        for y in [.34,.706,2.837,3.054]:
            l.block(0,d-.063,w,.042,z+y,z+y+.053,'blueband')
        l.block(0,d-.146,wide,.131,z+.83,z+2.638,'blackboard')
        for s in (-1,1):
            a.display(l,s*wide*.182,d-.204,z+.977,wide*.343,1.499)
            l.block(s*(wide/2+.281),d-.16,.078,.113,z+.734,z+2.75,'cove')
            l.block(0,d-.142,wide+.54,.138,z+1.728+s*1.026,z+1.783+s*1.026,'cove')
        a.lectern(l,-w*.389,d-1.532,z,'pearl')
    elif kind=='six':
        bw=min(6.48,w*.693)
        l.block(0,d-.144,bw+.176,.106,z+1.074,z+2.927,'jacket')
        l.block(0,d-.212,bw,.069,z+1.133,z+2.867,'ceiltile')
        a.display(l,0,d-.284,z+1.166,2.985,1.669)
        l.block(0,d-.235,.162,.182,z+2.952,z+3.097,'console')
        for s in (-1,1):
            a.speaker(l,s*w*.425,d-.317,t-.74)
            l.block(s*1.417,d-2.483,.076,.074,t-.411,t,'console')
            l.block(s*1.417,d-2.483,.628,.442,t-.561,t-.233,'console')
            for dx in (-.23,.23):
                l.block(s*1.417+dx,d-2.718,.077,.033,t-.479,t-.411,'frameblack')
        a.lectern(l,-w*.317,d-1.27,z,'ceiltile')
    elif kind in ('301','210','230','234'):
        a.display(l,0,d-.152,z+1.065,2.46,1.397,'projectorface' if kind=='210' else 'video')
        for s in (-1,1):a.speaker(l,w*s*.356,d-.205,t-.78)
        l.block(-w*.391,d-.33,.529,.465,z,z+1.987,'pearl')
        for i in range(8):l.block(-w*.391,d-.574,.413,.037,z+1.53+i*.044,z+1.547+i*.044,'greychair')
        if kind=='234':
            for j in range(3):
                b=z+.814+.541*j
                l.block(w/2-.209,d*.464,.351,d*.47,b,b+.069,'cabinetoak')
                for p in range(7):
                    y=d*(.258+.067*p)
                    l.beam((w/2-.322,y,b+.061),(w/2-.081,y,b+.491),.431,'brass',.028)
                    l.beam((w/2-.338,y,b+.103),(w/2-.137,y,b+.454),.382,'tungsten',.021)
        if kind=='301':
            for x in (.25*w,.348*w):
                l.block(x,d-.269,.611,.442,z,z+2.311,'catalogue')
                l.block(x,d-.503,.537,.027,z+.926,z+2.203,'iceglass')
                for h in (1.19,1.59,1.99):l.block(x,d-.507,.55,.036,z+h,z+h+.019,'inox')
    else:
        wide=min(w*.566,5.59)
        l.block(0,d-.145,wide,.159,z+.023,t-.073,
                'indigo' if kind in ('123','520','329') else 'alcove')
        if twin:
            for s in (-1,1):
                a.display(l,s*w*.309,d-.327,z+1.059,min(2.513,w*.29),1.616,'projectorface')
        else:
            a.display(l,0,d-.306,z+1.057,wide*.754,1.862,'projectorface')
        if kind!='520':
            a.lectern(l,-.377*w,d-1.846,z)
            if kind=='407':
                l.sign('中南大学马克思主义学院',-.377*w,d-2.092,z+.744,.048,'milk')
                for u in [-1.28,.25]:
                    l.block(u,d-1.892,.069,.071,z+.756,z+1.15,'inox')
                    l.block(u,d-1.89,.571,.062,z+.896,z+1.281,'frameblack')
                    l.block(u,d-1.927,.221,.041,z+.996,z+1.126,'pendant')
            if kind=='123':
                for x in [-.42*w,.42*w]:
                    for y in np.arange(.901,d-.369,1.641):
                        l.block(x,y,.162,.172,t-.181,t-.068,'boardlight')
            bw=w*.55
            l.block(0,d-1.745,bw,.659,z+.689,z+.791,'lectern')
            l.block(0,d-2.023,bw,.069,z+.099,z+.729,'walnut')
            for dx in np.linspace(-bw/2+.297,bw/2-.297,5):
                l.block(dx,d-1.766,.089,.423,z,z+.726,'walnut')
                l.block(dx,d-2.068,bw/5-.138,.051,z+.184,z+.619,'lectern')
            for x in np.linspace(-bw/2+.56,bw/2-.56,4):
                item(l,'council',x,d-1.061,z,pi,0)
                pipe(l,[(x,d-1.879,z+.793),(x,d-1.879,z+1.019),
                        (x,d-1.688,z+1.142)],.016,'console',6)
                l.block(x+.225,d-1.969,.261,.059,z+.786,z+.911,'tomato')
        if kind=='520':a.lectern(l,-.352*w,d-1.212,z,'conference')
        for s in (-1,1):a.speaker(l,s*w*.434,d-.23,t-.789)


def ceiling(l,w,d,z,t,kind):
    if kind=='234':
        a.lathe(l,0,d*.5,[(t-.168,.968),(t-.142,1.145),(t+.023,1.276)],'milk',40)
        a.lathe(l,0,d*.5,[(t-.178,.627),(t-.155,.711)],'wallpanel',40)
        for x in (-1.386,1.386):
            for y in (d*.21,d*.73):
                l.block(x,y,.202,1.323,t-.133,t,'pendant')
                l.block(x,y,.163,1.293,t-.147,t-.129,'striplight')
    elif kind=='408':
        # Folded strip lighting and blue recesses follow the photographed ceiling.
        for y in np.arange(1.355,d-.534,2.136):
            for s in [-1,1]:
                points=[(s*.03,y,t-.111),(s*1.413,y,t-.111),(s*1.802,y+.293,t-.111),
                        (s*(w*.478),y+.293,t-.111)]
                for p,q in zip(points,points[1:]):
                    l.beam(p,q,.174,'striplight',.053)
                    l.beam((p[0],p[1],t-.029),(q[0],q[1],t-.029),.612,'cove',.119)
        for x in [-w*.344,0,w*.344]:
            for y in np.arange(2.491,d-.61,4.272):l.block(x,y,.804,.306,t-.152,t-.041,'striplight')
    elif kind in ('chalk','101','modern','403'):
        for x in [-w*.271,w*.271]:
            for y in np.arange(1.833,d-.69,3.716):
                l.block(x,y,1.419,.192,t-.088,t+.056,'pewter')
                for s in [-.051,.051]:l.block(x,y+s,1.399,.051,t-.113,t-.071,'striplight')
        if kind!='modern':
            for y in np.arange(3.011,d-.89,5.94):a.fan(l,0,y,t)
    else:
        ceiling_grid(l,0,d/2,t-.048,w-.066,d-.096,size=1.207)
        if kind=='407':
            for y in np.arange(4.127,d-2.546,7.41):a.fan(l,.268*w,y,t-.061)
        if kind in ('407','329','123','221','210','six'):
            for x in ([-w*.3,w*.3] if kind in ('221','329') else [0]):
                a.projector(l,x,d-4.835,t-.152)
        if kind=='123':
            for j in range(5):
                y=1.258+d*.2028*j
                for s in (-1,1):
                    l.beam((0,y,t-.103),(s*w*.48,y,t-.423),.14,'boardlight',.086)
                    l.beam((0,y+.256,t-.057),(s*w*.48,y+.256,t-.387),.54,'ceiltile',.17)
                    for k in range(3):
                        x=s*(1+k*1.99)
                        z1=t-.218-abs(x)*.056
                        a.lathe(l,x,y+.061,[(z1,.087),(z1+.081,.107)],'boardlight',9)
        if kind in ('407','123','329','520'):
            for x in (-w*.397,w*.397):
                l.block(x, d/2,.269,d-.231,t-.214,t,'lectern' if kind=='329' else 'pearl')
                for y in np.arange(.941,d-.591,1.527):
                    a.lathe(l,x,y,[(t-.231,.072),(t-.201,.091)],'boardlight',8)


def arrange(l,w,d,z,t,kind):
    equipment(l,w,d,z,t,kind)
    if kind=='123':
        for s in (-1,1):
            x=s*5.369
            l.block(x,d-.148,.621,.064,z+2.443,z+2.617,'chalkboard')
            for u in (-.145,.083):l.block(x+u,d-.189,.138,.023,z+2.504,z+2.553,'striplight')
            for j in range(5):
                x=s*(.727+.617*j)
                l.block(x,d-.209,.019,.04,z+.021,t-.165,'video')
        for j in range(8):
            y=2.675+2.221*j
            if y>d-2.35:break
            l.block(w*.5-.061,y,.118,2.198,z+.116,t-.118,'auditoriumwood')
    if kind in ('520','210','301','230','234'):
        depth=min(10.24,d-4.67)
        a.conference_table(shift(l,0,d*.48),min(w*.36,2.469),depth,z,
                           n=max(3,int(depth/.987)),palette=int(kind in ('520','210')))
        return
    if kind in ('407','403'):
        from .seating import seats
        seats(l,w,d,z,kind)
        return
    if kind in ('221','329'):
        limit=d-3.364
        seats=max(2,int((w-3.16)/1.18))
        count=min(12,int((limit-1.164)/1.018)+1)
        for j in range(count):
            for s in [-1,1]:
                x=s*(.661+seats*.2875)
                y=limit-1.018*j
                if kind=='329':
                    item(l,'audience',x,y,z,variant=(seats,.575))
                else:
                    for k in range(seats//2):item(l,'deskbank',s*(1.283+k*1.268),y,z,variant=1)
        return
    top=d-(3.221 if kind=='123' else 2.544)
    k={'408':2,'six':1,'123':3,'modern':2}.get(kind,0)
    n=2*max(1,int((w-3.062)/2.56))
    if n==2 and w>6.04:n=3
    count=min(13,1+int((top-1.26)/(1.115 if k!=0 else .994)))
    for y in np.linspace(top,max(1.278,top-(count-1)*1.243),count):
        for j in range(n):
            if n%2:x=(j-.5*(n-1))*1.817
            else:x=(j-(n-1)*.5)*1.273+(-.551 if j<n/2 else .551)
            item(l,'deskbank',x,y,z,variant=k)


def suite(l,n,z,t,x0,x1,ya,yb,kind,name,refs,*,flip=False,label='',direct=False):
    """ya is the corridor line, yb the outer wall. Mount the screen endwise."""
    direction=1 if yb>ya else -1
    w=abs(yb-ya)-.442
    d=x1-x0-.204
    assert w>=5 and d>=8,(kind,round(w,2),round(d,2))
    doors=[x1-1.103 if flip else x0+1.16]
    if d>=14.48:doors.append(x0+1.229 if flip else x1-1.24)
    y=(ya+yb)/2-direction*.106
    ev='房间及陈设见照片，位置拟合' if direct else '功能或楼层见报道，布置拟合'
    note=None
    if kind in ('403','407'):
        ev='采购数和规格＋室内拟合'
        note=('按 2025 年分配到本室的采购数量布置，不含未区分房间的 2026 批次。'
              '位置、通道、排距与用色均为推定。')
    with room(l,n,name,refs=refs,evidence=ev,notes=note) as r:
        lobby_door(r,x0,x1,ya,direction,z,t,label,doors)
        u=shift(r,x1-.102 if flip else x0+.102,y,pi/2 if flip else -pi/2)
        arrange(u,w,d,z,t,kind)
    with room(l,n,name+' · 顶面',refs=refs,evidence=ev,ceiling=True) as r:
        u=shift(r,x1-.102 if flip else x0+.102,y,pi/2 if flip else -pi/2)
        ceiling(u,w,d,z,t,kind)
