"""Check the paved routes of this batch against the actual export."""
import numpy as np
import shapely as sh
from shapely.geometry import Point
from lunan import eight
import lunan_cycle as cycle
from interiors import chemical_plan as chem


def inspect(surface):
    results={}
    for name,line,width in [('Cycle',cycle.RIDE,.85),('EightRoad',eight.ROAD,.85),
                            ('EightParking',eight.RACK,.65)]:
        count=0;peak=0.
        for side in (-width,0,width):
            path=line.offset_curve(side)
            d=np.linspace(.24,path.length-.24,1+int(path.length/.30))
            xy=sh.get_coordinates(sh.line_interpolate_point(path,d))
            z=surface.query(xy,['site'],paved=True)
            assert np.isfinite(z).all(),(name,side,xy[~np.isfinite(z)][:3])
            peak=max(peak,float(np.max(abs(np.diff(z)))))
            count+=len(z)
        assert peak<.06,(name,peak)
        results[name]=dict(paved_samples=count,max_sample_jump_m=round(peak,4))
    assert len(eight.STALLS)==54 and cycle.PARK.distance(cycle.RIDE)>3.
    # No terrain triangles may cut through the newly reconstructed corridor.
    c,s=np.cos(chem.A),np.sin(chem.A)
    xy=np.array([[chem.ORIGIN[0]+c*x+s*.95,chem.ORIGIN[1]+s*x-c*.95]for x in np.arange(-34,35,2)])
    z=surface.query(xy,['site'])
    assert not (z>chem.BASE-.16).any(),z
    return dict(routes=results,drawing_stalls=54,chemistry_floor_checks=len(z))
