"""Verify and copy a usable project database without the incoming originals or model weights."""
from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
import uuid

from .catalog import baseline, base_path
from .intake import checked_jpeg
from .report import generate
from .store import Store, json_file, now, sha
from . import versions


def _within(root, name):
    path = root / name
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("工作库文件缺失或越界 " + str(name))
    return path


def _bank(store):
    ref = store.get("references")
    if not ref:
        return []
    if not re.fullmatch(r"[0-9a-f]{24}", ref["id"]):
        raise ValueError("图像索引编号无效")
    root = Path("references") / ref["id"]
    meta, mapping, index = [_within(store.home, root / name) for name in ("meta.json", "mapping.json", "index.npz")]
    if (json.loads(meta.read_bytes()) != ref or len(json.loads(mapping.read_bytes())) != ref["size"] or
            sha(index) != ref["index"]):
        raise ValueError("参考库与档案不一致")
    return [meta, mapping, index, *[_within(store.home, root / f"{i}.npz") for i in range(ref["size"])]]


def audit(store, full=False):
    if store.db.execute("PRAGMA quick_check").fetchone()[0] != "ok" or store.db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("SQLite 或对象关联检查失败")
    head = store.get("head")
    base = store.get("base")
    if sha(base_path(store)) != base["sha256"] or sha(store.home / "base/views.json") != base["views"]:
        raise ValueError("模型基线或地形视图档案已损坏")
    catalogue = json.loads((store.home/"base/views.json").read_bytes())
    parts = sum(len(json.loads(r[0])["parts"]) for r in store.db.execute(
        "SELECT details FROM targets WHERE kind='building'"))
    if catalogue["sha256"] != base["sha256"] or catalogue["buildings"] != parts:
        raise ValueError("基线模型与逐楼档案不一致")
    checked, stale = 0, []
    for row in store.db.execute("SELECT * FROM photos WHERE state!='withheld'"):
        checked_jpeg(store, row)
        checked += 1
    _bank(store)
    hist = {r["id"]: r for r in versions.history(store)["versions"]}
    if head != "base" and hist.get(head, {}).get("state") != "accepted":
        raise ValueError("当前指针没有对应的已验收版本")
    model = baseline(store) if full and hist else None
    for rev, info in hist.items():
        if info["state"] not in ("accepted", "candidate", "declined"):
            raise ValueError("未知版本状态")
        parent = info["parent"]
        if parent != "base" and hist.get(parent, {}).get("state") != "accepted":
            raise ValueError("版本缺少已验收的父版本")
        seen = {rev}
        while parent != "base":
            if parent in seen or parent not in hist:
                raise ValueError("版本链存在环或断点")
            seen.add(parent)
            parent = hist[parent]["parent"]
        doc = versions.manifest(store, rev)
        if info["state"] == "candidate":
            if info["parent"] != head:
                stale.append(rev)
            else:
                try:
                    for item in doc["changes"]:
                        versions._proof(store, item)
                except ValueError:
                    stale.append(rev)
        if full:
            with tempfile.TemporaryDirectory(dir=store.home) as tmp:
                stats = versions.restore(store, rev, model).save(Path(tmp)/"verify.glb")
                if stats["sha256"] != doc["stats"]["sha256"]:
                    raise ValueError("快照重建后模型摘要不同 " + rev)
    return dict(ok=True, head=head, photos=checked, revisions=len(hist), rebuilt=len(hist) if full else 0,
                baseline=base["sha256"], parts=parts, stale_candidates=stale,
                references=store.get("references", {}).get("size", 0))


def backup(store, dest=None):
    """Snapshot SQLite first, then copy only that snapshot's immutable objects."""
    suffix = now()[:19].replace(":", "")+"-"+uuid.uuid4().hex[:6]
    dest = Path(dest or store.home.with_name(store.home.name+"-backup-"+suffix)).resolve()
    if dest.exists() or dest.is_relative_to(store.home):
        raise ValueError("备份路径必须是工作库以外的新目录")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out = Path(tmp)/"copy"
        out.mkdir()
        db = sqlite3.connect(out/"catalog.sqlite3")
        try:
            store.db.backup(db)
        finally:
            db.close()

        def copy(relative):
            src = _within(store.home, relative)
            dst = out / src.relative_to(store.home)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
            if src.stat().st_size != dst.stat().st_size:
                raise ValueError("本机备份长度不一致")

        for part in ("CSU.glb", "views.json"):
            copy(Path("base") / part)
        with Store(out) as saved:
            for r in saved.db.execute("SELECT hash FROM photos WHERE state!='withheld'"):
                copy(store.object(r["hash"]).relative_to(store.home))
            for row in versions.history(saved)["versions"]:
                rev = row["id"]
                rel = versions.folder(saved, rev).relative_to(out)
                copy(rel/"version.json")
                for name in versions.manifest(saved, rev, verify=False)["files"]:
                    if Path(name).is_absolute() or ".." in Path(name).parts:
                        raise ValueError("版本文件路径越界")
                    copy(rel / name)
            if saved.get("references"):
                if saved.get("references") != store.get("references"):
                    raise ValueError("参考库正在切换，请在索引完成后备份")
                for src in _bank(store):
                    copy(src.relative_to(store.home))
            for path in (store.home/"runs").glob("*/report.json"):
                if not re.fullmatch(r"[a-f0-9]{18}", path.parent.name):
                    continue
                report = json.loads(path.read_bytes())
                if "finished" not in report:
                    continue
                copy(path.relative_to(store.home))
                for image in path.parent.glob("group-*/*.png"):
                    if (re.fullmatch(r"group-\d+", image.parent.name) and
                            re.fullmatch(r"(before|after|delta|survey|opening-[0-3])\.png", image.name)):
                        copy(image.relative_to(store.home))
            (out/"inbox").mkdir()
            result = audit(saved)
            with saved.transaction():
                saved.log("backup", result["head"], result)
            json_file(out/"snapshot.json", dict(created=now(), **result))
            generate(saved)
        out.rename(dest)
    return dict(folder=str(dest), **result)
