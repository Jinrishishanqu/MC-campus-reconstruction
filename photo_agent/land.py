"""Measured, compactly supported grade and alignment corrections in project ENU."""
from __future__ import annotations
import json

import numpy as np
import shapely as sh
from scipy.spatial.distance import cdist, pdist

from .api import obj, array, enum, NUM, STR
from .scene import Addition, gltf
from .store import digest

PAVING = {"road", "paver", "path", "gravel", "plaza", "redpath", "lane", "cycleedge"}


def operation_schema(road):
    return obj(kind=enum("grade", "align", "walkway") if road else enum("grade"),
               radius=NUM, width=NUM, points=array(STR))


def survey(rows):
    """Multiple observations of one control never supply multiple constraints."""
    groups, anchors = {}, []
    for row in rows:
        for p in json.loads(row["meta"]).get("survey", []):
            groups.setdefault(p["id"], []).append(p)
    for k, pts in groups.items():
        xyz = np.asarray([p["xyz"] for p in pts], float)
        check = {bool(p.get("check")) for p in pts}
        if np.ptp(xyz, axis=0).max() > .12 or len(check) != 1:
            raise ValueError("同名实测点位置或用途冲突")
        anchors.append(dict(id=k, xyz=np.median(xyz, axis=0).round(4).tolist(), check=check.pop()))
    if len(anchors) > 40:
        raise ValueError("请按路口、地块分组，每组控制点上限 40")
    return anchors


def training(scene, points, road):
    """Only fit points can affect the proposal or its view extent."""
    usable = [p for p in points if not p["check"]]
    xy = np.array([p["xyz"][:2] for p in usable])
    z = scene.surface(xy, road)
    return [dict(p, model_z_m=round(float(old), 4) if np.isfinite(old) else None,
                 delta_z_m=round(float(p["xyz"][2]-old), 4) if np.isfinite(old) else None)
            for p, old in zip(usable, z)]


def suggest_grade(controls):
    """A small coherent height bias. Pick a support radius using fit points alone."""
    if (len(controls) < 3 or any(p["check"] or p["delta_z_m"] is None for p in controls)):
        return None
    xy = np.asarray([p["xyz"][:2] for p in controls])
    delta = np.asarray([p["delta_z_m"] for p in controls])
    if (pdist(xy).min() < .5 or not np.isfinite(delta).all() or min(abs(delta)) < .02 or
            max(abs(delta)) > .2 or np.ptp(delta) > .04 or min(delta)*max(delta) < 0):
        return None
    dist = cdist(xy, xy)
    threshold = min(.05, .5*np.median(abs(delta)))
    for radius in (6, 8, 10, 12, 14, 16, 20, 24):
        k = kernel(dist, radius)
        if np.linalg.cond(k) > 2.e4:
            continue
        # Rippa's leave-one-out identity for an invertible interpolation matrix.
        inv = np.linalg.solve(k, np.eye(len(k)))
        errors = np.abs((inv @ delta)/np.diag(inv))
        if np.max(errors) <= threshold:
            return dict(radius_m=radius, median_delta_m=round(float(np.median(delta)), 4),
                        leave_one_out_max_m=round(float(max(errors)), 4))
    return None


def _height_rows(points, old, new, residual, initial=None):
    """Link errors to stable point IDs, even when the check point was submitted first."""
    rows = []
    for i, p in enumerate(points):
        rows.append(dict(id=p["id"], check=p["check"], measured_z_m=p["xyz"][2],
                         old_z_m=round(float(old[i]), 4), new_z_m=round(float(new[i]), 4),
                         old_error_m=round(float(initial[i]), 4) if initial is not None else None,
                         error_m=round(float(residual[i]), 4)))
    return rows


