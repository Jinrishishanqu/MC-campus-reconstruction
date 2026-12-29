"""Bounded procedural architecture. Coordinates come from the current scene, not a model's world guess."""
from __future__ import annotations
import json
import re

import numpy as np
import shapely as sh
from shapely.geometry.polygon import orient

from .api import obj, enum, array, INT, NUM, STR
from .plane import consensus
from .scene import Addition, UP, samples, intersects
from .store import digest

OUTSIDE = ("window", "awning", "rail", "column", "panel", "resize")
INSIDE = ("desk", "bench", "shelf", "partition", "rail", "column")
MATERIALS = ("concrete", "metal", "cream", "walnut", "iron", "earthred", "roomwall", "base", "pewter")


def operation_schema(interior):
    return obj(kind=enum(*(INSIDE if interior else OUTSIDE)), face=INT, along=NUM, inset=NUM, up=NUM,
               width=NUM, depth=NUM, height=NUM, copies=INT, pitch=NUM, material=enum(*MATERIALS),
               measurements=array(obj(index=INT, corners=array(array(NUM)))))


def faces(target):
    shape = sh.from_wkb(target["shape"])
    lines = []
    for poly in sh.get_parts(shape.simplify(.2)):
        if poly.geom_type != "Polygon":
            continue
        xy = np.asarray(orient(poly, sign=1.).exterior.coords)
        for a, b in zip(xy, xy[1:]):
            length = np.linalg.norm(b-a)
            if length >= 1.:
                t = (b-a)/length
                # Axis points along the wall, left normal into the building.
                lines.append((length, a, t, np.array([-t[1], t[0]])))
    return sorted(lines, key=lambda r: -r[0])


def summary(target, scene, section, area):
    info = json.loads(target["details"])
    data = dict(name=target["name"], base=info["parts"][0]["base_m"],
                height=max(p["height_m"] for p in info["parts"]),
                basis=[p.get("basis", "") for p in info["parts"]],
                faces=[dict(face=i, length=round(l, 2), start=a.round(2).tolist(),
                            end=(a+t*l).round(2).tolist(), outward=(-n).round(3).tolist())
                       for i, (l, a, t, n) in enumerate(faces(target)[:24])])
    if area == "interior":
        data["floor_z"] = floor_level(scene, target, section)
    else:
        nodes = []
        for i in scene.main:
            e = scene.model.nodes[i]["extras"]
            if e["role"] == "fenestration" and e.get("parent_osm") == target["id"] and e.get("family") == "window":
                nodes.append(dict(node=int(i), center=scene.bounds[i].mean(0).round(2).tolist()))
        data["windows"] = nodes[:18]
    return data


def floor_level(scene, target, section):
    if not re.fullmatch(r"-?[1-9]\d?", section):
        raise ValueError("未定位空间不得推定所在楼层")
    # The largest upward, flat surface gives a storey datum. Recheck support locally.
    levels = {}
    for i in scene.main:
        e = scene.model.nodes[i]["extras"]
        if e["role"] != "inside" or e.get("parent_osm") != target["id"] or str(e["storey"]) != section:
            continue
        for j, p in enumerate(scene.model.parts(i)):
            t = scene.vertices(i, j)[p.indices]
            a, b, c = np.moveaxis(t, 1, 0)
            v = np.cross(b-a, c-a)
            mask = (v[:, 2] > .02) & (np.ptp(t[:, :, 2], axis=1) < .01)
            for z, area in zip(a[mask, 2].round(2), v[mask, 2]):
                levels[z] = levels.get(z, 0.) + area/2
    if not levels:
        raise ValueError("该楼层缺可核对的楼板，暂存照片")
    return float(max(levels, key=levels.get))


def _support(scene, target, floor, xy, z):
    pieces = []
    rect = np.stack([xy.min(0)-.2, xy.max(0)+.2])
    for e, _, t in scene.crop(rect, {"inside"}):
        if e.get("parent_osm") == target and str(e.get("storey")) == floor:
            level = t[(abs(t[:, :, 2]-z) < .08).all(1)]
            if len(level):
                pieces.append(level)
    return samples(np.concatenate(pieces) if pieces else [], xy)


def intersects_box(t, half):
    """Triangle vs oriented box in box coordinates, including a wall crossing the box."""
    inside = (t.min(1) < half).all(1) & (t.max(1) > -half).all(1)
    tris = t[inside]
    if not len(tris):
        return False
    edges = np.roll(tris, 1, axis=1)-tris
    axes = np.concatenate([np.cross(edges[:, :1], edges[:, 1:2]),
                           np.cross(edges[:, :, None], np.eye(3)[None, None, :]).reshape(len(tris), 9, 3)], 1)
    projections = np.einsum("ntk,nak->nta", tris, axes)
    radius = abs(axes) @ half
    separated = (projections.min(1) > radius+1.e-7) | (projections.max(1) < -radius-1.e-7)
    return bool((~separated.any(1)).any())


