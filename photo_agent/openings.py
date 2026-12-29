"""Edit one proven rectangular opening of a v40 linked bay, leaving the envelope fixed."""
import json

import numpy as np

from .scene import normalized, intersects
from .reprojection import rectangle
from model import enu

# campus/envelope.py section(). Reject unknown and balcony profiles.
TYPES = ("plain", "historic", "studio")
PITCH, SILL, TOP, SIDE = 3.26, .811, 2.736, 1.8
FRAME = .071  # campus/envelope.py calls craft.sash with this fixed profile
PANES = ("dayglass", "shadeglass", "resglass", "tinted")


def profile(model, i):
    n = model.nodes[i]
    e = n["extras"]
    if e.get("role") != "fenestration" or e.get("family") != "window" or e.get("bay_type") not in TYPES:
        raise ValueError("仅支持标准矩形窗洞，不调整整列窗墙、设备井、楼梯窗或阳台")
    sx, sy, _ = n["scale"]
    old = any(p.material in ("brick", "clay") for p in model.parts(i))
    width = 2.61 if e["bay_type"] == "studio" else 1.96 if old else 2.22
    if not np.allclose(model.linear[i][:, 1], [0, sy, 0], atol=.0001):
        raise ValueError("窗墙朝向与原型不符")
    return width, float(sx), float(sy), int(e["levels"])


def available(scene, i, base):
    n = scene.model.nodes[i]
    if n["extras"].get("bay_type") not in TYPES or i in scene.moved:
        return None
    width, sx, sy, count = profile(scene.model, i)
    origin = enu(scene.model.offset[i])
    sills = [round(float(origin[2]+(PITCH*k+SILL)*sy-base), 3) for k in range(count)
             if f"opening/{i}/{k}" not in scene.ids]
    if sills:
        return dict(node=int(i), origin=origin.round(2).tolist(), up=sills,
                    outward=normalized(enu(scene.model.linear[i][:, 2]))[:2].round(3).tolist(),
                    width=round(width*sx, 3), height=round((TOP-SILL)*sy, 3))


def _selected(p, start):
    face_y = p.positions[p.indices][:, :, 1]
    mid = face_y.mean(1)-start
    # Isolate the otherwise ambiguous horizontal caps at shared floor elevations.
    ny = p.normals[p.indices][:, :, 1].mean(1)
    hit = ((mid > .0001) & (mid < PITCH-.0001)) | (
        (abs(mid) < .0001) & (ny < -.9)) | ((abs(mid-PITCH) < .0001) & (ny > .9))
    ids = np.unique(p.indices[hit])
    if np.intersect1d(ids, p.indices[~hit]).size:
        raise ValueError("窗洞与相邻楼层共用顶点")
    if len(ids) and (face_y[hit].min() < start-.0001 or face_y[hit].max() > start+PITCH+.0001):
        raise ValueError("构件跨越楼板")
    return ids, hit


def _reshape(v, half, dw, dh, start):
    # Move the jambs, trim, sill, lintel and glass together. Keep the wall ends,
    # slab heights, centered mullion and frame thicknesses at their original sizes.
    x = v[:, 0]
    a = abs(x)
    ratio = np.where(a >= SIDE-.001, 0, np.where(a > half-.18, 1., np.where(a > .2, 1/3, 0)))
    v[:, 0] += np.sign(x)*dw*ratio
    z = v[:, 1]-start
    v[:, 1] += np.where((z < .001) | (z > PITCH-.001), 0., np.where(z < 1.5, -dh, dh))
    if np.max(abs(x)) > SIDE+.001 or v[:, 1].min() < start-.001 or v[:, 1].max() > start+PITCH+.001:
        raise ValueError("新窗超出墙段或楼层")
    return v


def _clear_edges(model, i, rails, expected):
    """Intersect the edited jamb and rail edges at the front face of the frame."""
    if any(not points for points in rails.values()):
        raise ValueError("找不到内框四边")
    sides, ends = (np.vstack(rails[k]) for k in ("jambs", "rails"))
    x0, x1 = sides[:, 0].min(), sides[:, 0].max()
    y0, y1 = ends[:, 1].min(), ends[:, 1].max()
    depth = min(sides[:, 2].max(), ends[:, 2].max())
    corners = np.array([[x0, y1, depth], [x1, y1, depth], [x1, y0, depth], [x0, y0, depth]])
    world = enu(corners @ model.linear[i].T + model.offset[i])
    size = np.linalg.norm(world[[1, 3]]-world[0], axis=1)
    if not np.allclose(size, expected, atol=.001):
        raise ValueError("内框净开口与既有原型不一致")
    return dict(visible=world.tolist(), measured_visible_m=size.round(4).tolist(),
                basis="玻璃净开口量测，沿用原窗框厚度，墙体洞口尺寸为推定")


