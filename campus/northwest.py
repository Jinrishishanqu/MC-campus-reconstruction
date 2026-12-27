"""Xiaoxiang's northern spur, formerly cut off below the Yuelu roundabout.

ATDOC I p.215 and RUNMAP constrain the broad grades, loop and green wedge.
No extension of the administrative boundary. All heights are relative to 35 m.
"""
import numpy as np
import shapely as sh
from shapely.geometry import LineString,Point

# The 36.50 apron on both sides of 毓秀楼 is legible. Other pads between
# there and the northern green are interpolated, not transcriptions of levels.
PADS={601681750:1.5,660915679:2.02,1029393717:2.02,1029393718:2.02,
      1029410057:2.02,1029410058:2.02,660915680:2.54,1029393708:2.54,1029393709:2.54}


def grade(X,Y,xx):
    """A soft patch ending at the southern limit of EXPLOT's road survey."""
    def fade(q):
        t=np.clip(q,0.,1.)
        return t*t*(3.-2*t)
    # Keep the eastern shoulder lower, along Qingshui Road. The public
    # crossroads east of the geology block is labelled about 36.4.
    y=[200,355,413,450,592,706,810,860,920,975,1030,1070]
    west=np.interp(Y,y,[0,.32,1.32,1.5,1.8,2.16,2.6,2.99,3.21,4.04,5.19,6.6])
    east=np.interp(Y,y,[0,.24,.71,.77,.89,1.04,1.75,2.51,3.06,3.92,5.16,6.6])
    edge=X+817.+.093*(Y-406)
    target=west+fade((edge+4)/46)*(east-west)
    weight=fade((Y-308)/111)*fade((1050-Y)/58)
    weight*=fade((X+1010)/59)*fade((78-edge)/34)
    # Do not carry the project values east into the Shenghua dormitories.
    weight*=np.where(xx,1,fade((41-edge)/24))
    # The road curves past the eastern grass strip of the second field.
    # Keep this transition above the sporting pond's bank. To the west the
    # service lane climbs along the field, below the Yuxiu entry platform.
    span=fade((Y-187)/57)*fade((437-Y)/70)*fade((X+957)/54)*fade((-558-X)/115)
    apron=np.interp(Y,[202,309,360,415],[0,.12,.21,.88])
    w=span*(1-weight)
    return (target*weight+apron*w)/np.maximum(weight+w,1.e-8),weight+w


def commons(roads,border):
    """Fill the wedge bounded by the two roads south of the rotary.

    The cross-segment lies under the old campus or the road shoulder.
    The secondary turn lane still takes precedence over the lawn.
    """
    lanes={i:g for c,i,g,p in roads if i in (153183466,1030743554)}
    edges=[*lanes.values(),LineString([(-1010,911),(-806,911)])]
    cells=sh.polygonize(sh.get_parts(sh.node(sh.union_all(edges))))
    patch=next(g for g in sh.get_parts(cells) if g.contains(Point(-891,968)))
    return patch.difference(border)


def routes(features):
    """Trace the northern leg of the loop shared by the plan and RUNMAP."""
    x0,y0=features[660915685].coords[0]
    lane=features[660915683]
    idx=list(lane.coords).index((x0,y0))
    assert idx==4
    return LineString(list(lane.coords)[:idx+2]),LineString(list(lane.coords)[idx+1:])


def access(features):
    """Tie the existing mapped loop to front courts and entrance steps."""
    yuxiu=features[601681750]
    paths=[LineString(coords).buffer(w/2,quad_segs=3) for w,coords in [
        (4.7,[(-876,497),(-874,483)]),
        (4.0,[(-814,413),(-836,430),(-843,432)]),
        (3.4,[(-908,406),(-895,391)]),
        (3.3,[(-937,433),(-916,445),(-894,448),(-882,444)]),
        (4.1,[(-854,785),(-860,785)]),
        (4.2,[(-909,662),(-897,665),(-882,659)]),
        (3.9,[(-907,640),(-886,643),(-862,642)]),
        (3.6,[(-858,634),(-857,642)]),
        (3.4,[(-858,678),(-858,665)])]]
    aprons=[yuxiu.buffer(3.9,join_style=2).difference(yuxiu),
            sh.box(-861,776,-847,796),sh.box(-869,648,-854,666)]
    buildings=sh.union_all([features[i] for i in PADS])
    # The paved walk separating the long sides of the outdoor courts is
    # visible in xx5-07 and xx5-09. Keep the connection to the main road.
    paths.extend([LineString(xy).buffer(w/2,quad_segs=3) for w,xy in [
        (5.2,[(-848,201),(-840,195.4),(-701,195.7),(-685,195.7),(-668,195.8)]),
        (3.1,[(-838,195.6),(-838,231.3),(-849,234)]),
        (3.8,[(-845,227),(-837,233),(-718,232),(-693,229),(-677,221)]),
        (4.2,[(-825,194),(-825,137),(-824,97),(-817,85)]),
        (3.6,[(-779,195),(-779,93)]),
        (4.2,[(-719,195),(-719,93)]),
        (4.2,[(-823,92.8),(-662,92.8),(-628,92.8),(-603,90)]),
        (3.3,[(-683,194),(-681,134),(-670,130),(-649,134)]),
        (3.3,[(-663,126),(-646,131),(-632,114)])]])
    return [p.difference(buildings) for p in paths],[p.difference(buildings) for p in aprons]