def _clear(scene, key, floor, center, x, y, w, d, h):
    base = center+UP*(h*.5)
    half = np.maximum(.007, np.array([w, d, h])*.5 - [.012, .012, .035])
    reach = np.hypot(w, d)*.5
    rect = np.stack([center[:2]-reach, center[:2]+reach])
    for e, _, t in scene.crop(rect, {"inside", "building", "fitting", "fenestration"}):
        if e.get("parent_osm", e.get("osm")) != key:
            continue
        if e["role"] == "inside" and str(e.get("storey")) != floor:
            continue
        if intersects_box((t-base) @ np.stack((x, y, UP)).T, half):
            raise ValueError("室内构件与原墙体或家具相交")


def _contact(scene, key, origin, x, y, width, h):
    pieces = []
    rect = np.stack([origin[:2]-max(2, width*.6), origin[:2]+max(2, width*.6)])
    for e, _, t in scene.crop(rect, {"building", "fitting", "inside", "fenestration"}):
        if e.get("parent_osm", e.get("osm")) != key:
            continue
        q = (t-origin) @ np.stack((x, UP, -y)).T
        near = (q[:, :, 2].min(1) < 1.5) & (q[:, :, 2].max(1) > -1.5)
        if near.any():
            pieces.append(q[near])
    return samples(np.concatenate(pieces) if pieces else [],
                   [[k*width, h*.5] for k in (-.4, 0, .4)])


def _unit(new, k, origin, x, y, size, m):
    w, d, h = size
    def box(a, b, c, u, v, f, mat=m):
        new.box(mat, origin + x*a + y*b + UP*c, [u, v, f], x)
    if k == "window":
        r = min(.085, w*.12, h*.1)
        for sign in (-1, 1):
            box(sign*(w-r)/2, 0, h/2, r, d, h)
            box(0, 0, h/2+sign*(h-r)/2, w-2*r, d, r)
        # A visual sash, never a destructive boolean cut through an occupied wall.
        box(0, d*.06, h/2, w-2*r, d*.3, h-2*r, "dayglass")
        box(0, -d*.21, h/2, r*.65, d*.5, h-2*r)
        box(0, -d*.26, h*.68, w-2*r, d*.34, r*.6)
        box(0, -d*.24, .02, w+.10, d*1.42, .05, "concrete")
    elif k == "awning":
        box(0, 0, h*.8, w, d, .4*h)
        for q in (-.37, .37):
            box(q*w, d*.1, h*.3, min(.14, .1*w), d*.8, h*.6)
        box(0, -d*.5, h*.71, w, .038, h*.56, "metal")
    elif k == "rail":
        for z in (h-.022, h*.28):
            box(0, 0, z, w, min(d, .075), .044)
        for a in np.linspace(-w*.48, w*.48, max(2, int(np.ceil(w/1.3))+1)):
            box(a, 0, (h-.044)/2, .045, min(.055, d), h-.044)
    elif k in ("desk", "bench"):
        slab = min(.085, h*.15)
        box(0, 0, h-slab/2, w, d, slab)
        for a in (-.42*w, .42*w):
            for b in (-.38*d, .38*d):
                box(a, b, (h-slab)/2, .05, .05, h-slab, "iron")
        if k == "desk":
            box(0, .35*d, h*.61, w*.81, .035, h*.45)
    elif k == "shelf":
        for a in (-1, 1):
            box(a*(w-.045)/2, 0, h/2, .045, d, h)
        for z in np.linspace(.018, h-.018, max(2, round(h/.36)+1)):
            box(0, 0, z, w-.09, d, .036)
    else:
        box(0, 0, h/2, w, d, h)


def _resize(scene, target, op, stamp):
    i = op["face"]
    if i not in scene.main or i in scene.moved:
        raise ValueError("窗构件编号不合法或已被调整")
    node = scene.model.nodes[i]
    e = node["extras"]
    if (e.get("parent_osm") != target["id"] or e["role"] != "fenestration" or e.get("family") != "window"
            or op["copies"] != 1 or op["measurements"]):
        raise ValueError("只能调整本楼独立窗构件")
    factor = np.array([op["width"], op["height"], 1.])
    if min(factor) < .82 or max(factor) > 1.18 or max(abs(factor-1)) < .01:
        raise ValueError("窗宽高倍率应在 0.82 到 1.18，且有实际改动")
    scale = np.array(node.get("scale", [1]*3))*factor
    p = np.concatenate([part.positions for part in scene.model.parts(i)])
    mid = (p.min(0) + p.max(0))*.5
    move = scene.model.offset[i] + scene.model.linear[i] @ (mid*(1-factor))
    scene.moved[i] = dict(node, scale=scale.tolist(), translation=move.tolist(),
                          extras=dict(e, photo_revision=stamp))
    b = scene.bounds[i]
    return dict(kind="resize", bounds=np.stack([b[0]-.4, b[1]+.4]).tolist(), calibrated=False,
                node=i, center=b.mean(0).tolist(), changed=1)


