"""Two inserts from the Lunan drawings, registered in local metres.

The numbers here describe a model. Road heights interpolate nearby marks,
not longitudinal survey stations. Only the round numbers for the local
terrain are versioned. Do not project this surface onto other campuses.
"""
from dataclasses import dataclass
from math import cos,sin
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree
import lunan_eight as eight


PADS={382786877:4.12,381465646:5.36,382869894:5.27,1536430952:5.27,
      1536430953:5.27,1536430951:5.18,382869900:3.11,382869895:5.16,
      382863608:3.10,382863582:5.14,383029265:5.15,381465683:3.32,
      155469202:2.78,279349826:2.48,381465661:1.83}
FIELD=.5
# Distinguish heights annotated at the roof, eaves and parapet.
# For South 1 and 2 use the larger (parapet) mark above the entrance.
PADS.update(eight.PADS)

STOREYS={382869900:(3,13.73),382869895:(3,14.01),382863582:(7,23.36)}


@dataclass(frozen=True)
class Flight:
    x:float
    y:float
    angle:float
    width:float
    length:float
    treads:int
    top:float
    bottom:float

    def xy(self,u,v):
        return self.x+u*cos(self.angle)-v*sin(self.angle),self.y+u*sin(self.angle)+v*cos(self.angle)

    def uv(self,x,y):
        dx,dy=x-self.x,y-self.y
        return dx*cos(self.angle)+dy*sin(self.angle),dy*cos(self.angle)-dx*sin(self.angle)


COURT=Flight(-312.96,655.59,-.0275,2.84,9.96,20,3.358,FIELD+.112)
# Nine graphic intervals are insufficient to span the adjacent platforms
# with conventional risers. Preserve surveyed extent, infer twelve treads.
DORM=Flight(-232.97,606.875,.0937,12.90,4.314,12,5.124,3.169)
TWIN=(Flight(-384.635,701.145,.092,3.80,3.48,6,5.01,4.114),
      Flight(-377.72,701.56,.08,3.89,3.69,6,5.01,4.114))
HALL=Flight(-382.21,713.34,3.248,4.70,5.33,6,4.822,4.114)
FLIGHTS=(COURT,DORM,*TWIN,HALL)
NORTH=[500,543,580,610,635,654,674,691,698,723,743,760,774,795,821]
LEVEL=[5.31,5.38,5.07,4.60,3.88,3.43,3.49,3.47,3.52,3.78,4.01,4.16,4.22,5.13,6.26]


def lanes(roads):
    """Keep the map junctions. The line through the dormitory retaining
    wall is a lower pedestrian apron in the terrain insert. Connect it
    to the service street at the lower level on the north side of No. 5."""
    for c,i,g,p in roads:
        if c=='LN' and i==1183961761:
            g=sh.LineString([(-264.3,640.5),(-260.15,639.9),(-256.7,615.1),
                             (-255,613.1),(-252,612.8),(-234,614.04),(-187,618.93)])
            p=dict(p,highway='footway',source='S58CAD / OSM')
        if c=='LN':g,p=eight.lane(i,g,p)
        yield c,i,g,p


