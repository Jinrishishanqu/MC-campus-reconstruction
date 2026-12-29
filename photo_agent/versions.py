"""Content-addressed, compact scene snapshots and an atomic local release pointer."""
from __future__ import annotations

import contextlib
import gzip
import io
import json
from pathlib import Path
import re
import shutil
import tempfile

import numpy as np
import shapely as sh

from .catalog import baseline, base_path
from .intake import checked_jpeg
from .land import field, verify_batch
from .scene import Addition, Scene
from .store import digest, now, json_file, sha


def setup(store):
    store.db.execute("""CREATE TABLE IF NOT EXISTS versions(
        id TEXT PRIMARY KEY, parent TEXT NOT NULL, time TEXT NOT NULL, state TEXT NOT NULL,
        sha TEXT NOT NULL, summary TEXT NOT NULL)""")


def history(store):
    setup(store)
    return dict(head=store.get("head"), base=store.get("base")["sha256"],
                versions=[dict(r) for r in store.db.execute("SELECT * FROM versions ORDER BY rowid DESC")])


def folder(store, rev):
    if not re.fullmatch("[a-f0-9]{24}", rev):
        raise ValueError("无效版本编号")
    return store.home / "versions" / rev


def manifest(store, rev, verify=True):
    setup(store)
    row = store.db.execute("SELECT sha,parent FROM versions WHERE id=?", (rev,)).fetchone()
    if not row:
        raise ValueError("没有这个版本")
    root = folder(store, rev)
    info = json.loads((root / "version.json").read_bytes())
    if (digest(info) != row["sha"] or not row["sha"].startswith(rev) or info["parent"] != row["parent"]
            or info["base"] != store.get("base")["sha256"]):
        raise ValueError("版本摘要、父版本或基线不匹配")
    if verify:
        for name, expected in info["files"].items():
            file = (root / name).resolve()
            if not file.is_relative_to(root.resolve()) or sha(file) != expected:
                raise ValueError("快照或验收图不完整 " + name)
    return info


def lineage(store, rev):
    seen = set()
    while rev != "base":
        if rev in seen:
            raise ValueError("版本链异常")
        seen.add(rev)
        info = manifest(store, rev, verify=False)
        yield rev, info
        rev = info["parent"]


def freeze(scene, root):
    # Snapshot the resulting arrays, not a script which might behave differently next year.
    arrays, fixed, meshes = {}, [], []
    for (i, j), positions in sorted(scene.fixed.items()):
        k = f"m{i}_{j}"
        arrays[k] = positions
        if (i, j) in scene.topology:
            faces, normals, uv = scene.topology[i, j]
            arrays[k+"i"] = faces
            arrays[k+"n"] = normals
            if uv is not None:
                arrays[k+"t"] = uv
        fixed.append([i, j, k])
    for i, new in enumerate(scene.additions):
        parts = []
        for j, (mat, t) in enumerate(new.triangles()):
            k = f"o{i}_{j}"
            arrays[k] = t
            parts.append([mat, k])
        meshes.append([new.name, new.extras, parts])
    np.savez_compressed(root / "geometry.npz", **arrays)
    json_file(root / "scene.json", dict(fixed=fixed, moved=scene.moved, additions=meshes, ids=sorted(scene.ids)))


def restore(store, rev, model=None):
    if model is None:
        model = baseline(store)
    if model.digest != store.get("base")["sha256"]:
        raise ValueError("快照基线失配")
    scene = Scene(model)
    if rev == "base":
        return scene
    manifest(store, rev)
    root = folder(store, rev)
    meta = json.loads((root / "scene.json").read_bytes())
    with np.load(root / "geometry.npz", allow_pickle=False) as arrays:
        for i, j, key in meta["fixed"]:
            scene.fixed[i, j] = arrays[key]
            if key+"i" in arrays:
                scene.topology[i, j] = arrays[key+"i"], arrays[key+"n"], arrays.get(key+"t")
        for name, e, parts in meta["additions"]:
            scene.additions.append(Addition(name, e, {m: arrays[k] for m, k in parts}))
    scene.moved = {int(i): n for i, n in meta["moved"].items()}
    scene.ids = set(meta["ids"])
    return scene