def verify_batch(scene, entries):
    """Later edits in a round must not invalidate measurements the reviewer saw."""
    for index, item in enumerate(entries):
        change = item["change"]
        if "samples" not in change:
            continue
        survey = {p["id"]: p for p in item["survey"]}
        rows = change["samples"]
        if len(rows) != len(survey) or {r["id"] for r in rows} != set(survey):
            raise ValueError("候选与测点清单不一致")
        xy = np.array([survey[r["id"]]["xyz"][:2] for r in rows])
        if change["kind"] == "walkway":
            line = sh.LineString(np.asarray(change["path"])[:, :2])
            xy = sh.get_coordinates(sh.line_interpolate_point(line, sh.line_locate_point(line, sh.points(xy))))
        for other in entries[index+1:]:
            later = other["change"]
            if "field" in later and np.max(np.linalg.norm(field(xy, later["field"]), axis=1)) > .005:
                raise ValueError("后续坡路变形影响本批已验收的测点，请合并同处测量后重试")
        actual = scene.surface(xy, item["group"]["area"] == "road")
        expected = np.array([r["new_z_m"] for r in rows])
        if not np.isfinite(actual).all() or np.max(abs(actual-expected)) > .005:
            raise ValueError("批次合并后的表面与复核时不符，需重新检查相邻改动")


def kernel(d, radius):
    q = np.clip(d / radius, 0, 1)
    return (1-q)**4*(1+4*q)


def field(xy, fit):
    return kernel(cdist(xy, fit["centers"]), fit["radius"]) @ fit["weights"]


def _align(shape, xy):
    return np.array([list(sh.shortest_line(shape, sh.Point(p)).coords)[0] for p in xy])


def solve(scene, shape, op, points, road):
    regular = [p for p in points if not p["check"]]
    check = [p for p in points if p["check"]]
    if len(regular) < 3 or not check:
        raise ValueError("坡路调整至少需要三个实测点和一个独立检查点")
    n = len(regular)
    survey_xyz = np.asarray([p["xyz"] for p in regular+check], float)
    xy = survey_xyz[:, :2]
    if np.max(sh.distance(shape, sh.points(xy))) > (5 if road else .05):
        raise ValueError("实测点与目标地块或路线不一致")
    if np.ptp(xy, axis=0).max() > 85 or pdist(xy).min() < .5:
        raise ValueError("实测范围过大或点位重合")
    if not road and sh.convex_hull(sh.MultiPoint(xy[:n])).area < 2:
        raise ValueError("地形点不能在同一条线上")
    align = op["kind"] == "align"
    src = _align(shape, xy) if align else xy
    old_z = scene.surface(src, road)
    if not np.isfinite(old_z).all():
        raise ValueError("指定位置找不到对应的地面层")
    delta = survey_xyz - np.column_stack([src, old_z])
    if abs(delta[:, 2]).max() > .8 or np.linalg.norm(delta[:, :2], axis=1).max() > 1.5:
        raise ValueError("单次改动超出高程 0.8 米或平移 1.5 米")
    if np.linalg.norm(delta[:n], axis=1).max() < .02:
        raise ValueError("改变量不足两厘米，暂不修改")
    radius = op["radius"]
    if not 6 <= radius <= 24:
        raise ValueError("平滑半径应为 6 到 24 米")
    centers = src[:n]
    a = kernel(cdist(centers, centers), radius)
    if np.linalg.cond(a) > 2.e4:
        raise ValueError("控制点分布不稳定")
    weights = np.linalg.solve(a, delta[:n])
    fit = dict(centers=centers.tolist(), weights=weights.tolist(), radius=radius)
    shift = field(src, fit)
    errors = np.linalg.norm(shift-delta, axis=1)
    if max(errors[n:]) > .14:
        raise ValueError("独立检查点没有通过坡路插值校验")
    return fit, survey_xyz, n, src, delta


