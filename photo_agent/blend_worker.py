"""Apply a checked GLB delta to its matching native Blender base, in an isolated bpy process."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import json
import hashlib

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"campus"))
from model import Model, enu  # noqa: E402


def geometry(model, i, name):
    """Rebuild only affected meshes. The GLB already carries split normals and per-corner UV seams."""
    coords, normals, faces, uv, mats, labels = [], [], [], [], [], []
    start = 0
    for j, part in enumerate(model.parts(i)):
        coords.append(enu(part.positions))
        normals.append(enu(part.normals))
        faces.append(part.indices.astype(np.int32)+start)
        if part.uv is not None:
            st = part.uv.copy()
            st[:, 1] = 1.-st[:, 1]
            uv.append(st[part.indices].reshape(-1, 2))
        else:
            uv.append(np.zeros((part.indices.size, 2), dtype=np.float32))
        start += len(part.positions)
        mats.append(bpy.data.materials[part.material])
        labels.append(np.full(len(part.indices), j, dtype=np.int32))
    v = np.concatenate(coords).astype(np.float32)
    indices = np.concatenate(faces).astype(np.int32)
    mesh = bpy.data.meshes.new(name)
    for mat in mats:
        mesh.materials.append(mat)
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set("co", v.ravel())
    mesh.loops.add(indices.size)
    mesh.loops.foreach_set("vertex_index", indices.ravel())
    mesh.polygons.add(len(indices))
    mesh.polygons.foreach_set("loop_start", np.arange(0, indices.size, 3, dtype=np.int32))
    mesh.polygons.foreach_set("material_index", np.concatenate(labels))
    mesh.update(calc_edges=True)
    texcoords = mesh.uv_layers.new(name="UVMap")
    texcoords.data.foreach_set("uv", np.concatenate(uv).astype("f").ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(indices), dtype=np.bool_))
    mesh.normals_split_custom_set_from_vertices(np.concatenate(normals).tolist())
    if len(mesh.polygons) != len(indices) or len(mesh.vertices) != len(v):
        raise ValueError("Blender topology mismatch")
    return mesh


def verify_object(scene, model, i):
    node = model.nodes[i]
    ob = scene.objects[node["name"]]
    if ob.type != "MESH" or len(ob.data.polygons) < 1:
        raise ValueError("missing Blender mesh")
    m = np.array(ob.matrix_world)
    box = np.asarray(ob.bound_box)
    pts = box @ m[:3, :3].T + m[:3, 3]
    actual = np.stack([pts.min(0), pts.max(0)])
    if np.max(abs(model.bounds_enu(i)-actual)) > .0015:
        raise ValueError(f"native transform mismatch {i} {node['name']}")


def main(folder, source, version):
    if (folder / "CSU.blend").exists():
        raise FileExistsError("native export already exists")
    meta = json.loads((version / "scene.json").read_bytes())
    info = json.loads((version / "version.json").read_bytes())
    verification = json.loads((source / "verification.json").read_bytes())
    with (source / "CSU.blend").open("rb") as f:
        if (verification["sha256"] != info["base"] or
                hashlib.file_digest(f, "sha256").hexdigest() != verification["blend_sha256"]):
            raise ValueError("native base verification failed")
    model = Model(folder / "CSU.glb")
    if model.digest != info["stats"]["sha256"]:
        raise ValueError("wrong revision supplied to Blender")
    bpy.ops.wm.open_mainfile(filepath=str(source / "CSU.blend"), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    if scene.get("study"):
        raise ValueError("opened independent scene")
    cameras = {s.name: sum(o.type == "CAMERA" for o in s.objects) for s in bpy.data.scenes}
    original_count = len(scene.objects)
    first = len(model.nodes)-len(meta["additions"])
    changed = {i for i, _, _ in meta["fixed"]}
    for i in changed:
        name = model.nodes[i]["name"]
        ob = scene.objects[name]
        window = model.nodes[i]["extras"].get("family") == "window"
        if (ob.data.users > 1 and not window) or ob.modifiers or ob.parent:
            raise ValueError("unsafe source object " + name)
        ob.data = geometry(model, i, name + (" · 实拍窗洞" if window else " · 实拍高程"))
        ob["photo_version"] = version.name
    for key in meta["moved"]:
        i = int(key)
        node = model.nodes[i]
        ob = scene.objects[node["name"]]
        if ob.parent:
            raise ValueError("non-flat node")
        ob.location = enu(np.array(node.get("translation", [0, 0, 0])))
        ob.scale = np.array(node.get("scale", [1, 1, 1]))[[0, 2, 1]]
        ob["photo_version"] = version.name
        changed.add(i)
    if first < len(model.nodes):
        extra = bpy.data.collections.new("24 | 实拍增量 " + version.name[:10])
        scene.collection.children.link(extra)
        for i in range(first, len(model.nodes)):
            node = model.nodes[i]
            ob = bpy.data.objects.new(node["name"], geometry(model, i, node["name"]))
            extra.objects.link(ob)
            ob.location = enu(np.asarray(node["translation"]))
            for key, value in node["extras"].items():
                ob[key] = value
            changed.add(i)
    scene["photo_version"] = version.name
    scene["photo_glb_sha256"] = model.digest
    bpy.context.view_layer.update()
    for i in changed:
        verify_object(scene, model, i)
    dest = folder / "CSU.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, relative_remap=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest), use_scripts=False, load_ui=False)
    scene = bpy.context.scene
    if (scene["photo_glb_sha256"] != model.digest or len(scene.objects) != original_count+len(meta["additions"])
            or cameras != {s.name: sum(o.type == "CAMERA" for o in s.objects) for s in bpy.data.scenes}):
        raise ValueError("native scene re-read failed")
    for i in changed:
        verify_object(scene, model, i)
    with dest.open("rb") as f:
        checksum = hashlib.file_digest(f, "sha256").hexdigest()
    result = dict(sha256=checksum, source_glb=model.digest, changed_objects=len(changed),
                  main_scene=len(scene.objects), cameras=cameras)
    (folder/"blend-check.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path)
    p.add_argument("source", type=Path)
    p.add_argument("version", type=Path)
    args = p.parse_args()
    main(args.out, args.source, args.version)