def _proof(store, item):
    if (item["review"]["verdict"] != "accept" or item["review"]["issues"] or
            item["review"]["confidence"] < .8 or not item["comparison"] or not item["change"]["changed"]):
        raise ValueError("不符合验收条件")
    group = item["group"]
    cited = item["photos"]
    if len(set(cited)) < 2:
        raise ValueError("证据数量不足")
    current = []
    for key in cited:
        row = store.photo(key)
        current.append((row["hash"], row["meta"], row["quality"], row["source"]))
        if row["state"] != "ready" or any(row[k] != group[k] for k in ("target", "area", "section", "series")):
            raise ValueError("证据归属或可用性已发生变化")
        checked_jpeg(store, row)
    if digest(current) != item["evidence_state"]:
        raise ValueError("量测、来源或照片元数据变动，需重新复核")


def _archive(store, item, out):
    """Freeze what was measured at review time, separately from mutable photo notes."""
    from .tools import checked_result
    evidence = []
    for key in item["photos"]:
        row = store.photo(key)
        meta = json.loads(row["meta"])
        evidence.append(dict(id=key, source=row["source"], batch=row["batch"],
                             quality=json.loads(row["quality"]),
                             annotations={k: meta[k] for k in ("date", "note", "survey", "anchors") if k in meta}))
    train = item["photos"][:-1] if item.get("holdout") else item["photos"]
    tools = [checked_result(store, job, train) for job in item.get("jobs", [])]
    json_file(out/"evidence.json", dict(photos=evidence, holdout=item.get("holdout", False), tools=tools))


def adjust_routes(scene, routes, changes):
    """Update affected sections, including neighbours. Preserve station labels and distinct decks."""
    results = []
    for change in changes:
        if "profile" in change:
            new = change["profile"]
            if any(r["key"] == new["key"] for r in routes):
                raise ValueError("新增步道编号冲突")
            routes.append(new)
            results.append(new["key"])
        if "field" not in change:
            continue
        fit = change["field"]
        rect = np.asarray(change["bounds"])[:, :2]
        for route in routes:
            rows = np.asarray(route["points"], dtype=float)
            near = ((rows[:, 1:3] >= rect[0]) & (rows[:, 1:3] <= rect[1])).all(1)
            if not near.any():
                continue
            ids = np.flatnonzero(near)
            shift = field(rows[ids, 1:3], fit)
            hit = np.linalg.norm(shift, axis=1) > .0005
            if not hit.any():
                continue
            old = rows.copy()
            rows[ids[hit], 1:4] += shift[hit]
            xy = rows[:, 1:3]
            if not sh.LineString(xy).is_simple and sh.LineString(old[:, 1:3]).is_simple:
                raise ValueError("改动引起路线自交")
            delta = np.linalg.norm(np.diff(xy, axis=0), axis=1)
            if np.any((delta < .0001) & (np.diff(old[:, 0]) > .002)):
                raise ValueError("路线有断点或重合点")
            rows[1:, 0] = rows[0, 0]+np.cumsum(delta)
            h = rows[:, 3]
            jumps = abs(np.diff(h))
            if (jumps > np.maximum(.19, abs(np.diff(old[:, 3]))+.075)).any():
                raise ValueError("路线出现新的异常高差")
            route.update(points=rows.round(3).tolist(),
                         length_m=round(float(rows[-1, 0]+.008), 3),
                         low_m=round(float(h.min()), 3), high_m=round(float(h.max()), 3),
                         change_m=round(float(h[-1]-h[0]), 3),
                         max_jump_m=round(float(jumps.max()), 3))
            results.append(route["key"])
    # Re-sample the final mesh rather than comparing only the analytic deformation.
    for route in routes:
        if route["key"] not in results:
            continue
        pts = np.asarray(route["points"])
        mask = np.zeros(len(pts), dtype=bool)
        for c in changes:
            if "field" in c:
                mask |= np.linalg.norm(field(pts[:, 1:3], c["field"]), axis=1) > .002
        if mask.any():
            actual = scene.surface(pts[mask, 1:3])
            if not np.isfinite(actual).all() or np.max(abs(actual-pts[mask, 3])) > .13:
                raise ValueError("修改后地面与路线不再吻合，需复查分层 " + route["key"])
    return sorted(set(results))


def parent_routes(store, rev):
    if rev == "base":
        path = store.home / "base/views.json"
        if sha(path) != store.get("base")["views"]:
            raise ValueError("基线视图索引已变化")
        return json.loads(path.read_bytes())["routes"]
    manifest(store, rev)
    return json.loads((folder(store, rev) / "routes.json").read_bytes())["profiles"]


