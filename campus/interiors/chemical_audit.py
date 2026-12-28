"""Inspect the repaired building in the exported GLB."""
import numpy as np
from . import chemical_plan as p
from .audit import Faces


def point(x,y,z):
    c,s=np.cos(p.A),np.sin(p.A)
    return p.ORIGIN[0]+c*x-s*y,p.ORIGIN[1]+s*x+c*y,p.BASE+z


def inspect(g,props):
    owner='way/'+str(p.OWNER)
    samples=steps=0
    error=0.
    allids=[i for i,e in enumerate(props)if e.get('parent_osm')==owner]
    for n,z in enumerate(p.LEVELS[:3],1):
        ids=[i for i in allids if props[i].get('storey') in (n,n+1)and not props[i].get('family')]
        test=[point(x,y,z)for x in np.arange(-36,36.01,.4)for y in (-1.41,-.98,-.55)]
        samples+=len(test)
        error=max(error,Faces(g,ids).inspect(test,clearance=1.93))
        if n==3:continue
        test=[]
        for x in p.STAIRS:
            for j in range(13):
                y=3.21+3.9*(j+.5)/13
                h=z+p.R*(j+1)/13
                test.append(point(x-1.4075,y,h))
                test.append(point(x+1.4075,10.32-y,h+p.R))
            test.extend(point(x+u,7.91,z+p.R)for u in(-1.5,0,1.5))
        steps+=len(test)
        error=max(error,Faces(g,ids).inspect(test,clearance=1.93))
    parts=[e for e in props if e.get('osm')==owner]
    assert len(parts)==1 and parts[0]['floors']=='3'
    return dict(occupied_floors=3,source_storey_m=4.25,source_height_m=13.68,
                corridor_samples=samples,stair_samples=steps,max_delta_m=round(error,6))