def arrange(grid,X,Y,roads):
    """Blend the two northbound roads and the turn below First Teaching
    Building into the grid before restoring the narrow retaining edges."""
    for i,axis,xs,zs in [
        (153194334,0,[-445,-428,-412,-386,-374,-350,-324],[6.41,6.41,6.33,5.25,4.05,3.81,3.50]),
        (153186087,1,[495,502,534,563,575],[3.83,4.21,4.92,5.12,5.16]),
        (153186089,0,[-426,-401,-392,-364,-355,-321,-313],[2.34,2.51,3.34,5.03,5.16,5.11,5.09]),
        (1536430956,0,[-320,-313,-298,-266],[3.42,3.4,3.44,3.34]),
        (1183961760,1,[505,560,591,608,618,632,641,657],[4.0,4.13,5.0,5.16,4.8,3.58,3.21,3.34]),
        # Interpolated approaches to the north of the track: the lake
        # margin and the old stadium occupy different terraces.
        (153188820,0,[-376,-355,-307,-277,-252,-232,-214,-182,-151],
                     [6.28,6.63,6.19,5.25,3.63,2.51,2.91,5.38,6.24]),
        (1032449149,1,[829,855,870,899,943,980],[3.63,6.22,7.09,8.35,9.69,10.4]),
        (153188828,1,NORTH,LEVEL),
        (153188834,1,[805,818,831],[4.88,5.73,6.31])]:
        line=next(g for c,key,g,p in roads if key==i and c=='LN')
        r=sh.intersects_xy(line.buffer(13.),X,Y)
        samples=sh.get_coordinates(sh.segmentize(line,.69))
        d,j=cKDTree(samples).query(np.c_[X[r],Y[r]])
        target=np.interp(samples[j,axis],xs,zs)
        a=ease((13-d)/9.15)
        if i==1032449149:a*=ease((973-Y[r])/34)
        grid[r]+=(target-grid[r])*a

    # The parking rows on both sides of the entrance lane are on the
    # same crossfall. Ramp to the roundabout past the last parked wheels.
    a=np.radians(4.7)
    region=(X>-423)&(X<-361)&(Y>764)&(Y<820)
    dx=X[region]+388.94
    dy=Y[region]-752.85
    u=dx*cos(a)+dy*sin(a)+.57
    v=dy*cos(a)-dx*sin(a)
    strength=ease((20-abs(u))/6)*ease((v-15)/8)*ease((61-v)/8)
    target=PADS[382786877]+np.clip(v-23,0,34)*.0207
    grid[region]+=(target-grid[region])*strength


def ease(s):
    a=np.clip(s,0,1)
    return a*a*(3-2*a)


def graded(x,y,height,court_edge):
    """Evaluate sub-grid banks and the two stair recesses in local axes."""
    scalar=np.isscalar(height)
    if scalar and not (-403<x<-178 and 577<y<813):return height
    if not scalar:
        hit=(x>-403)&(x<-178)&(y>577)&(y<813)
        if not hit.any():return height
        x,y=[v[hit] for v in np.broadcast_arrays(x,y)]
        h=height[hit]
    else:h=height
    cx,west,z=court_edge(y)
    fade=ease((y-625)/29)*ease((813-y)/24)
    # Hold a continuous level along the west side of the sports pitches,
    # but leave the 3.25 m road shoulder on the upper terrace.
    fade*=ease((x-cx+11)/7)*ease((-298-x)/11)
    ratio=np.clip((x-cx-3.25)/np.maximum(.75,west-cx-3.25),0,1)
    ratio*=ease((y-654.8)/11)
    target=z+(FIELD-z)*ratio
    h=h+(target-h)*fade
    street=ease((x+381)/10)*ease((cx-x)/2.8)*ease((8-abs(y-698.06-.069*(x+324.73)))/4)
    road=np.interp(x,[-381,-374,-350,-324],[4.76,4.05,3.81,3.50])
    h=h+(road-h)*street
    u,v=COURT.uv(x,y)
    # Southern road, lower landing and footway to the first basketball court.
    mix=ease((v+9)/6)*ease((26-v)/7)*ease((u+5.1)/2.7)*ease((32-u)/23)
    f=np.clip((v-.09)/COURT.length,0,1)
    target=COURT.top-.055+np.clip(-v,0,4)*.036+(FIELD-COURT.top+.055)*f
    h=h+(target-h)*mix
    u,v=DORM.uv(x,y)
    mix=ease((v+13)/9)*ease((29-v)/11)*ease((u+27)/6)*ease((55-u)/10)
    target=5.11-2.01*ease((v-2.69)/2.18)
    h=h+(target-h)*mix
    # Two short parallel flights on the upper walk feed one wider flight
    # along the axis of the rear wing. The central run rises northward.
    u,v=TWIN[0].uv(x,y)
    mix=ease((u+8)/5)*ease((13-u)/3)*ease((v+4.3)/2.7)*ease((10-v)/2)
    h=h+(4.97-.95*ease(v/3.5)-h)*mix
    for flight in FLIGHTS:
        u,v=flight.uv(x,y)
        w=ease((flight.width/2+1.15-abs(u))/.93)*ease((v+1.65)/1.27)*ease((flight.length+1.55-v)/1.3)
        top=flight.top-.075
        bottom=flight.bottom-.106
        q=top+(bottom-top)*np.clip(v/flight.length,0,1)
        h=h+(q-h)*w
    if scalar:return float(h)
    height[hit]=h
    return height
