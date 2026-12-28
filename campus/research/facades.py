"""Projective checks on manually identified building planes.

The intrinsic matrix is an estimate from the multi-view run. Each mark is
expressed in an uncropped reference rectangle (width specified below).
The four corners are TL, TR, BR, BL. Width-normalized ratios, not survey data.
"""
import argparse
import json
from pathlib import Path
import numpy as np

# Source IDs correspond to campus/data/photos.csv. Re-measure after a source change.
MEASUREMENTS=[
    ('Gate','YL4-01',715,'两柱中心距 / 高',[(282,152),(449,152),(464,349),(270,348)]),
    ('Gate','YL1-01',715,'两柱中心距 / 高',[(232,96),(491,96),(547,431),(165,431)]),
    ('Memorial','YL1-08',755,'门楼砖墙 / 檐下至门槛',[(273,133),(472,133),(506,486),(243,486)]),
    ('Memorial','YL5-09',755,'门楼砖墙 / 檐下至门槛',[(306,151),(461,151),(504,447),(255,447)]),
    ('Peace','YL5-06',643,'门楼砖墙 / 檐下至门槛',[(262,123),(396,123),(420,358),(239,358)]),
    ('Avenue','YL1-04',899,'两翼外缘 / 顶端至五道窗带下缘',[(90,166),(800,166),(823,452),(66,452)]),
    ('Avenue','YL3-08',899,'两翼外缘 / 顶端至五道窗带下缘',[(300,303),(675,300),(676,450),(302,452)]),
    ('Avenue','YL3-08',899,'主楼外缘 / 最高点至前坪',[(300,252),(675,250),(677,488),(302,491)]),
]


# The front edge of the canopy is not in the plane of the brick wall.
# Read the wall itself, extrapolating the partially hidden lower corners.
MINING_WALLS=[
    ('Mining','ZMINH-04',831,'门楼外墙 / 檐下至室外墙脚',[(183,77),(614,77),(690,572),(118,579)]),
    ('Mining','ZMINH-08',831,'门楼外墙 / 檐下至室外墙脚',[(411,160),(759,85),(811,539),(395,506)]),
    ('Mining','ZMINH-15',831,'门楼外墙 / 檐下至室外墙脚',[(441,87),(769,88),(809,454),(433,460)]),
]


def properties(k,quad):
    rays=np.column_stack((quad,np.ones(4)))@np.linalg.inv(k).T
    # For a rectangle the diagonal midpoints coincide. Estimate the four
    # ray depths up to a common scale, then check the resulting corner angle.
    slopes=np.linalg.svd((rays*np.array([[1],[-1],[1],[-1]])).T)[-1][-1]
    pt=rays*(slopes/np.mean(slopes))[:,None]
    assert pt[:,2].min()>0
    a=pt[1]-pt[0]
    b=pt[3]-pt[0]
    r=np.linalg.norm(b)/np.linalg.norm(a)
    skew=np.rad2deg(np.arccos(np.clip(np.dot(a,b)/np.linalg.norm(a)/np.linalg.norm(b),-1,1)))
    return r,skew,pt[:,2]


def study(folder,measurements=MEASUREMENTS):
    fits=[]
    for scene,key,w,kind,quad in measurements:
        with np.load(folder/(scene+'.npz')) as a:
            j=list(map(str.upper,a['names'])).index(key+'.JPG')
            xy=np.array(quad,dtype=float)*a['original'][j,0]/w
            k=a['K_original'][j]
            r,skew,z=properties(k,xy)
            ratios=[]
            for mult in [.85,1,1.15]:
                tmp=k.copy()
                tmp[:2,:2]*=mult
                ratios.append(properties(tmp,xy)[0])
            # Estimate the depth trend on the four edges, avoiding the sky.
            crop=a['input_scale'][j]
            offset=xy.mean(axis=0)*.15+.85*xy
            uv=np.rint(offset@crop[:2,:2].T+crop[:2,2]).astype(int)
            depth=a['depth'][j]
            yy,xx=depth.shape
            z_ai=np.array([np.median(depth[max(y-4,0):min(y+5,yy),max(x-4,0):min(x+5,xx)])
                           for x,y in uv])
            delta=np.abs(z_ai/z_ai.mean()-(z*.85+.15))
        item=dict(group=scene,photo=key,reference=kind,vertical_per_horizontal=round(float(r),3),
                  f_sensitivity=np.round([min(ratios),max(ratios)],3).tolist(),
                  corner_deg=round(float(skew),1),relative_depth_disagreement=round(float(delta.mean()),3))
        fits.append(item)
        print(key,kind,item['vertical_per_horizontal'],item['f_sensitivity'],
              item['corner_deg'],item['relative_depth_disagreement'])
    return fits


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('depth',type=Path)
    p.add_argument('--save',type=Path)
    p.add_argument('--mining',action='store_true')
    args=p.parse_args()
    fits=study(args.depth,MINING_WALLS if args.mining else MEASUREMENTS)
    if args.save:
        args.save.write_text(json.dumps(fits,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
