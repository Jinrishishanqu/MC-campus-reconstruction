"""Sparse changes on a read-only campus Model. Serialize a complete, independently readable GLB."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
from collections import Counter

import numpy as np

from .catalog import Model
from model import enu

UP = np.array([0., 0., 1.])


def gltf(positions):
    return positions[..., [0, 2, 1]] * np.array([1, 1, -1])


def normalized(vectors):
    n = np.linalg.norm(vectors, axis=-1, keepdims=True)
    if (n < 1.e-9).any() or not np.isfinite(n).all():
        raise ValueError("出现退化几何")
    return vectors/n


@dataclass
class Addition:
    name: str
    extras: dict
    # Compound solids with flat shading. One triangle array per material.
    faces: dict = field(default_factory=dict)

    def quad(self, mat, corners):
        self.faces.setdefault(mat, []).extend(np.asarray(corners)[[[0, 1, 2], [0, 2, 3]]])

    def box(self, mat, center, size, axis):
        x, y, z = np.asarray(size)*.5
        if min(x, y, z) < .003:
            raise ValueError("构件尺寸过小")
        l, w, h = axis*x, np.cross(UP, axis)*y, UP*z
        p = np.array([center + i*l + j*w + k*h for k in (-1, 1)
                      for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            self.quad(mat, p[list(q)])

    def triangles(self):
        for name, faces in self.faces.items():
            t = np.asarray(faces, dtype=float)
            if t.ndim != 3 or t.shape[1:] != (3, 3) or not np.isfinite(t).all():
                raise ValueError("无效的三角面")
            yield name, t

    def bounds(self):
        p = np.concatenate([v for _, v in self.triangles()]).reshape(-1, 3)
        return np.stack([p.min(0), p.max(0)])


def intersects(a, b):
    return (a[0] <= b[1]).all() and (a[1] >= b[0]).all()


def samples(triangles, xy):
    """Top supporting height under each query in the selected layer, in ENU."""
    xy = np.atleast_2d(xy)
    z = np.full(len(xy), -np.inf)
    if not len(triangles):
        return z
    p, b, c = np.moveaxis(triangles, 1, 0)
    u, v = b-p, c-p
    det = u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]
    usable = np.flatnonzero(abs(det) > 1.e-7)
    p, u, v, det = (a[usable] for a in (p, u, v, det))
    for i, pt in enumerate(xy):
        dx, dy = (pt-p[:, :2]).T
        a = (dx*v[:, 1]-dy*v[:, 0])/det
        b = (dy*u[:, 0]-dx*u[:, 1])/det
        good = (a >= -1.e-5) & (b >= -1.e-5) & (a+b <= 1.00001)
        if good.any():
            z[i] = (p[:, 2]+a*u[:, 2]+b*v[:, 2])[good].max()
    return z


class Scene:
    def __init__(self, model):
        self.model = model
        self.main = np.asarray(model.doc["scenes"][0]["nodes"], dtype=int)
        box = enu(model.bounds)
        self.bounds = np.stack([box.min(axis=1), box.max(axis=1)], axis=1)
        self.mats = {m["name"]: i for i, m in enumerate(model.materials)}
        self.fixed = {}     # (original node, primitive) -> all vertices in ENU
        self.moved = {}     # node -> changed translation/scale
        self.topology = {}  # locally split faces, normals and UV without changing other instances
        self.additions = []
        self.ids = set()

    def fork(self):
        result = copy.copy(self)
        for k in ("fixed", "moved", "additions", "ids", "topology"):
            setattr(result, k, getattr(self, k).copy())
        return result

    def area(self, rect, roles=None):
        b = self.bounds[self.main]
        ids = self.main[((b[:, 0, :2] <= rect[1]).all(1) & (b[:, 1, :2] >= rect[0]).all(1))]
        for i in ids:
            e = self.model.nodes[i]["extras"]
            if roles is None or e["role"] in roles:
                yield int(i), e

    def vertices(self, i, j):
        if (i, j) in self.fixed:
            return self.fixed[i, j]
        m = self.model
        part = m.parts(i)[j]
        if i not in self.moved:
            return enu(m.world(i, part))
        node = self.moved[i]
        factor = np.asarray(node.get("scale", [1]*3)) / m.nodes[i].get("scale", [1]*3)
        return enu((part.positions*factor) @ m.linear[i].T + node.get("translation", [0]*3))

    def indices(self, i, j):
        if (i, j) in self.topology:
            return self.topology[i, j][0]
        return self.model.parts(i)[j].indices

    def crop(self, rect, roles=None):
        """Yield surface triangles only near the edit. Keep independent study scenes out."""
        for i, e in self.area(rect, roles):
            for j, part in enumerate(self.model.parts(i)):
                v = self.vertices(i, j)
                t = v[self.indices(i, j)]
                mask = (t[:, :, :2].min(1) <= rect[1]).all(1) & (t[:, :, :2].max(1) >= rect[0]).all(1)
                if mask.any():
                    yield e, part.material, t[mask]
        for obj in self.additions:
            if (roles is None or obj.extras["role"] in roles) and intersects(obj.bounds()[:, :2], rect):
                for name, t in obj.triangles():
                    yield obj.extras, name, t

    def surface(self, xy, road=False):
        xy = np.atleast_2d(xy)
        rect = np.stack([xy.min(0)-.05, xy.max(0)+.05])
        pieces = []
        for e, mat, t in self.crop(rect, {"land", "ground"}):
            if mat in ("lane", "cycleedge", "hedge", "wall", "metal", "water", "soil"):
                continue
            if road and mat not in ("road", "path", "paver", "plaza", "gravel", "redpath"):
                continue
            pieces.append(t)
        return samples(np.concatenate(pieces) if pieces else [], xy)

    def save(self, path):
        """Copy source arrays; only touch changed single-owner positions and normals."""
        path = Path(path)
        model = self.model
        doc = copy.deepcopy(model.doc)
        raw = bytearray(model.data)
        usage = Counter(int(k) for k in model.mesh_ids)
        access = Counter(a for mesh in doc["meshes"] for p in mesh["primitives"] for a in p["attributes"].values())
        views = Counter(a["bufferView"] for a in doc["accessors"])

        def replace(aid, value):
            acc = doc["accessors"][aid]
            view = doc["bufferViews"][acc["bufferView"]]
            if access[aid] != 1 or views[acc["bufferView"]] != 1 or acc["componentType"] != 5126:
                raise ValueError("禁止原位改写共享顶点")
            start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
            a = np.asarray(value, dtype="<f4")
            if not np.isfinite(a).all() or a.shape != (acc["count"], 3) or a.nbytes > view["byteLength"]:
                raise ValueError("写入顶点不合法")
            raw[start:start+a.nbytes] = a.tobytes()
            if "min" in acc:
                acc.update(min=a.min(0).tolist(), max=a.max(0).tolist())

        rebuilt, detached = [], {}
        for (i, j), vertices in sorted(self.fixed.items()):
            k = model.nodes[i]["mesh"]
            if model.nodes[i]["extras"].get("family") == "window":
                if i not in detached:
                    # A single opening must never modify other users of the source mesh.
                    if i in self.moved:
                        raise ValueError("不能同时移动并拆分窗墙")
                    clone = copy.deepcopy(doc["meshes"][k])
                    clone["name"] = f"Photo window {i}"
                    detached[i] = len(doc["meshes"])
                    doc["nodes"][i]["mesh"] = detached[i]
                    doc["meshes"].append(clone)
                k = detached[i]
            elif usage[k] != 1:
                raise ValueError("禁止修改共享地形网格")
            prim = doc["meshes"][k]["primitives"][j]
            attrs = prim["attributes"]
            part = model.parts(i)[j]
            loc = ((gltf(vertices)-model.offset[i]) @ np.linalg.inv(model.linear[i]).T).astype("<f4")
            ids, source_normals, uv = self.topology.get((i, j), (part.indices, part.normals, part.uv))
            changed = np.ones(len(loc), dtype=bool)
            changed[:len(part.positions)] = np.any(loc[:len(part.positions)] != part.positions, axis=1)
            a, b, c = np.moveaxis(loc[ids], 1, 0)
            flat = np.cross(b-a, c-a)
            normals = source_normals.copy()
            # Preserve the author's split normals outside the affected one-ring.
            ring = np.unique(ids[changed[ids].any(axis=1)])
            sums = np.zeros_like(normals)
            for cols in ids.T:
                np.add.at(sums, cols, flat)
            ring = ring[np.linalg.norm(sums[ring], axis=1) > 1.e-7]
            normals[ring] = normalized(sums[ring])
            if (i, j) in self.topology or i in detached:
                rebuilt.append((prim, loc, normals, uv, ids))
            else:
                replace(attrs["POSITION"], loc)
                replace(attrs["NORMAL"], normals)
        for i, node in self.moved.items():
            doc["nodes"][i] = node

        def add_array(a, kind, position=False):
            indices = kind == "SCALAR"
            a = np.ascontiguousarray(a, dtype="<u4" if indices else "<f4")
            raw.extend(b"\0"*(-len(raw) % 4))
            doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=a.nbytes,
                                           target=34963 if indices else 34962))
            raw.extend(a.tobytes())
            acc = dict(bufferView=len(doc["bufferViews"])-1, componentType=5125 if indices else 5126,
                       type=kind, count=len(a))
            if position:
                acc.update(min=a.min(0).tolist(), max=a.max(0).tolist())
            doc["accessors"].append(acc)
            return len(doc["accessors"])-1

        for prim, loc, normals, uv, ids in rebuilt:
            attrs = prim["attributes"]
            if set(attrs) - {"POSITION", "NORMAL", "TEXCOORD_0"}:
                raise ValueError("网格含不支持的顶点属性")
            attrs["POSITION"] = add_array(loc, "VEC3", True)
            attrs["NORMAL"] = add_array(normals, "VEC3")
            if uv is not None:
                attrs["TEXCOORD_0"] = add_array(uv, "VEC2")
            prim["indices"] = add_array(ids.ravel(), "SCALAR")

        for new in self.additions:
            parts = []
            center = new.bounds().mean(0)
            for mat, triangles in new.triangles():
                t = gltf(triangles-center)
                a, b, c = np.moveaxis(t, 1, 0)
                norm = normalized(np.cross(b-a, c-a))
                pos = t.reshape(-1, 3)
                uv = np.column_stack([(triangles[:, :, 1]+triangles[:, :, 0]).ravel(),
                                      (triangles[:, :, 2]+triangles[:, :, 1]).ravel()])
                attr = {"POSITION": add_array(pos, "VEC3", True),
                        "NORMAL": add_array(np.repeat(norm, 3, axis=0), "VEC3"),
                        "TEXCOORD_0": add_array(uv, "VEC2")}
                parts.append(dict(attributes=attr, material=self.mats[mat],
                                  indices=add_array(np.arange(len(pos)), "SCALAR")))
            doc["meshes"].append(dict(name=new.name, primitives=parts))
            doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
            doc["nodes"].append(dict(name=new.name, extras=new.extras, mesh=len(doc["meshes"])-1,
                                     translation=gltf(center).tolist()))
        doc["buffers"][0]["byteLength"] = len(raw)
        raw.extend(b"\0"*(-len(raw) % 4))
        data = json.dumps(doc, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
        data += b" "*(-len(data) % 4)
        path.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            tmp = Path(f.name)
        try:
            with tmp.open("wb") as f:
                f.write(struct.pack("<4sIIII", b"glTF", 2, 28+len(data)+len(raw), len(data), 0x4e4f534a))
                f.write(data)
                f.write(struct.pack("<II", len(raw), 0x004e4942))
                f.write(raw)
            del raw, doc
            reread = Model(tmp)
            if len(reread.nodes) != len(model.nodes) + len(self.additions) or (
                    reread.doc["scenes"][1:] != model.doc["scenes"][1:]):
                raise ValueError("场景或节点重读不一致")
            for (i, j), expected in self.fixed.items():
                if np.max(abs(enu(reread.world(i, reread.parts(i)[j]))-expected)) > .0005:
                    raise ValueError("网格回读坐标偏差")
            for i in self.moved:
                for j, part in enumerate(reread.parts(i)):
                    if np.max(abs(enu(reread.world(i, part))-self.vertices(i, j))) > .0005:
                        raise ValueError("变换回读偏差")
            for index, new in enumerate(self.additions, len(model.nodes)):
                if np.max(abs(reread.bounds_enu(index)-new.bounds())) > .0005:
                    raise ValueError("构件回读坐标偏差")
            os.replace(tmp, path)
            return reread.stats()
        finally:
            tmp.unlink(missing_ok=True)