def _protect(store, scene, rect, transform):
    # Do not drag a foundation, water, tunnel or bridge with a surface observation.
    for r in store.db.execute("SELECT shape FROM targets WHERE kind='building'"):
        geom = sh.from_wkb(r[0])
        if geom.intersects(sh.box(*rect.ravel())):
            xy = sh.get_coordinates(sh.segmentize(geom, 1.5))
            if ((np.linalg.norm(field(xy, transform), axis=1) > .018).any() or
                    sh.contains(geom, sh.points(transform["centers"])).any()):
                raise ValueError("变形影响建筑基础")
    for e, mat, t in scene.crop(rect, {"land", "ground", "underpass", "pitch", "detail"}):
        if mat == "water" or e["role"] in ("underpass", "pitch") or e.get("skybridge"):
            if np.max(abs(field(t.reshape(-1, 3)[:, :2], transform))) > .025:
                raise ValueError("影响水面、球场、桥梁或下穿层，需专项复核")


def _change(scene, rect, transform):
    moved, maxima, touched = 0, np.zeros(3), set()
    for i, e in scene.area(rect + np.array([[-2], [2]]), {"land", "ground", "trees", "planting", "amenity"}):
        if e["role"] in ("trees", "planting", "amenity"):
            if max(np.ptp(scene.bounds[i, :, :2], axis=0)) > 16:
                continue
            node = scene.moved.get(i, scene.model.nodes[i])
            p = np.asarray(node.get("translation", [0]*3))
            d = field(np.array([[p[0], -p[2]]]), transform)[0]
            if np.linalg.norm(d) > 1.e-5:
                scene.moved[i] = dict(node, translation=(p+gltf(d)).tolist())
            continue
        for j, part in enumerate(scene.model.parts(i)):
            if part.material == "water":
                continue
            pos = scene.vertices(i, j)
            from .refine import split
            if not ((pos[:, :2].max(0) >= rect[0]).all() and (pos[:, :2].min(0) <= rect[1]).all()):
                continue
            topo = scene.topology.get((i, j), (part.indices, part.normals, part.uv))
            v, refined = split(pos, *topo, rect)
            keep = np.all((v[:, :2] >= rect[0]) & (v[:, :2] <= rect[1]), axis=1)
            if not keep.any():
                continue
            change = field(v[keep, :2], transform)
            if abs(change).max() < .00001:
                continue
            maxima = np.maximum(maxima, abs(change).max(0))
            if len(v) != len(pos):
                scene.topology[i, j] = refined
            pos = v
            changed = pos.copy()
            changed[keep] += change
            # A smooth field must leave triangle winding and steep edges intact.
            indices = scene.indices(i, j)
            ids = indices[keep[indices].any(1)]
            old = pos[ids]
            new = changed[ids]
            cross = lambda t: np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])[:, 2]
            a, b = cross(old), cross(new)
            if np.any((abs(a) > .001) & (a*b <= 0)):
                raise ValueError("变形产生翻转面")
            legs = np.roll(old, 1, axis=1)-old
            diff = np.roll(new, 1, axis=1)-new-legs
            slope = np.linalg.norm(diff, axis=2) / np.maximum(.1, np.linalg.norm(legs[:, :, :2], axis=2))
            if slope.max(initial=0) > .28:
                raise ValueError("变形过陡或道路剧烈收窄")
            scene.fixed[i, j] = changed
            touched.add(part.material)
            moved += int((abs(change).max(axis=1) > .001).sum())
    if moved < 3 or maxima[2] > .85 or np.linalg.norm(maxima[:2]) > 1.6:
        raise ValueError("有效顶点不足或插值越界")
    return moved, sorted(touched)


