"""Geoscience court. Road alignments and design elevations from XDCAD.

Keep coordinates in earth_plan axes only on this block. At the south edge
return to the mapped line, preserving connections further down the loop.
"""
from math import cos,pi,sin
import numpy as np
import shapely as sh
from shapely.geometry import box, LineString, Point

from interiors import earth_plan as g

SIDE,ROW,LINK=660915683,660915685,1029393719
ROAD=g.P['road']
W,E=ROAD['129E'][1],ROAD['129E'][0]
M=(45.16,-18.018)
V=ROAD['1476'][0]
H=ROAD['139C'][0]
N=ROAD['1295'][1]
A=ROAD['1295'][0]
U=ROAD['1297'][0]


def align(features):
    def loc(v):
        return g.point(*v)[:2]
    # No northward extension into the unbuilt parts of the background
    # drawing. Round the junction where the mapped lane returns west.
    ne=[(94.01+9.08*cos(t),94.025+9.08*sin(t))
        for t in np.linspace(-.13,pi/2,13)]
    x,y,r=g.P['turn']
    nw=[(x+r*cos(t),y+r*sin(t)) for t in np.linspace(pi/2,pi+.0404,18)[1:-1]]
    old=list(features[SIDE].coords)
    assert len(old)==27 and tuple(old[4])==features[ROW].coords[0]
    bend=[E,(98.805,35.74),V,H,*ne,A,*nw,U,W]
    points=old[:4]+[loc(v) for v in bend]+old[16:]
    link=list(features[LINK].coords)
    assert len(link)==19 and link[0]==features[ROW].coords[1]
    # Preserve the connection to the narrower lane under the link bridge.
    return {SIDE:(LineString(points),7.),ROW:(LineString([loc(v) for v in (E,M,W)]),7.),
            LINK:(LineString([loc(M),loc((45.75,-30.55)),*link[1:]]),4.)}


def halves(features):
    loop=list(align(features)[SIDE][0].coords)
    i=loop.index(g.point(*V)[:2])+1
    return LineString(loop[:i+1]),LineString(loop[i:])


def cross():
    return g.world(LineString([W,M,E]))


def yard():
    return g.world(LineString([(46.6,21.84),(48.5,26.313),(48.5,34.2),(51.225,39.51),(51.225,52.19)]))


def footprints():
    # The paving diagram cuts two planted islands out of the inner court.
    # Make the forecourt and the approach runs separate from the road surface.
    patio=box(0,20.56,82.6,53.7).difference(sh.union_all(g.SHRUBS))
    north=sh.Polygon([(27,70.5),(64.,70.5),(65,83),(53.95,87.83),(53.95,93.3),
                      (35.1,93.3),(35.1,79.),(27.,76.8)])
    patch=Point(45.1,86.3).buffer(4.38,quad_segs=20)
    walks=[box(-2.7,74.2,41.,76.6),box(7.28,70.4,10.3,76),
           box(-13.6,78.91,9.8,86.41),box(40.56,88.,43.43,104.4),
           box(47.68,88.,50.55,104.4),box(-4.24,-4,1.7,15.4),
           box(-10.3,4.2,-3.3,9.2),box(-8,22.1,15.,25.58),
           box(-10.4,48.,15,51.2),box(-13.,59.64,2.,63.9),
           box(8.,-18.9,13.,.6),box(43.9,-18.4,49.,.3),box(40.2,-5.2,52.8,.3)]
    aprons=[patio,north.difference(patch),box(89.8,53.6,99.9,75.2),
            box(6.6,-5.4,29.,-1.57)]
    return [g.world(v) for v in walks],[g.world(v.difference(g.BLOCK)) for v in aprons]


def proposed(x,y):
    """Same endpoint elevations shared by plaza, streets, walls and trees."""
    def mix(a,b,t):
        return a+np.clip(t,0,1)*(b-a)
    def east_x(y):
        return np.interp(y,[V[1],H[1],N[1]],[V[0],H[0],N[0]])
    west_x=np.interp(y,[W[1],U[1]],[W[0],U[0]])
    ew=np.interp(y,[E[1],35.74,N[1]],[1.20,1.90,2.80])
    ww=np.interp(y,[W[1],U[1],A[1]],[1.20,2.10,2.20])
    # South arms meet at the 36.60 grade. The record does not state
    # vertical curves, crossfall or as-built elevations between arrows.
    row=np.interp(x,[W[0],M[0],E[0]],[1.20,1.60,1.20])
    crown=np.interp(x,[A[0],48.85,N[0]],[2.20,2.50,2.80])
    court=np.interp(y,[-5.5,21.91,34.,40.75,52.1,76.63],[1.977,2.,2.293,2.293,2.60,2.60])
    north=np.interp(x,[6.,9.66,29,41.2,50.17,87.],[2.24,2.277,2.407,2.60,2.60,2.664])
    pad=mix(court,north,(y-76.63)/2.27)
    pad=mix(pad,crown,(y-87.43)/12.11)
    pad=mix(row,pad,(y+14.43)/8.93)
    # The east door is pulled back from the building line. Three steps
    # meet a level pad and the side paving blends down to the carriageway.
    east=mix(ew,2.39,np.clip((y-49.)/6.,0.,1.)*np.clip((80.-y)/6.,0.,1.))
    pad=mix(pad,east,(x-85.)/6.1)
    pad=mix(ww,pad,(x-west_x-3.47)/np.maximum(1.9,-2.71-west_x-3.47))
    pad=mix(ew,pad,(east_x(y)-3.47-x)/np.maximum(1.8,east_x(y)-96.07))
    # Keep the crowns all the way through the two intersections.
    pad=mix(pad,row, np.clip((-y-14.5)/3.51,0.,1.)*np.clip((y+27.)/6.,0.,1.))
    return mix(pad,crown,(y-97.)/5.9)


def grade(a,b,h):
    if np.ndim(h)==0:
        if not (-991<a<-814 and 677<b<861):return h
        x,y=g.local(a,b)
    else:
        mask=(a>-991)&(a<-814)&(b>677)&(b<861)
        if not np.any(mask):return h
        x,y=g.local(np.broadcast_to(a,mask.shape)[mask],np.broadcast_to(b,mask.shape)[mask])
    # Blend well outside the carriageway. The road to the west is a
    # different centre line in the drawing and has a separate grade.
    weight=np.clip(np.minimum.reduce([(x+22.)/5.,(121.-x)/11.,(y+30.)/8.,(118.-y)/10.]),0,1)
    weight=weight**2*(3-2*weight)
    target=proposed(x,y)
    if np.ndim(h)==0:return h+(target-h)*weight
    result=h.copy()
    result[mask]+=weight*(target-h[mask])
    return result
