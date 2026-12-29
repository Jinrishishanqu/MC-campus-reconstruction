"""Metric registration of a local SfM model. Keep control and test observations separate."""
from collections import defaultdict
import numpy as np
from scipy.spatial.distance import pdist


def triangulate(cameras, observations):
    """DLT on calibrated, normalized pinhole image coordinates with a parallax test."""
    by_index = {c["index"]: c for c in cameras}
    addressed = [by_index[i] for i, _ in observations if i in by_index]
    xy = np.asarray([u for i, u in observations if i in by_index], dtype=float)
    if len(addressed) < 2 or len({c["index"] for c in addressed}) != len(addressed):
        raise ValueError("同一标志需至少两台已配准的不同相机")
    if xy.shape != (len(addressed), 2) or not np.isfinite(xy).all() or np.any((xy < 0) | (xy > 1)):
        raise ValueError("标志像素位置无效")
    p = np.array([c["projection"] for c in addressed])
    rows = (p[:, :2]-xy[:, :, None]*p[:, 2:]).reshape(-1, 4)
    rows /= np.maximum(np.linalg.norm(rows[:, :3], axis=1, keepdims=True), 1.e-12)
    _, _, v = np.linalg.svd(rows)
    if abs(v[-1, -1]) < 1.e-9:
        raise ValueError("标志三角化退化")
    homogeneous = v[-1]/v[-1, -1]
    image_pts = p @ homogeneous
    if (image_pts[:, 2] <= 0).any():
        raise ValueError("标志落在相机后方")
    size = np.array([c["size"] for c in addressed])
    errors = np.linalg.norm((image_pts[:, :2]/image_pts[:, 2:]-xy)*size, axis=1)
    rays = homogeneous[:3]-np.array([c["center"] for c in addressed])
    rays /= np.maximum(np.linalg.norm(rays, axis=1, keepdims=True), 1.e-12)
    angle = float(np.degrees(np.arccos(np.clip(np.min(rays @ rays.T), -1., 1.))))
    if angle < 5. or angle > 145 or errors.max() > 3.:
        raise ValueError("单点视差不足、反向或重投影误差过大")
    return homogeneous[:3], dict(parallax_deg=round(angle, 3), max_px=round(float(errors.max()), 3))


def similarity(source, dest):
    """Proper rotation, one positive scale, translation. Never fit a reflection."""
    x, y = np.mean(source, 0), np.mean(dest, 0)
    a, b = source-x, dest-y
    for matrix in (a, b):
        singular = np.linalg.svd(matrix, compute_uv=False)
        if singular[1] < max(singular[0]*.05, .0001):
            raise ValueError("控制点近共线，空间展布不足")
    u, s, vt = np.linalg.svd(b.T @ a)
    d = np.array([1., 1., np.sign(np.linalg.det(u @ vt))])
    rot = (u*d) @ vt
    scale = (s @ d) / np.sum(a*a)
    if not .0001 < scale < 10000 or np.linalg.det(rot) < .99:
        raise ValueError("空间配准尺度或方向无效")
    t = np.eye(4)
    t[:3, :3] = rot*scale
    t[:3, 3] = y-(scale*rot @ x)
    return t


def register(cameras, frames):
    tracks = defaultdict(list)
    for index, anchors in enumerate(frames):
        for pt in anchors:
            tracks[pt["id"]].append((index, pt))
    fit, checks = [], []
    for name, track in tracks.items():
        xyz = np.array([pt["xyz"] for _, pt in track])
        uses = {pt.get("check", False) for _, pt in track}
        if np.ptp(xyz, axis=0).max() > .035 or len(uses) != 1:
            raise ValueError("同一控制点在各视角的坐标或用途不一致")
        if sum(i in {c["index"] for c in cameras} for i, _ in track) < 2:
            continue
        point, qc = triangulate(cameras, [(i, pt["uv"]) for i, pt in track])
        (checks if uses.pop() else fit).append((name, point, np.mean(xyz, axis=0), qc))
    if len(fit) < 4 or not checks:
        raise ValueError("至少 4 个跨视角实测控制点和 1 个独立检查点")
    local = np.array([x[1] for x in fit+checks])
    world = np.array([x[2] for x in fit+checks])
    n = len(fit)
    if pdist(world).min() < .3 or pdist(world[:n]).max() < 2.:
        raise ValueError("控制点过近或覆盖不足")
    trans = similarity(local[:n], world[:n])
    residual = np.linalg.norm(local @ trans[:3, :3].T+trans[:3, 3]-world, axis=1)
    if residual[:n].max() > .12 or residual[n:].max() > .18:
        raise ValueError("三维配准未通过独立检查")
    adjusted = []
    for c in cameras:
        P = np.asarray(c["projection"]) @ np.linalg.inv(trans)
        center = trans[:3, :3] @ np.asarray(c["center"])+trans[:3, 3]
        adjusted.append(dict(index=c["index"], size=c["size"], center=center.tolist(), projection=P.tolist()))
    return dict(cameras=adjusted, matrix=trans.tolist(), controls=n, checks=len(checks),
                fit_max_m=round(float(residual[:n].max()), 4),
                check_max_m=round(float(residual[n:].max()), 4),
                support=world[:n].tolist(),
                scope=[world[:n].min(0).tolist(), world[:n].max(0).tolist()])


def metric_box(registration, observations):
    if (len(observations) < 2 or len({v["index"] for v in observations}) != len(observations) or
            any(len(v["corners"]) != 4 for v in observations)):
        raise ValueError("三维量测需要至少两个视角的四角")
    registered = {c["index"] for c in registration["cameras"]}
    if any(v["index"] not in registered for v in observations):
        raise ValueError("量测引用了未配准的视角")
    corners = np.array([triangulate(registration["cameras"],
                                   [(m["index"], m["corners"][i]) for m in observations])[0] for i in range(4)])
    lo, hi = np.asarray(registration["scope"])
    if not ((corners >= lo-.35).all() and (corners <= hi+.35).all()):
        raise ValueError("四角超出控制点校准范围")
    # An axis-aligned bounding box alone lets oblique or triangular control
    # networks extrapolate far past their measured area. Require a convex
    # combination of control points within the fit tolerance of every corner.
    from scipy.optimize import linprog
    pts = np.array(registration["support"])
    n = len(pts)
    for corner in corners:
        fit = linprog(np.zeros(n), A_ub=np.vstack((pts.T, -pts.T)), b_ub=np.r_[corner, -corner]+.12,
                      A_eq=np.ones((1, n)), b_eq=[1], bounds=(0, 1), method="highs")
        if not fit.success:
            raise ValueError("四角超出实测控制点的凸包")
    a, b, c, d = corners
    if (max(abs(a[2]-b[2]), abs(c[2]-d[2])) > .12 or
            max(np.linalg.norm((a-d)[:2]), np.linalg.norm((b-c)[:2])) > .15 or
            np.linalg.norm((a-b)-(d-c)) > .17 or min(a[2]-d[2], b[2]-c[2]) <= .08):
        raise ValueError("三维四角不是一致的竖直矩形")
    w = .5*(np.linalg.norm((a-b)[:2])+np.linalg.norm((c-d)[:2]))
    h = .5*(a+b-c-d)[2]
    return np.round([*corners.mean(0), w, h], 3).tolist()
