"""West approach to the Lunan roundabout.

Two map centrelines describe paired directions, diverging only near the
roundabout. JJWP1113 gives one 400 m road and a pavement. The section,
longitudinal profile and the pocket garden layout are interpretations.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
import shapely as sh
from shapely.geometry import LineString, Point
from shapely.ops import substring


PAIR = {381465650, 1007901289, 1032449160}
RING = 153188834
HALF = 3.68
PARK = LineString([(-565.85, 778.36), (-565.85, 745.2), (-566.1, 731.5),
                   (-564, 714), (-534, 713), (-534, 721.62)])
# East and west paths approach the two existing north-south service lanes.
SPURS = [
    (2.58, [(-565.9, 744), (-573, 743), (-581.7, 739.2),
            (-591.7, 737.7), (-615.3, 736.5), (-641.8, 736.5), (-680.2, 736.3)]),
    (2.48, [(-583, 738.8), (-590.4, 733.3), (-591, 730.5),
            (-590.3, 728.4), (-584, 726.8), (-574, 727.5), (-566, 732)]),
    (2.35, [(-581.9, 739.1), (-583, 745.3), (-581, 747.5), (-566, 750)]),
    (2.35, [(-572.5, 743.2), (-574.3, 737.5), (-574, 727.6)]),
    (2.56, [(-568.45, 716), (-570.0, 704), (-572.4, 698)]),
    (2.75, [(-763, 759.6), (-777.7, 760), (-779.7, 778.9), (-778.8, 799.2)]),
    (2.57, [(-780.3, 748.7), (-775, 722.6), (-770.6, 719), (-766.4, 719)]),
    (2.58, [(-444.4, 761), (-446, 775.2), (-446.9, 788.3)]),
    (2.66, [(-520.2, 773.4), (-519, 760.1), (-516.7, 752.6)])
]


def smooth(v):
    v = np.clip(v, 0., 1.)
    return v*v*(3-2*v)


def road(line, radius):
    return line.buffer(radius, quad_segs=6)


def y_at(line, x):
    pts = np.asarray(line.coords)
    assert np.all(np.diff(pts[:, 0]) > 0)
    return np.interp(x, *pts.T)


class Approach:
    def __init__(self, segments):
        parts = {(c, i): g for c, i, g, p in segments}

        def route(*keys):
            return sh.line_merge(sh.MultiLineString([parts[key] for key in keys]), directed=True)

        self.east = route(('LINK', 1032449160), ('LN', 1032449160))
        self.west = sh.reverse(route(('LN', 1007901289), ('LN', 381465650), ('LINK', 381465650)))
        self.ring = parts['LN', RING]
        # Cross the east carriageway centre line of Qingshui Road. Retain
        # the map segment in the junction, but measure from the east kerb.
        q = parts['LINK', 153183465]
        east_edge = q.offset_curve(-4.45)
        self.traces = []
        for f in (self.east, self.west):
            hit = f.intersection(east_edge)
            self.traces.append(substring(f, f.project(hit), f.length))
        split = -476.
        x = np.unique(np.r_[sh.get_coordinates([self.east, self.west])[:, 0], split])
        x = x[x <= split]
        self.mid = LineString(np.c_[x, .5*(y_at(self.east, x)+y_at(self.west, x))])
        self.arms = []
        for f in (self.east, self.west):
            pt = Point(split-6, y_at(f, split-6))
            self.arms.append(substring(f, f.project(pt), f.length))
        # Keep separate lanes, not a filled triangle, at the two ring entries.
        self.asphalt = sh.union_all([road(self.mid, HALF)] + [road(f, 2.02) for f in self.arms])
        self.asphalt = self.asphalt.buffer(.95, quad_segs=5).buffer(-.95, quad_segs=5)
        self.circle = road(self.ring, 2.95)
        self.junction = self.asphalt.union(self.circle)
        self.island = sh.Polygon(self.ring).buffer(-2.95)
        self.triangle = max((sh.Polygon(r) for r in self.junction.interiors
                             if not sh.Polygon(r).covers(self.island.centroid)), key=lambda g:g.area)
        border = self.junction.union(self.island).union(self.triangle)
        self.outer = border
        # At the north and east connections merge into the existing pavement.
        self.pavement = border.buffer(2.58).difference(border).intersection(
            sh.box(-791.6, 700, -394.1, 832))
        self.walks = sh.union_all([self.pavement, road(PARK, 2.1)] +
                                   [road(LineString(xy), w/2) for w, xy in SPURS])
        self.seats = sh.union_all([Point(x, y).buffer(r) for x, y, r in
                                   [(-582, 739, 4.3), (-573.6, 732.3, 3.17), (-564.9, 762, 3.35)]])
        self.garden = sh.Polygon([(-600, 725.25), (-572.1, 725.25), (-570, 712),
                                  (-562.2, 714), (-562.2, 748), (-548, 751.5),
                                  (-548, 770), (-575.2, 770), (-575.2, 748.4), (-600, 747.9)])
        self.fine = sh.union_all([border.buffer(5), self.garden, self.walks.buffer(1)])
        self.hill = substring(parts['LN', 1032449158], 0, 70)

    def grade(self, grid, X, Y, pads):
        """Preserve pad and ring connections. Constrain the *shared*
        cross-section, so two close centrelines do not create a ridge."""
        zone = self.fine.buffer(12).union(self.hill.buffer(11))
        region = sh.intersects_xy(zone, X, Y)
        x, y = X[region], Y[region]
        points = sh.points(x, y)
        keep = sh.union_all([e.shape for e in pads if zone.intersects(e.shape)])
        room = smooth(sh.distance(points, keep)/3.2)
        bed = grid[region]
        ring = 5.56 + .052*(y-818)
        park = 6.77 + .026*np.clip(y-725, 0., 52.) + .63*smooth((y-744)/32.)
        v = smooth((9-sh.distance(points, self.garden))/8) * room
        bed += (park-bed)*v
        profile = PchipInterpolator(
            [-804, -795, -757, -734, -707, -685, -648, -613, -569, -551, -520,
             -495, -471, -440, -424, -406, -386],
            [1.74, 1.92, 3.93, 4.11, 4.61, 5.86, 7.94, 8.46, 8.79, 8.81, 8.36,
             7.58, 6.64, 5.46, 5.19, 5.17, 5.13])
        # A small crossfall and separate approaches over the planted island.
        dy = y-y_at(self.east, x)
        span = np.maximum(y_at(self.west, x)-y_at(self.east, x), 1.)
        level = profile(x) + .012*(dy-1.84)
        level += .65*smooth((x+479)/62)*smooth((dy-1)/span)
        v = smooth((10-sh.distance(points, self.asphalt))/6.35)
        v *= smooth((x+799)/14)*room
        bed += (level-bed)*v
        # The connector follows the gap between First Teaching and the
        # higher General Building. Join it to the mapped west walkway.
        spur = LineString(SPURS[-2][1])
        v = smooth((6.7-sh.distance(points, spur))/4)*room
        v *= smooth((y-758)/7)*smooth((790-y)/4)
        bed += (np.interp(y, [761, 774, 787], [4.5, 4.98, 5.58])-bed)*v
        # The link to the higher dorms needs a gradual transition across
        # the lane at its top, before the road turns towards the north.
        v = smooth((11-sh.distance(points, self.hill))/7.)*room
        side = np.interp(y, [777, 782, 824, 846], [8.34, 8.39, 11.58, 12.86])
        v *= smooth((853-y)/24)*smooth((y-779)/6)
        bed += (side-bed)*v
        v = smooth((10-sh.distance(points, self.circle.union(self.island)))/8)*room
        v *= smooth((835-y)/7)*smooth((y-798)/8)*smooth((-377-x)/8)
        grid[region] = bed+(ring-bed)*v

def paint(mesh, triangles, stripes, key):
    """Clip paint to actual road triangles, including every change of slope.
    A second evaluation of the height field can float over a coarser mesh."""
    paint_area = sh.union_all(stripes)
    faces = sh.polygons(triangles[:, :, :2])
    sh.prepare(paint_area)
    ids = np.flatnonzero(sh.intersects(paint_area, faces))
    patches = sh.intersection(faces[ids], paint_area)
    parts, owners = sh.get_parts(sh.constrained_delaunay_triangles(patches), return_index=True)
    keep = sh.area(parts) > 1.e-7
    facets = triangles[ids[owners[keep]]]
    xy = sh.get_coordinates(sh.orient_polygons(parts[keep])).reshape(-1, 4, 2)[:, :3]
    origin = facets[:, :1]
    n = np.cross(facets[:, 1]-facets[:, 0], facets[:, 2]-facets[:, 0])
    slope = -n[:, :2]/n[:, 2:]
    z = origin[:, :, 2]+np.einsum('ijk,ik->ij', xy-origin[:, :, :2], slope)
    vertices = np.dstack([xy, z+.004]).reshape(-1, 3)
    assert abs(sh.area(parts[keep]).sum()-paint_area.area)<.001
    mesh.add(vertices.tolist(), np.arange(len(vertices)).reshape(-1, 3).tolist(), key)


def furnish(plan, ground, roads, paths, entries, triangles):
    """Add sloping kerbs and planting clear of roads, passages and crossings."""
    from math import atan2, cos, pi, sin
    from geometry import Mesh, lines
    from fixtures import place
    from trees import plant

    refs = 'JJWP1113 / JJWP1113-03 / PY19 / OSM / TERRAIN'
    group = '13 | 北部路网与前坪'
    m = Mesh(group, '麓南 · 清水路至一教前广场', campus='LN', role='detail',
             refs=refs, west_road=True, basis='校方通车记录、路侧照片和地图双向线',
             notes='道路约 400 米。两侧人行道、分流岛、铺装宽度、灯位、标线和坡度推定。')

    def profile(mesh, curve, width, top, depth, key, step=1.27):
        # Shared end sections avoid the visible wedges between straight
        # kerb units on both tight bends of the entrance.
        for line in lines(curve):
            if line.length < .15:
                continue
            xy = sh.get_coordinates(sh.segmentize(sh.simplify(line, .016), step))
            xy = xy[np.r_[True, np.linalg.norm(np.diff(xy, axis=0), axis=1)>.002]]
            if len(xy)<2:
                continue
            d = np.diff(xy, axis=0)
            d = d/np.linalg.norm(d, axis=1)[:, None]
            v = np.vstack([d[0], d[1:]+d[:-1], d[-1]])
            closed = np.linalg.norm(xy[0]-xy[-1])<.003
            if closed:
                v[0] = v[-1] = d[-1]+d[0]
            v = v/np.maximum(np.linalg.norm(v, axis=1)[:, None], 1e-5)
            n = np.c_[-v[:, 1], v[:, 0]]*width/2
            z = ground(*xy.T)+top
            verts = np.stack([np.c_[xy-n, z-depth], np.c_[xy+n, z-depth],
                              np.c_[xy+n, z], np.c_[xy-n, z]], axis=1)
            faces = [(i+j, i+(j+1)%4, i+4+(j+1)%4, i+4+j)
                     for i in range(0, 4*(len(xy)-1), 4) for j in range(4)]
            last = len(xy)*4-4
            if not closed:
                faces.extend([(3, 2, 1, 0), (last, last+1, last+2, last+3)])
            mesh.add(verts.reshape(-1, 3).tolist(), faces, key)

    # A continuous kerb along the mapped edge would block every side street.
    # Clip against the final road union, and lower at pedestrian connections.
    crossings = [-693, -565.85, -511]
    cuts = []
    bars, dashes = [], []
    for x in crossings:
        d = plan.mid.project(Point(x, y_at(plan.mid, x)))
        c = plan.mid.interpolate(d)
        a, b = (plan.mid.interpolate(d+j) for j in (-1, 1))
        turn = atan2(b.y-a.y, b.x-a.x)
        u, v = cos(turn), sin(turn)
        def across(offset, half):
            return LineString([(c.x+u*offset-v*t, c.y+v*offset+u*t) for t in (-half, half)])
        cuts.append(across(0, 8).buffer(1.89))
        for i in range(-4, 5):
            bars.append(across(i*.382, HALF-.42).buffer(.092, cap_style=2))
    keep = plan.junction.buffer(.25).difference(sh.union_all(cuts))
    edge = roads.boundary.intersection(keep).intersection(sh.box(-790, 708, -375, 836))
    profile(m, edge, .178, .128, .243, 'edge')
    for start in np.arange(19., plan.mid.length-5, 9.35):
        stripe = substring(plan.mid, start, start+3.08)
        if not any(-4.6 < stripe.centroid.x-x < 4.6 for x in crossings+[-684, -519]):
            dashes.append(stripe.buffer(.0585, cap_style=2))
    near = triangles[(triangles[:, :, 0].min(axis=1)<-462) &
                     (triangles[:, :, 1].max(axis=1)>738) & (triangles[:, :, 1].min(axis=1)<810)]
    paint(m, near, bars, 'white')
    paint(m, near, dashes, 'lane')
    m.finish()

    gardens = Mesh(group, '麓南 · 三教西侧休闲口袋公园', campus='LN', role='detail',
                   refs='POCKET / OSM / HYN / CLH2', pocket_park=True,
                   basis='教代会确认三教西侧拆墙和公园，步道与小广场为拟合',
                   notes='座凳、树池、石缘、小径和植物种类均非竣工数据。')
    apron = paths.union(plan.seats)
    profile(gardens, apron.boundary.intersection(plan.garden.buffer(-.14)), .126, .073, .176, 'stone')
    for x, y, r in [(-582, 739, 4.02), (-573.6, 732.3, 2.95), (-564.9, 762, 3.05)]:
        profile(gardens, Point(x, y).buffer(r).boundary, .123, .012, .043, 'tile')
    for x, y, a in [(-582, 741.9, .04), (-578.98, 737.55, -1.93),
                    (-571.64, 731.3, -1.89), (-562.57, 762, -pi/2)]:
        place('LN', 'bench', (x, y, ground(x, y)), a, variant=1, west_road=True)
    gardens.finish()

    obstacles = sh.union_all([roads, apron, *[e.shape for e in entries if plan.fine.intersects(e.shape)]])
    safe = obstacles.buffer(.73)
    buildings = sh.union_all([e.shape for e in entries if plan.fine.buffer(10).intersects(e.shape)])
    used = []

    def tree(x, y, r):
        p = Point(x, y)
        if safe.intersects(p) or buildings.distance(p) < r+.61 or any(p.distance(q)<4.4 for q in used):
            return
        used.append(p)
        plant('LN', x, y, ground(x, y), r, 'street')

    for side in (-1, 1):
        row = plan.mid.offset_curve(side*8.14)
        for k, d in enumerate(np.arange(20, row.length-2, 10.92)):
            p = row.interpolate(d)
            tree(p.x, p.y, 2.75+.52*sin(k*2.17))
        row = plan.mid.offset_curve(side*6.82)
        for d in np.arange(25+(side+1)*6, row.length-2, 29.1):
            p = row.interpolate(d)
            if obstacles.distance(p)<.36 or any(p.distance(q)<1.78 for q in used):
                continue
            a, b = (row.interpolate(d+j) for j in (-.5, .5))
            turn = atan2(b.y-a.y, b.x-a.x)+(pi if side<0 else 0)
            place('LN', 'light', (p.x, p.y, ground(p.x, p.y)), turn, 1.24, west_road=True)
    for x, y, r in [(-586.1, 743.5, 3.42), (-576.9, 734.7, 2.75),
                    (-581.3, 730.8, 2.96), (-563, 754.4, 3.52), (-570, 760, 2.61),
                    (-552, 760, 3.22), (-452, 796, 2.46), (-439, 799.2, 2.87),
                    (-427.2, 805.7, 2.92), (-395.1, 818.2, 3.58)]:
        tree(x, y, r)
    for x, y in [(-569.3, 749.12), (-587.7, 735.2), (-561, 758.4), (-572, 735.6)]:
        if obstacles.distance(Point(x, y))>.36:
            place('LN', 'light', (x, y, ground(x, y)), variant=1, west_road=True)
    for x, y, r, count in [(-395, 818.1, 7.63, 37), (-395, 818.1, 3.45, 16),
                                 (-582, 739, 5.15, 20), (-573.6, 732.3, 4.19, 19),
                                 (-565, 762, 5.26, 21), (-437, 800.1, 2.8, 13)]:
        for k in range(count):
            a = k*2*pi/count
            u, v = x+r*cos(a), y+r*sin(a)
            p = Point(u, v)
            if safe.intersects(p) or any(p.distance(q)<1.31 for q in used):
                continue
            place('LN', 'shrub', (u, v, ground(u, v)), a, .84+.15*sin(k), k//4%4, west_road=True)