def stage(store, parent, scene, items, *, provider, model, reviewer):
    """Only reviewed items enter a batch snapshot. A failed write never advances HEAD."""
    setup(store)
    if not items or store.get("head") != parent:
        raise ValueError("没有可验收变更或任务基线已过期")
    for item, _ in items:
        _proof(store, item)
    verify_batch(scene, [item for item, _ in items])
    root = store.home / "versions"
    root.mkdir(exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="pending-", dir=root))
    try:
        changes = []
        for i, (item, preview) in enumerate(items):
            out = tmp / f"review-{i+1}"
            out.mkdir()
            for name in ("before.png", "after.png", "delta.png"):
                shutil.copyfile(preview / name, out / name)
            if item["change"].get("survey_view"):
                shutil.copyfile(preview/"survey.png", out/"survey.png")
            for k in range(len(item.get("window_candidates", []))):
                name = f"opening-{k}.png"
                shutil.copyfile(preview / name, out / name)
            _archive(store, item, out)
            changes.append(item)
        routes = parent_routes(store, parent)
        affected = adjust_routes(scene, routes, [x["change"] for x in changes])
        freeze(scene, tmp)
        stats = scene.save(tmp / "check.glb")
        if stats["sha256"] == (store.get("base")["sha256"] if parent == "base" else
                               manifest(store, parent, False)["stats"]["sha256"]):
            raise ValueError("与父版本几何相同")
        (tmp / "check.glb").unlink()
        json_file(tmp / "routes.json", dict(source_sha256=stats["sha256"], profiles=routes,
                                             columns=["distance_m", "east_m", "north_m", "height_m"]))
        hashes = {f.relative_to(tmp).as_posix(): sha(f) for f in tmp.rglob("*") if f.is_file()}
        info = dict(format=1, created=now(), parent=parent, base=scene.model.digest, stats=stats,
                    provider=provider, model=model, reviewer=reviewer, changes=changes, affected_routes=affected,
                    files=hashes)
        checksum = digest(info)
        rev = checksum[:24]
        json_file(tmp / "version.json", info)
        with store.transaction():
            if store.get("head") != parent:
                raise ValueError("并发更新，需基于当前版本重新运行")
            for entry in changes:
                _proof(store, entry)
            tmp.rename(folder(store, rev))
            store.db.execute("INSERT INTO versions VALUES(?,?,?,?,?,?)",
                             (rev, parent, info["created"], "candidate", checksum,
                              ", ".join(c["group"]["target"] + " " + c["change"]["kind"] for c in changes)))
            store.log("candidate", rev, dict(parent=parent, sha=checksum))
        return rev
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


def promote(store, rev, automatic=False):
    setup(store)
    with store.transaction():
        info = manifest(store, rev)
        state = store.db.execute("SELECT state FROM versions WHERE id=?", (rev,)).fetchone()[0]
        if state != "candidate" or store.get("head") != info["parent"]:
            raise ValueError("候选已使用或父版本已过期，请重新生成")
        if sha(base_path(store)) != info["base"]:
            raise ValueError("基线文件变动")
        for item in info["changes"]:
            _proof(store, item)
            if automatic and not item["auto"]:
                raise ValueError("本批存在需人工核对的推定或高影响改动")
        store.set("head", rev)
        store.db.execute("UPDATE versions SET state='accepted' WHERE id=?", (rev,))
        store.log("promote", rev, dict(parent=info["parent"], automatic=automatic))
    return dict(head=rev, previous=info["parent"])


def switch(store, rev=None):
    setup(store)
    with store.transaction():
        old = store.get("head")
        if rev is None:
            if old == "base":
                raise ValueError("已经在基线")
            rev = manifest(store, old, verify=False)["parent"]
        if rev != "base":
            manifest(store, rev)
            if store.db.execute("SELECT state FROM versions WHERE id=?", (rev,)).fetchone()[0] != "accepted":
                raise ValueError("不能切换到未验收版本")
        if sha(base_path(store)) != store.get("base")["sha256"]:
            raise ValueError("基线文件变动")
        store.set("head", rev)
        store.log("switch", rev, dict(previous=old))
    return dict(head=rev, previous=old)


