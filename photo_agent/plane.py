"""Metric measurements on a surveyed vertical plane, with held-out check points."""
from __future__ import annotations

import io
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter1d
from scipy.signal import find_peaks
from scipy.spatial import ConvexHull, QhullError


def transform(h, points):
    p = np.column_stack([points, np.ones(len(points))]) @ np.array(h).T
    if (abs(p[:, 2]) < 1.e-8).any() or p[:, 2].min() * p[:, 2].max() < 0:
        raise ValueError("透视投影退化")
    return p[:, :2] / p[:, 2:]


def _normalize(x):
    c = x.mean(axis=0)
    scale = np.sqrt(((x-c)**2).sum(axis=1).mean()/2)
    if scale < 1.e-6 or np.linalg.matrix_rank(x-c) < 2:
        raise ValueError("控制点共线或重合")
    return (x-c)/scale, np.array([[scale, 0, c[0]], [0, scale, c[1]], [0, 0, 1]])


def homography(src, dst):
    uv, a = _normalize(src)
    xy, b = _normalize(dst)
    rows = []
    for (u, v), (x, y) in zip(uv, xy):
        rows.extend([[u, v, 1, 0, 0, 0, -u*x, -v*x, -x],
                     [0, 0, 0, u, v, 1, -u*y, -v*y, -y]])
    _, s, v = np.linalg.svd(rows)
    if s[7] < s[0] * 1.e-5:
        raise ValueError("控制点分布退化")
    matrix = b @ v[-1].reshape(3, 3) @ np.linalg.inv(a)
    return matrix / np.linalg.norm(matrix)


def _lines(image, h, local):
    """Sample a rectified grid. Unsupported pixels do not contribute to peak votes."""
    lo, hi = local.min(axis=0), local.max(axis=0)
    res = np.clip(((hi-lo) * 32).astype(int), 40, 800)
    x, y = [np.linspace(a, b, n) for a, b, n in zip(lo, hi, res)]
    xy = np.stack(np.meshgrid(x, y), axis=-1)
    uv = transform(np.linalg.inv(h), xy.reshape(-1, 2))
    with Image.open(io.BytesIO(image)) as im:
        a = np.asarray(im.convert("L"), dtype=float)
    b = map_coordinates(a, (uv[:, ::-1]*(np.array(a.shape)-1)).T, order=1,
                        mode="constant", cval=0).reshape(xy.shape[:2])
    def peaks(a, axis):
        scores = gaussian_filter1d(abs(np.diff(a, axis=1)).mean(axis=0), 1.)
        ids, _ = find_peaks(scores, prominence=max(4, np.percentile(scores, 70)*.5), distance=4)
        ids = sorted(ids, key=lambda i: -scores[i])[:32]
        return sorted(round(float((axis[i]+axis[i+1])*.5), 3) for i in ids)
    return dict(vertical_s=peaks(b, x), horizontal_z=peaks(b.T, y))


def fit(anchors, jpeg=None):
    controls = [p for p in anchors if not p.get("check")]
    checks = [p for p in anchors if p.get("check")]
    if len(controls) < 4 or not checks:
        return dict(valid=False, reason="至少需要 4 个立面控制点与 1 个独立检查点")
    try:
        xyz = np.array([a["xyz"] for a in controls + checks], float)
        uv = np.array([a["uv"] for a in controls + checks], float)
        n = len(controls)
        if min(np.linalg.norm(uv[:n]-u, axis=1).min() for u in uv[n:]) < .02:
            raise ValueError("检查点与拟合点重合")
        origin = xyz[:n, :2].mean(axis=0)
        xy = xyz[:, :2] - origin
        tangent = np.linalg.svd(xy[:n], full_matrices=False)[2][0]
        if (uv[:n, 0]-uv[:n, 0].mean()) @ (xy[:n] @ tangent) < 0:
            tangent *= -1
        distance = abs(xy @ [-tangent[1], tangent[0]])
        local = np.column_stack((xy @ tangent, xyz[:, 2]))
        if distance.max() > .10:
            raise ValueError("控制点不在同一垂直平面")
        if ConvexHull(uv[:n]).volume < .025 or ConvexHull(local[:n]).volume < .4:
            raise ValueError("校准覆盖面积过小")
        matrix = homography(uv[:n], local[:n])
        errors = np.linalg.norm(transform(matrix, uv) - local, axis=1)
        if errors[:n].max() > .08 or errors[n:].max() > .15:
            raise ValueError("控制点或独立检查误差超限")
        result = dict(valid=True, origin=origin.tolist(), axis=tangent.tolist(),
                      homography=matrix.tolist(), support=uv[:n].tolist(),
                      control_max_m=round(float(errors[:n].max()), 4),
                      check_max_m=round(float(errors[n:].max()), 4),
                      span=[v.round(3).tolist() for v in [local[:n].min(0), local[:n].max(0)]])
        if jpeg:
            result["edges"] = _lines(jpeg, matrix, local[:n])
        return result
    except (np.linalg.LinAlgError, QhullError, ValueError) as exc:
        return dict(valid=False, reason=str(exc)[:100])


def measure(frame, corners):
    """Four ordered corners TL,TR,BR,BL, normalized after EXIF orientation."""
    if not frame.get("valid"):
        raise ValueError("立面没有通过独立检查")
    uv = np.asarray(corners, dtype=float)
    if uv.shape != (4, 2) or not np.isfinite(uv).all() or np.any((uv < 0) | (uv > 1)):
        raise ValueError("需要 4 对归一化像素坐标")
    hull = ConvexHull(frame["support"]).equations
    if (uv @ hull[:, :2].T + hull[:, 2]).max() > .01:
        raise ValueError("不能外推控制范围以外的尺寸")
    q = transform(frame["homography"], uv)
    a, b, c, d = q
    if max(abs(a[0]-d[0]), abs(b[0]-c[0]), abs(a[1]-b[1]), abs(c[1]-d[1])) > .14:
        raise ValueError("校正后四边不是水平或竖直")
    w, h = (b+c-a-d)[0]*.5, (a+b-c-d)[1]*.5
    if min(w, h) < .08:
        raise ValueError("角点顺序或尺寸无效")
    s, z = q.mean(0)
    xy = np.array(frame["origin"]) + s*np.array(frame["axis"])
    return np.array([*xy, z, w, h])


def consensus(frames, observations):
    seen, samples = set(), []
    for o in observations:
        i = o["index"]
        if type(i) is not int or not 0 <= i < len(frames) or i in seen:
            raise ValueError("不能重复或越界引用视角")
        seen.add(i)
        samples.append(measure(frames[i], o["corners"]))
    if len(seen) < 2 or np.ptp(samples, axis=0).max() > .16:
        raise ValueError("缺两张独立实拍或跨视角量测不一致")
    return np.median(samples, axis=0).round(3).tolist()
