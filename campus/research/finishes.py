"""Generate redistributable, colour-matched material tiles used by campus/surfaces.py.

Input is a *local* set of Poly Haven 1K JPG downloads (Diffuse and nor_gl).
No reference photo or third-party school logo is used in these textures.
"""
import argparse
import csv
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

OUT=Path(__file__).resolve().parents[1]/'data'/'materials'
# Output name, Poly Haven ID, desired mean sRGB, luminance contrast, colour
# residual, normal strength is set by surfaces.py at export time.
PAIRS=[
 ('grass','leafy_grass','7c994e',1.23,.68),
 ('asphalt','clean_asphalt','6b6d70',2.12,.47),
 ('bark','bark_platanus','665544',.94,.67),
 ('willow','bark_willow','534032',1.04,.73),
 ('pavers','concrete_pavement','beaf96',1.26,.4),
 ('squares','concrete_pavement_02','c7c2b5',1.2,.47),
 ('oldbrick','red_brick','ae5e46',.93,.87),
 ('redbrick','red_brick_03','a5614c',.72,.77),
 ('tiles','grey_roof_tiles','60646a',.78,.17),
 ('limewash','white_plaster_02','d5c9af',.53,.23),
 ('boards','weathered_brown_planks','805636',.76,.56),
]


def tile(name,a):
    img=Image.fromarray(np.clip(a,0,255).astype('uint8'))
    img.save(OUT/(name+'.jpg'),quality=86 if not name.endswith('_N') else 88,
             subsampling=0,optimize=True)


def detail(name,z,s):
    # glTF uses red = tangent +u and green = bitangent +v.
    gx=(np.roll(z,-1,axis=1)-np.roll(z,1,axis=1))*s
    gy=(np.roll(z,-1,axis=0)-np.roll(z,1,axis=0))*s
    normal=np.stack([-gx,gy,np.ones_like(z)],2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    tile(name+'_N',127.5*(1+normal))


def procedural():
    rng=np.random.default_rng(41823)
    n=1024
    y,x=np.indices((n,n))
    def noisy(sigma,contrast):
        a=gaussian_filter(rng.standard_normal((n,n)),sigma,mode='wrap')
        return a*(contrast/a.std())
    def img(color,noise):
        return np.frombuffer(bytes.fromhex(color),np.uint8)+noise[:,:,None]
    # Chiselled stone cladding with a very shallow reveal at each joint.
    for name,color,dx,dy in [('ashlar','dfd9c9',256,128),('terrazzo','c8bcac',128,128),
                             ('panel','b4b7b1',256,256)]:
        d=np.minimum(np.minimum(x%dx,dx-x%dx),np.minimum(y%dy,dy-y%dy))
        lines=(d==0)*.8+(d==1)*.23
        noise=noisy(.38,5.7)+noisy(6,1.7)+noisy(40,1.6)
        mottling=rng.normal(size=(n//dy,n//dx))[y//dy,x//dx]*3.5
        tile(name,img(color,noise+mottling-68*lines))
        detail(name,noise*.002-lines,.32)
    # Wind-driven ripples. Opposing components avoid a single repeated stripe.
    a,b=x*np.pi*2/n,y*np.pi*2/n
    ripple=(np.sin(13*a-43*b+noisy(19,1.27))+np.sin(5*a+66*b+noisy(22,1.58))*.41+
            np.sin(8*a+28*b+noisy(39,.88))*.86+noisy(23,.96)+noisy(4,.40)+noisy(8,.73))
    detail('water',ripple,.181)
    # Streaks on low-reflectance curtain glass and a quieter white render.
    dust=noisy((118,2),1.62)+noisy(3.5,.72)+noisy(47,.86)
    detail('glass',noisy(29,1),.066)
    tile('glass',img('294653',dust))
    tile('plaster',img('e4dfd2',noisy(.71,5.1)+noisy(13,1.1)+noisy(64,2.32)))
    tile('roof',img('a09e95',noisy(2,5.48)+noisy(17,3.72)+noisy(65,4.71)
                    -39*((x%128)==0)-35*((y%512)==0)))
    # Canopy interior and a hand-built alpha-cut branch for the outer sprays.
    a=noisy(2.5,17)+noisy(11,16)+noisy(33,15)+noisy(1.2,9)
    tile('foliage',img('748d43',a))
    detail('foliage',gaussian_filter(a,.7,mode='wrap'),.031)


def build(folder):
    OUT.mkdir(parents=True,exist_ok=True)
    data=json.loads((folder/'textures.json').read_bytes())
    with (OUT/'provenance.csv').open('w',encoding='utf-8-sig',newline='') as f:
        log=csv.writer(f)
        log.writerow(['构件材质','资源与作者','许可','来源','通道','原图 SHA-256','下载地址'])
        for name,key,target,k,u in PAIRS:
            meta=json.loads((folder/(key+'.json')).read_bytes())
            for source in ['Diffuse','nor_gl']:
                filename=folder/(key+'_'+source+'.jpg')
                img=np.asarray(Image.open(filename).convert('RGB'),float)
                assert img.shape[:2]==(1024,1024)
                entry=meta[source]['1k']['jpg']
                raw=filename.read_bytes()
                assert len(raw)==entry['size']
                log.writerow([name,data[key]['name']+' · '+' / '.join(data[key]['authors']),
                     'CC0 1.0','https://polyhaven.com/a/'+key,source,
                     hashlib.sha256(raw).hexdigest(),entry['url']])
                if source=='Diffuse':
                    img-=img.mean(axis=(0,1))
                    y=img.mean(axis=2,keepdims=True)
                    base=np.frombuffer(bytes.fromhex(target),np.uint8)
                    tile(name,base+y*k+(img-y)*u)
                else:
                    tile(name+'_N',img)
    procedural()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    build(p.parse_args().folder)
