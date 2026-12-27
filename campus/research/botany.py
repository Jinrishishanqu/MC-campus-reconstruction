"""Bake alpha-tested branchlets from parametric leaf and vein geometry."""
from math import sin,cos
from pathlib import Path
import random

from PIL import Image,ImageDraw

OUT=Path(__file__).resolve().parents[1]/'data'/'materials'
def paint(kind,base,seed):
    r=random.Random(seed)
    size=1536
    im=Image.new('RGBA',(size,size),(*base,0))
    brush=ImageDraw.Draw(im)
    def pt(x,y):
        return (round((.5+.82*(x-.5))*size),round((.985+.90*(y-.985))*size))
    def line(x,y,X,Y,weight,color):
        brush.line([pt(x,y),pt(X,Y)],fill=color,width=max(1,round(size*weight)))
    def leaf(x,y,a,l,w):
        tint=r.uniform(.63,1.32)+.12*(1-y)
        color=tuple(round(v*tint+r.uniform(-6,6)) for v in base)
        bright=tuple(v+13 for v in color)
        dx,dy=l*sin(a),-l*cos(a)
        bx,by=w*cos(a),w*sin(a)
        tip=pt(x+dx,y+dy)
        root=pt(x,y)
        c=r.uniform(.29,.51)
        for s in (1,-1):
            side=pt(x+c*dx+bx*s,y+c*dy+by*s)
            lower=pt(x+.16*dx+.72*bx*s,y+.16*dy+.72*by*s)
            upper=pt(x+.72*dx+.67*bx*s,y+.72*dy+.67*by*s)
            brush.polygon([root,lower,side,upper,tip],fill=color if s<0 else bright)
        line(x,y,x+dx*.8,y+dy*.8,.0012,bright)
    def branch(x,y,a,length,n):
        dx,dy=length*sin(a)/n,-length*cos(a)/n
        for i in range(n):
            X,Y=x+dx+r.uniform(-.006,.006),y+dy
            line(x,y,X,Y,.0037*(1-.73*i/n),(87,81,40))
            x,y=X,Y
            for s in (-1,1):
                b=a+s*r.uniform(.55,1.24)
                l=r.uniform(.068,.125)
                leaf(x,y,b,l,l*r.uniform(.154,.308))
        leaf(x,y,a,.089,.017)
    if kind=='streamer':
        for j in range(8):
            x,y=.12+j*.108,.987
            amp=r.uniform(.015,.04)
            for i in range(r.randint(25,37)):
                X,Y=x+amp*sin(i*.75+j)*.56,y-.024*r.uniform(.9,1.06)
                line(x,y,X,Y,.0035,(113,112,55))
                x,y=X,Y
                leaf(x,y,r.choice([-1,1])*r.uniform(.19,.87),r.uniform(.074,.135),r.uniform(.004,.009))
    else:
        x,y=.5,.99
        for j in range(10):
            X,Y=x+r.uniform(-.016,.016),y-.081
            line(x,y,X,Y,.014-.0011*j,(93,79,50))
            x,y=X,Y
            for sign in (-1,1):
                a=sign*r.uniform(.84,1.48)
                length=(.18+.16*sin(j*.381+.4))*r.uniform(.94,1.21)
                if j>=8:length=.11
                if j>=7:a=sign*1.38
                u,v=x,y
                for k in range(3):
                    a-=sign*.12
                    U,V=u+sin(a)*length/3,v-cos(a)*length/3
                    line(u,v,U,V,.0067-.0016*k,(110,96,61))
                    if j<8 or k==2:
                        branch(U,V,a+sign*r.uniform(-.93,.49),r.uniform(.09,.20) if j<7 else .08,5)
                    u,v=U,V
        branch(x,y,0,.087,4)
    im=im.resize((768,768),Image.Resampling.LANCZOS)
    # Transparent texels are tinted to avoid black borders at mip transitions.
    filled=Image.new('RGBA',im.size,(*base,255))
    filled.paste(im,mask=im.getchannel('A'))
    filled.putalpha(im.getchannel('A').point(lambda p:255 if p>=113 else 0))
    filled.save(OUT/(kind+'.png'),optimize=True)


if __name__=='__main__':
    for i,(key,base) in enumerate([('camphor',(78,119,49)),('limegreen',(116,146,57)),
                                   ('laurel',(68,107,67)),('streamer',(120,145,52))]):
        paint(key,base,341+i)