def native(store, rev, out, source):
    from .store import ROOT
    from .tools import clean_env
    import subprocess
    import sys
    source = Path(source or ROOT/"output/campus").resolve()
    if not (source/"verification.json").is_file() or not (source/"CSU.blend").is_file():
        raise ValueError("缺匹配的 Blender 原工程和 verification.json，请提供 --blend-source 目录")
    if rev == "base":
        verification = json.loads((source/"verification.json").read_bytes())
        if (verification["sha256"] != store.get("base")["sha256"] or
                sha(source/"CSU.blend") != verification["blend_sha256"]):
            raise ValueError("Blender 基线与发布模型不符")
        shutil.copyfile(source/"CSU.blend", out/"CSU.blend")
        return
    with (store.home/"blend.log").open("wb") as log:
        try:
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(Path(__file__).with_name("blend_worker.py")),
                            str(out), str(source), str(folder(store, rev))], env=clean_env(), stdout=log,
                           stderr=subprocess.STDOUT, timeout=900, check=True)
        except subprocess.SubprocessError as exc:
            raise RuntimeError("Blender 导出或重读失败，见工作库 blend.log") from exc


def export(store, rev, dest=None, html=False, blend=False, source=None):
    rev = rev or store.get("head")
    if rev == "base":
        expected = store.get("base")["sha256"]
    else:
        info = manifest(store, rev)
        expected = info["stats"]["sha256"]
    dest = Path(dest or store.home / "exports" / rev).resolve()
    if dest.exists():
        raise ValueError("请选择新的导出目录，已有导出不会被覆盖")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out = Path(tmp) / "model"
        out.mkdir()
        path = out / "CSU.glb"
        if rev == "base":
            shutil.copyfile(base_path(store), path)
        else:
            restore(store, rev).save(path)
        if sha(path) != expected:
            raise ValueError("重建的 GLB 摘要不同，停止交付")
        if blend:
            native(store, rev, out, source)
        views = store.home / "base/views.json"
        if sha(views) != store.get("base")["views"]:
            raise ValueError("视图档案已损坏")
        data = json.loads(views.read_bytes())
        routes = parent_routes(store, rev)
        data.update(sha256=expected, routes=routes, rawBytes=path.stat().st_size, version="photo-"+rev[:10])
        json_file(out / "routes.json", dict(source_sha256=expected, profiles=routes,
                                             columns=["distance_m", "east_m", "north_m", "height_m"]))
        json_file(out / "revision.json", dict(id=rev, sha256=expected, source=store.get("base"),
                                               ancestry=[k for k, _ in lineage(store, rev)]))
        if html:
            import preview
            packed = gzip.compress(path.read_bytes(), compresslevel=5, mtime=0)
            data["size"] = len(packed)
            with contextlib.redirect_stdout(io.StringIO()):
                preview.offline(out, data, packed, preview.engine_files(None))
        else:
            data["size"] = None
        json_file(out / "views.json", data)
        out.rename(dest)
    return dict(revision=rev, folder=str(dest), sha256=expected)


def network_shapes(store, rev):
    """Replay the same horizontal displacement on the route graph and the walk index."""
    from collections import defaultdict
    import shapely as sh
    if rev == "base":
        return {}, {}
    lines, paths = {}, defaultdict(list)
    for _, doc in reversed(list(lineage(store, rev))):
        for entry in doc["changes"]:
            change = entry["change"]
            if change["kind"] == "walkway":
                paths[entry["group"]["target"]].append(change["path"])
            if change["kind"] != "align":
                continue
            area = sh.box(*np.asarray(change["bounds"])[:, :2].ravel())
            for row in store.db.execute("SELECT id,shape FROM targets WHERE kind='road'"):
                geom = lines.get(row["id"], sh.from_wkb(row["shape"]))
                if geom.intersects(area):
                    lines[row["id"]] = sh.transform(sh.segmentize(geom, 1.),
                        lambda xy: xy+field(xy, change["field"])[:, :2])
    for route in parent_routes(store, rev):
        lines["route/"+route["key"]] = sh.LineString(np.asarray(route["points"])[:, 1:3])
    return lines, dict(paths)


def decline(store, rev, reason):
    setup(store)
    if not reason.strip():
        raise ValueError("请简述退回原因")
    with store.transaction():
        row = store.db.execute("UPDATE versions SET state='declined' WHERE id=? AND state='candidate'", (rev,))
        if not row.rowcount:
            raise ValueError("只能退回待采纳的候选")
        store.log("decline", rev, dict(reason=reason[:1000]))
    return dict(revision=rev, state="declined", head=store.get("head"))