def _walkway(scene, store, target, op, controls, stamp):
    way = op["points"]
    if not 3 <= len(way) <= 24 or len(set(way)) != len(way) or not .8 <= op["width"] <= 4:
        raise ValueError("步道需 3 至 24 个有序实测点和合理宽度")
    by_id = {p["id"]: p["xyz"] for p in controls if not p["check"]}
    checks = np.array([p["xyz"] for p in controls if p["check"]])
    if set(way) != by_id.keys() or not len(checks):
        raise ValueError("步道需依次引用所有非检查点，并另有独立检查点")
    xyz = np.array([by_id[k] for k in way])
    if pdist(np.vstack((xyz, checks))[:, :2]).min() < .5:
        raise ValueError("步道实测点或检查点过近")
    graph = sh.from_wkb(target["shape"])
    line = sh.LineString(xyz[:, :2])
    if (not line.is_simple or not 2 <= line.length <= 85 or
            max(graph.distance(sh.Point(p)) for p in xyz[:, :2]) > 18):
        raise ValueError("步道自交、越界或过长")
    buffered = line.buffer(op["width"]*.5)
    if any(sh.from_wkb(r[0]).intersects(buffered) for r in store.db.execute(
            "SELECT shape FROM targets WHERE kind='building'")):
        raise ValueError("步道与建筑足迹相交")
    for e, mat, tri in scene.crop(np.asarray(buffered.bounds).reshape(2, 2),
                                  {"land", "ground", "underpass", "pitch", "detail"}):
        if mat == "water" or e["role"] in ("underpass", "pitch") or e.get("skybridge"):
            if any(sh.Polygon(t[:, :2]).intersects(buffered) for t in tri):
                raise ValueError("步道涉及水面、球场、桥梁或下穿通道")
    z = scene.surface(xyz[:, :2])
    if not np.isfinite(z).all() or np.max(abs(z-xyz[:, 2])) > .15:
        raise ValueError("步道点位与地面高度不一致，请先处理坡地")
    distances = np.linspace(0, line.length, int(np.ceil(line.length/.5))+1)
    xy = sh.get_coordinates(sh.line_interpolate_point(line, distances))
    v = np.gradient(xy, axis=0)
    speed = np.linalg.norm(v, axis=1)
    if speed.min() < .18:
        raise ValueError("转折太急，需加设路口控制")
    left = np.column_stack((-v[:, 1], v[:, 0])) / speed[:, None] * (op["width"]*.5)
    edges = np.stack((xy-left, xy+left), axis=1)
    elevations = scene.surface(edges.reshape(-1, 2)).reshape(-1, 2)
    roads = scene.surface(xy, road=True)
    if not np.isfinite(roads[[0, -1]]).all() or np.isfinite(roads).mean() > .9:
        raise ValueError("步道两端未接现有路面，或与现有道路重复")
    if (not np.isfinite(elevations).all() or np.max(abs(np.diff(elevations, axis=0))) > .12 or
            np.max(abs(elevations[:, 0]-elevations[:, 1])) > .1*op["width"]):
        raise ValueError("步道纵坡、横坡或接地不合格")
    midpoint = elevations.mean(1)+.018
    if np.max(abs(midpoint[[0, -1]]-roads[[0, -1]])) > .07:
        raise ValueError("步道与现有铺装高度断开")
    test = sh.points(checks[:, :2])
    distance = sh.line_locate_point(line, test)
    errors = np.hypot(sh.distance(line, test), np.interp(distance, distances, midpoint)-checks[:, 2])
    if np.max(errors) > .15:
        raise ValueError("独立检查点与新步道中心线或高程不符")
    extras = dict(role="ground", campus=target["campus"], layer="实拍增量", photo_revision=stamp,
                  parent_route=target["id"], basis="实测中心点与现状地面贴合", refs="本机实拍档案")
    new = Addition("Photo "+stamp, extras)
    strip = np.dstack([edges, elevations+.018])
    for (r1, l1), (r2, l2) in zip(strip, strip[1:]):
        polygon = np.array([r1, r2, l2, l1])
        if not sh.Polygon(polygon[:, :2]).is_valid:
            raise ValueError("步道转角翻折")
        new.quad("paver", polygon)
    # Check the triangulated strip, including the two joints, not just the analytic centerline.
    surface = np.concatenate([t for _, t in new.triangles()])
    from .scene import samples
    z = samples(surface, xy)
    if not np.isfinite(z).all() or np.max(abs(z-midpoint)) > .025:
        raise ValueError("步道接缝回测失败")
    # The analytic center line can differ from the actual triangulated strip.
    # Validate all stations on that surface, including the independent checks.
    ordered = sorted(controls, key=lambda p: p["check"])
    observed = np.array([p["xyz"] for p in ordered])
    all_pts = sh.points(observed[:, :2])
    stations = sh.line_locate_point(line, all_pts)
    nearest = sh.get_coordinates(sh.line_interpolate_point(line, stations))
    actual = samples(surface, nearest)
    old = scene.surface(nearest)
    residual = np.hypot(sh.distance(line, all_pts), actual-observed[:, 2])
    if not np.isfinite([old, actual]).all() or residual.max() > .15:
        raise ValueError("独立检查点或实测点与实际步道网格不符")
    rows = _height_rows(ordered, old, actual, residual)
    scene.additions.append(new)
    profile = dict(key="Photo"+stamp, title=target["name"]+" · 新增步道", campus=target["campus"],
                   note="按实测控制点和现状网格拟合，宽度需结合实景核查。", length_m=round(line.length, 3),
                   low_m=round(float(z.min()), 3), high_m=round(float(z.max()), 3),
                   change_m=round(float(z[-1]-z[0]), 3), max_jump_m=round(float(abs(np.diff(z)).max()), 3),
                   labels=[dict(label="接入处", sample=0), dict(label="接出处", sample=len(z)-1)],
                   points=np.column_stack((distances, xy, z)).round(3).tolist())
    return dict(kind="walkway", changed=len(strip)-1, bounds=new.bounds().tolist(),
                center=new.bounds().mean(0).tolist(), path=xyz.tolist(), calibrated=True, width=op["width"],
                profile=profile, samples=rows, check_max_m=round(float(max(errors.max(), residual[len(xyz):].max())), 4))


