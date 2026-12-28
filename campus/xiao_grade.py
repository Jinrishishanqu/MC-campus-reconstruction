"""XDCAD relative surfaces. Keep the surveyed project separate from design grades."""
import numpy as np
from scipy.ndimage import distance_transform_edt,map_coordinates

# All offsets in scene metres above the common 35 m datum. The walkways
# linking four wings are level. Perimeter readings range from 34.20 to 34.85.
TEACH=-.58
SMART_GRADE=.30
PADS={**dict.fromkeys((382786880,382796822,382796818,381902395,1253896187,1253896188),TEACH),
      1546451604:-.35,381902397:-.25,382786879:.53,
      382863604:1.52,382873103:1.35,272333087:-1.20}


def fade(q):
    w=np.clip(q,0.,1.)
    return w*w*(3.-2.*w)


def interpolate(x,y,data):
    coords=[(y-data['y0'])/data['step'],(x-data['x0'])/data['step']]
    support=np.asarray(data['support'])
    h=map_coordinates(np.asarray(data['metres'])*support,coords,order=1)
    w=map_coordinates(support,coords,order=1)
    return h/np.maximum(w,1.e-7),w


def restore(grid,x,y,xx,step,data):
    # Fade at adjacent campuses. Keep a road tie along the shared boundary.
    edge=fade(.5+(distance_transform_edt(xx)-distance_transform_edt(~xx))*step/42.)
    overview,w=interpolate(x,y,data['overview'])
    trust=edge*fade(w/.51)
    grid+=(overview-grid)*trust
    # The stronger local surface ends before the cut along Houhu Road.
    # Never smear its upper landings down across the opening.
    sw,v=interpolate(x,y,data['dormitory'])
    weight=edge*fade(v/.53)*fade((-x-380.)/22.)
    grid+=(sw-grid)*weight
    return trust,weight

def cut_grades(grid,X,Y):
    # 57C9 at Yudai and Jinjiang: 38.91 (33.85). Nearby single upper
    # arrows are around 37, the lower approach has two 34.00 marks. The
    # high pair farther west disagrees with the mapped at-grade junction.
    # Keep that junction and estimate its height from the uphill shoulders.
    x=np.array([-872,-833,-811,-715,-635,-601,-574,-511,-482,-385,-320])
    mask=(X>-873)&(X<-319)&(Y>-347)&(Y<-220)
    u,v=X[mask],Y[mask]
    axis=-280-.045*(u+810)
    z=np.interp(u,x,[5.53,3.64,2.7,2.82,3.74,3.91,3.64,2.42,2.00,.48,.22])
    amount=fade((39-abs(v-axis))/25)*fade((u+873)/27)*fade((-320-u)/62)
    grid[mask]+=(z-grid[mask])*amount
    # Ease the two turning lanes at the western edge of the background.
    bend=fade((-u-805)/27)*fade((44-abs(v+280))/18)
    z0=np.interp(u,[-880,-855,-810],[5.32,4.73,2.71])
    grid[mask]+=(z0-grid[mask])*bend*fade((u+873)/13)
    # At the two portals, blend only down the road entering the cut.
    # The through lanes of Jinjiang stay high above it.
    for centre,side,outer in [(264.,1.,216.),(315.,-1.,370.)]:
        s=-v
        p=(s-centre)*side
        offset=abs(u+595.5+(s-264)*.276)
        weight=fade((19-offset)/11)*fade((-p-1)/18)*fade((s-outer)*side/20)
        h=np.interp(s,[216,240,264,315,328,352,370],[-.53,-.84,-1.07,-1.08,-.80,.22,.85])
        grid[mask]+=(h-grid[mask])*weight
    # Seat a continuous slab across the depression. Feather its retaining
    # walls along the open part without changing the lower lane.
    roof=fade((33-abs(u+595.5+(s-264)*.276))/17)*fade((s-243)/18)*fade((337-s)/18)
    grid[mask]+=(z-grid[mask])*roof
    spur=fade((15-abs(u+635+(s-292)*.1))/10)*fade((s-282)/16)*fade((375-s)/18)
    grade=np.interp(s,[292,354,375],[3.74,1.52,1.43])
    grid[mask]+=(grade-grid[mask])*spur

    # The second crossing has three distinct filled caps. Text positions
    # in the local spot survey match both open road and cap surfaces.
    mask=(X>-424)&(X<-308)&(Y>-840)&(Y<-320)
    u,v=X[mask],Y[mask]
    s=-v
    road=abs(u+361+(s-536)*.028)
    for a,b,z in ((507,536,2.19),(565,600,2.44),(630,665,2.33)):
        blend=fade((45-road)/33)*fade((s-a+15)/14)*fade((b-s+15)/14)
        grid[mask]+=(z-grid[mask])*blend
    # Road beyond the campus edge is visible in the open ends of the cut.
    h=np.interp(s,[320,389,449,476,729,753,769,810,840],
                [.16,-.21,-2.34,-3.4,-3.13,-2.62,-2.05,-.84,-.4])
    amount=fade((26-road)/15)*np.maximum(fade((492-s)/27),fade((s-713)/21))
    grid[mask]+=(h-grid[mask])*amount*fade((s-320)/49)*fade((840-s)/36)