def resize(scene, target, op, stamp, measurement=None, boundary="wall"):
    i = op["face"]
    m = scene.model
    if i not in scene.main or i in scene.moved or m.nodes[i]["extras"].get("parent_osm") != target["id"]:
        raise ValueError("窗墙不属于此建筑或已整体移动")
    if op["copies"] != 1:
        raise ValueError("只能单独调整一个窗洞")
    width, sx, sy, n = profile(m, i)
    base = json.loads(target["details"])["parts"][0]["base_m"]
    origin = enu(m.offset[i])
    candidates = origin[2]+(PITCH*np.arange(n)+SILL)*sy-base
    level = int(np.argmin(abs(candidates-op["up"])))
    key = f"opening/{i}/{level}"
    if abs(candidates[level]-op["up"]) > .12 or key in scene.ids:
        raise ValueError("需选择 windows 中该窗墙尚未调整的一个窗台 up 值")
    start = PITCH*level
    size = np.array([width*sx, (TOP-SILL)*sy])
    center = enu(m.linear[i] @ np.array([0, start+(SILL+TOP)/2, -.206])+m.offset[i])
    opening = np.array([origin[0], origin[1], center[2]])
    if boundary not in ("wall", "glass") or boundary == "glass" and measurement is None:
        raise ValueError("玻璃净尺寸必须有多视角量测")
    frame = 2*FRAME*np.array([sx, sy])
    if measurement is not None:
        if np.linalg.norm(np.asarray(measurement[:3])-opening) > .19:
            raise ValueError("量测中心与指定窗洞不一致")
        measured = np.asarray(measurement[3:])
        if boundary == "wall" and np.max(abs(measured-(size-frame))/size) < .025:
            raise ValueError("疑似把原有玻璃净宽当作洞口，需核对窗框")
        factor = (measured+frame if boundary == "glass" else measured)/size
    else:
        factor = np.asarray([op["width"], op["height"]])
    if min(factor) < .82 or max(factor) > 1.18 or max(abs(factor-1)) < .01:
        raise ValueError("窗宽高倍率应在 0.82 到 1.18，且有实际改动")
    dw, dh = (factor-1)*np.array([width, TOP-SILL])*.5
    pending, panes = {}, []
    rails = {"jambs": [], "rails": []}
    for j, p in enumerate(m.parts(i)):
        ids, hit = _selected(p, start)
        if not len(ids):
            continue
        v = p.positions.astype(float)
        if p.material in PANES:
            panes.extend(v[ids])
        v[ids] = _reshape(v[ids], width/2, dw, dh, start)
        if boundary == "glass":
            x, y = p.positions[ids, :2].T
            jambs = np.isclose(abs(x), width/2-FRAME, atol=.0002, rtol=0)
            ends = (np.isclose(y, start+SILL+FRAME, atol=.0002, rtol=0) |
                    np.isclose(y, start+TOP-FRAME, atol=.0002, rtol=0))
            for name, mask in (("jambs", jambs), ("rails", ends)):
                if mask.any():
                    rails[name].append(v[ids[mask]])
        tri = p.indices[hit]
        def area_normals(x):
            a, b, c = np.moveaxis(x[tri], 1, 0)
            return np.cross(b-a, c-a)
        old, new = area_normals(p.positions), area_normals(v)
        if ((old*new).sum(1) <= 0).any():
            raise ValueError("调整造成窗框翻转或退化")
        xyz = scene.vertices(i, j).copy()
        xyz[ids] = enu(v[ids] @ m.linear[i].T + m.offset[i])
        pending[i, j] = xyz
    if not panes or not np.allclose(np.ptp(panes, axis=0)[:2], [width-.071, TOP-SILL-.07384], atol=.002):
        raise ValueError("原窗玻璃和窗框与已知原型不符")
    axis = normalized(enu(m.linear[i][:, 0]))
    # Conservative review volume including the old and new reveal and trims.
    extent = abs(axis)*(max(1., factor[0])*size[0]/2+.24) + np.array([.42, .42, max(1., factor[1])*size[1]/2+.2])
    bounds = np.array([center-extent, center+extent])
    if any(intersects(bounds, a.bounds()) for a in scene.additions):
        raise ValueError("窗洞与先前增量相交，需重新复核")
    extra = _clear_edges(m, i, rails, size*factor-frame) if boundary == "glass" else {}
    scene.fixed.update(pending)
    scene.ids.update((stamp, key))
    return dict(kind="resize", bounds=bounds.tolist(), calibrated=measurement is not None and boundary == "wall",
                boundary=boundary, **extra,
                node=i, center=center.tolist(), axis=axis.tolist(), part=stamp, changed=1,
                sill_m=round(float(candidates[level]), 3), original=size.round(4).tolist(),
                size=(size*factor).round(4).tolist(), aperture=rectangle(opening, axis, *(size*factor)))