def build(scene, target, area, section, op, frames=()):
    inside = area == "interior"
    key = target["id"]
    kind = op["kind"]
    stamp = digest([key, area, section, op])[:18]
    if stamp in scene.ids or kind not in (INSIDE if inside else OUTSIDE):
        raise ValueError("构件类型不符或重复变更")
    if kind == "resize":
        return _resize(scene, target, op, stamp)
    info = json.loads(target["details"])
    fs = faces(target)
    count, pitch = op["copies"], op["pitch"]
    if not 0 <= op["face"] < len(fs) or not 1 <= count <= 24:
        raise ValueError("立面编号或重复次数越界")
    length, start, tangent, inward = fs[op["face"]]
    x, y = np.r_[tangent, 0], np.r_[inward, 0]
    level = floor_level(scene, target, section) if inside else info["parts"][0]["base_m"]
    w, d, h = op["width"], op["depth"], op["height"]
    along, inset, up = op["along"], op["inset"], op["up"]
    calibrated = bool(op["measurements"])
    if calibrated:
        if kind not in ("window", "panel") or count != 1:
            raise ValueError("立面量测只用于单个窗格或面板")
        if isinstance(frames, dict):
            from .control3d import metric_box
            east, north, z, w, h = metric_box(frames, op["measurements"])
        else:
            east, north, z, w, h = consensus(frames, op["measurements"])
        offset = np.array([east, north])-start
        along, up = offset @ tangent, z-h*.5-level
        if abs(offset @ inward) > .8:
            raise ValueError("控制平面与所选建筑边界不符")
    if (not .12 <= w <= 14 or not .035 <= d <= 3.0 or not .05 <= h <= 5.0 or
            count > 1 and not w+.02 <= pitch <= 18 or min(along-w/2, length-along-(count-1)*pitch-w/2) < -.03):
        raise ValueError("构件比例、间距或立面覆盖不合理")
    if kind == "awning" and h > 1.2:
        raise ValueError("雨棚 height 是自身厚度，上限 1.2 米，下沿的离地高度应填入 up")
    if (not 0 <= up <= max(i["height_m"] for i in info["parts"])+.25 or
            kind == "window" and (min(w, h) < .3 or d > .4) or
            kind == "rail" and not .45 <= h <= 1.65 or
            kind in ("desk", "bench", "shelf") and (w < .3 or d < .22 or h < .3)):
        raise ValueError("构件高度或厚度异常")
    if inside and (not 0 < inset < 120 or abs(up) > .03 or h > 3.8):
        raise ValueError("室内落地构件必须从本层楼板起算")
    if not inside and (abs(inset) > .05 or up+h > max(i["height_m"] for i in info["parts"])+.35):
        raise ValueError("构件超出本楼外墙")
    shape = sh.from_wkb(target["shape"])
    extras = dict(role="inside" if inside else "fitting", parent_osm=key, parent_name=target["name"],
                  campus=target["campus"], part="实拍复原 · "+kind, photo_revision=stamp,
                  basis="双视角控制点量测，厚度拟合" if calibrated else "照片推定，尺寸待实测",
                  layer="实拍增量", refs="本机实拍档案", base_m=level)
    if inside:
        extras.update(storey=int(section), unit=section+"F", ceiling=False)
    new = Addition("Photo "+stamp, extras)
    for i in range(count):
        center = np.r_[start+tangent*(along+i*pitch), level+up]
        if inside:
            center += y*inset
            xy = np.array([(center+x*a*w+y*b*d)[:2] for a in (-.48, .48) for b in (-.48, .48)])
            if not sh.contains(shape, sh.points(xy)).all():
                raise ValueError("室内构件越过外轮廓或天井")
            support = _support(scene, key, section, xy, level)
            if not np.isfinite(support).all():
                raise ValueError("构件支脚下方没有本层楼板")
            _clear(scene, key, section, center, x, y, w, d, h)
        else:
            contact = _contact(scene, key, center, x, y, w, h)
            hit = contact[np.isfinite(contact)]
            if len(hit) < 2 or max(abs(hit)) > 1.5 or np.ptp(hit) > .7:
                raise ValueError("没有可稳定挂接的实际墙面")
            if calibrated and abs(float(offset @ inward)+float(np.median(hit))) > .25:
                raise ValueError("量测位置与实际墙面偏差过大")
            center -= y*(np.median(hit)+d/2-.008)
        _unit(new, kind, center, x, y, (w, d, h), op["material"])
    bounds = new.bounds()
    for prev in scene.additions:
        if prev.extras.get("parent_osm") == key and intersects(prev.bounds(), bounds):
            raise ValueError("与已生成构件包围盒重叠，需重新分组或定位")
    scene.additions.append(new)
    scene.ids.add(stamp)
    return dict(kind=kind, bounds=bounds.round(4).tolist(), center=bounds.mean(0).round(4).tolist(),
                axis=x.tolist(), calibrated=calibrated, changed=count, size=[w, d, h], part=stamp)
