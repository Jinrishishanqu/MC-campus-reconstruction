"""Apply explicit corrections from the offline viewer as one local, reversible transaction."""
from __future__ import annotations

import json
from pathlib import Path
import re
import uuid

from .intake import AREAS, _document, checked_jpeg, status, validate
from .store import digest, dump

FORMAT = "csu-photo-notes-1"
INPUTS = {"target", "area", "section", "series", "note", "anchors", "survey"}
FIELDS = ("target", "area", "section", "series", "state", "source", "meta")


def fingerprint(row):
    return digest([row["hash"], row["quality"], *[row[k] for k in FIELDS]])


def fields(row):
    meta = json.loads(row["meta"])
    return dict(note=meta.get("note", ""), anchors=meta.get("anchors", []), survey=meta.get("survey", []))


def _prepare(store, change):
    if (not isinstance(change, dict) or set(change) - INPUTS - {"id", "expected"} or
            not INPUTS.intersection(change) or not isinstance(change.get("id"), str) or
            not re.fullmatch(r"[0-9a-f]{64}", change["id"])):
        raise ValueError("无效标注或未知字段")
    row = store.photo(change["id"])
    if row["state"] == "withheld":
        raise ValueError("待授权照片不允许标注或重新启用")
    if change.get("expected") != fingerprint(row):
        raise ValueError("标注依据已过期，刷新工作台重新核对 " + row["hash"][:12])
    checked_jpeg(store, row)
    before = {k: row[k] for k in FIELDS}
    owner = change.get("target", row["target"])
    if not isinstance(owner, str):
        raise ValueError("请先选定具体对象")
    target = store.target(owner)
    area = change.get("area", row["area"])
    if area not in AREAS[target["kind"]]:
        raise ValueError("对象与照片类别不一致")
    patch = {k: change[k] for k in INPUTS if k in change}
    validate(patch)
    section = change.get("section", row["section"]).strip()
    series = change.get("series", row["series"]).strip()
    meta = dict(json.loads(row["meta"]), **patch)
    meta.update(target=owner, area=area, section=section, series=series)
    validate(meta)
    if meta.get("survey") and area not in ("road", "terrain"):
        raise ValueError("建筑量测使用图上控制点，地面测点请归到相应道路或地形")
    after = dict(target=owner, area=area, section=section, series=series, meta=dump(meta),
                 state=status(owner, "manual", json.loads(row["quality"])), source="manual")
    return dict(id=row["hash"], old=before, new=after)


def _apply(store, patches, undo_of=""):
    group = uuid.uuid4().hex[:20]
    for patch in patches:
        store.db.execute("""UPDATE photos SET target=:target,area=:area,section=:section,series=:series,
                          state=:state,source=:source,meta=:meta,consent=0 WHERE hash=:id""",
                         dict(patch["new"], id=patch["id"]))
        patch["after"] = fingerprint(store.photo(patch["id"]))
    store.log("annotate", group, dict(undo_of=undo_of, patches=patches))
    return dict(annotation=group, photos=len(patches), undo_of=undo_of, external_consent=False)


def apply(store, path, *, dry_run=False):
    doc = _document(Path(path))
    if (not isinstance(doc, dict) or set(doc) != {"format", "base", "photos"} or doc.get("format") != FORMAT
            or doc["base"] != store.get("base")["sha256"] or not isinstance(doc["photos"], list)
            or not 1 <= len(doc["photos"]) <= 2000):
        raise ValueError("标注格式、基线或数量不符，单次可处理 1 至 2000 条标注")
    with store.transaction():
        patches = [_prepare(store, p) for p in doc["photos"]]
        if len({p["id"] for p in patches}) != len(patches):
            raise ValueError("标注中有重复照片")
        if dry_run:
            return dict(checked=len(patches), changed=False, targets=sorted({p["new"]["target"] for p in patches}))
        return _apply(store, patches)


def undo(store, group):
    with store.transaction():
        record = store.db.execute("SELECT info FROM events WHERE kind='annotate' AND subject=?", (group,)).fetchone()
        if not record:
            raise ValueError("没有此标注批次")
        patches = []
        for patch in json.loads(record[0])["patches"]:
            row = store.photo(patch["id"])
            if row["state"] == "withheld" or fingerprint(row) != patch["after"]:
                raise ValueError("该照片后来已有变化，不覆盖后续标注")
            patches.append(dict(id=row["hash"], old=patch["new"], new=patch["old"]))
        return _apply(store, patches, undo_of=group)