def apply_land(scene, store, target, op, points):
    shape = sh.from_wkb(target["shape"])
    road = target["kind"] in ("route", "road")
    stamp = digest([target["id"], op, points])[:18]
    if stamp in scene.ids or (not road and op["kind"] != "grade"):
        raise ValueError("地形或道路操作冲突")
    scene.ids.add(stamp)
    if op["kind"] == "walkway":
        if op["radius"] != 0:
            raise ValueError("增补步道无需变形半径")
        return _walkway(scene, store, target, op, points, stamp)
    if op["kind"] not in ("align", "grade") or op["width"] != 0 or op["points"]:
        raise ValueError("高程或中心线校正使用已登记的测点，路径和宽度需留空")
    fit, xyz, n, src, delta = solve(scene, shape, op, points, road)
    # An independent check must not enlarge the mesh refinement region.
    rect = np.stack([src[:n].min(0)-op["radius"], src[:n].max(0)+op["radius"]])
    _protect(store, scene, rect, fit)
    for item in scene.additions:
        if item.extras["role"] == "ground" and sh.box(*item.bounds()[:, :2].ravel()).intersects(sh.box(*rect.ravel())):
            raise ValueError("影响已有增量步道，须重新检查其连接")
    count, mats = _change(scene, rect, fit)
    if road and not PAVING.intersection(mats):
        raise ValueError("没有命中道路顶点")
    actual = scene.surface(xyz[:, :2], road)
    shift = field(src, fit)
    residual = np.linalg.norm(np.column_stack((shift[:, :2]-delta[:, :2], actual-xyz[:, 2])), axis=1)
    before = np.linalg.norm(delta, axis=1)
    if (not np.isfinite(residual).all() or residual[:n].max() > .12 or residual[n:].max() > .15 or
            residual.mean() >= .85*before.mean() or residual[n:].max() > before[n:].max()+.02):
        raise ValueError("网格重采样后实测点或检查点误差未有效改善")
    bounds = np.column_stack([rect, [xyz[:, 2].min()-.5, xyz[:, 2].max()+.5]])
    rows = _height_rows(sorted(points, key=lambda p: p["check"]),
                        xyz[:, 2]-delta[:, 2], actual, residual, before)
    return dict(kind=op["kind"], changed=count, bounds=bounds.tolist(), center=xyz.mean(0).tolist(), samples=rows,
                materials=mats, field=fit, calibrated=True, before_m=before.round(4).tolist(),
                after_m=residual.round(4).tolist(), check_max_m=round(float(residual[n:].max()), 4))
