"""Offline catalogue and draft editor. No raw camera bytes, EXIF or direct database writes."""
from collections import defaultdict
import json
import re
from pathlib import Path

import shapely as sh

from .annotations import fingerprint, fields
from .intake import groups
from .store import CAMPUS, dump, now, write
from .versions import history, manifest, lineage, network_shapes


def records(store):
    history_data = history(store)
    head = history_data["head"]
    active = set(r for r, _ in lineage(store, head))
    revisions, touched = [], defaultdict(list)
    for row in history_data["versions"]:
        rev = row["id"]
        verified = True
        try:
            document = manifest(store, rev)
        except (OSError, ValueError):
            document, verified = {}, False
        details = []
        for i, entry in enumerate(document.get("changes", [])):
            group = entry["group"]
            touched[group["target"]].append(rev)
            details.append(dict(target=group["target"], section=group["section"], area=group["area"],
                                operation=entry["change"]["kind"], calibrated=entry["change"]["calibrated"],
                                review=entry["review"].get("reason", "未记录说明"), evidence=len(entry["photos"]),
                                ids=entry["photos"], holdout=entry.get("holdout", False),
                                cited=entry["review"].get("evidence", []),
                                projection=entry["change"].get("reprojection"), samples=entry["change"].get("samples"),
                                survey_view=entry["change"].get("survey_view", False),
                                openings=entry.get("window_candidates", []),
                                basis=entry["change"].get("basis", ""),
                                preview=f"versions/{rev}/review-{i+1}/"))
        revisions.append(dict(**row, active=rev in active, verified=verified, changes=details,
                              routes=document.get("affected_routes", []), model=document.get("model"),
                              reviewer=document.get("reviewer")))
    photos = []
    photo_ids = defaultdict(list)
    for r in store.db.execute("SELECT * FROM photos ORDER BY rowid DESC"):
        key = r["hash"]
        warnings = json.loads(r["quality"])["warnings"]
        photos.append(dict(id=key, target=r["target"], area=r["area"], section=r["section"],
                           series=r["series"], source=r["source"], state=r["state"],
                           consent=bool(r["consent"]), warnings=warnings,
                           candidates=[h["name"] for h in json.loads(r["hints"])[:3]]))
        if r["state"] != "withheld":
            photos[-1].update(expected=fingerprint(r), **fields(r))
        photo_ids[r["target"]].append(len(photos)-1)
    levels = defaultdict(list)
    for row in store.db.execute("SELECT * FROM levels ORDER BY CAST(floor AS INTEGER)"):
        e = json.loads(row["info"])
        levels[row["owner"]].append([row["floor"], e["parts"]])
    jobs, reviews = [], []
    photo_by_id = {p["id"]: p for p in photos}
    recent = defaultdict(list)
    for path in sorted((store.home/"runs").glob("*/report.json"), key=lambda f: f.stat().st_mtime, reverse=True):
        doc = json.loads(path.read_bytes())
        for match in doc.get("identified", []):
            photo = photo_by_id.get(match["photo"])
            if photo is not None and "advice" not in photo:
                photo["advice"] = match.get("suggestion", {}).get("reason", match.get("error", ""))
                photo["matched"] = list(dict.fromkeys(m["name"] for m in match.get("matches", [])))
        sample = 0
        for d in doc.get("decisions", []):
            g = d["group"]
            if "key" in d:
                sample += 1
            notes = [d.get(n, {}) for n in ("plan", "proposal", "review")]
            reasons = [n.get("reason") for n in notes if n.get("reason")]
            comment = d.get("reason") or (reasons[-1] if reasons else g.get("hold"))
            sub = d.get("preview", f"group-{sample}" if len(doc.get("decisions", [])) == 1 else "")
            safe = re.fullmatch(r"group-\d+", sub) and re.fullmatch(r"[a-f0-9]{18}", path.parent.name)
            rendered = bool(safe and all((path.parent/sub/f"{n}.png").is_file()
                                         for n in ("before", "after", "delta")))
            openings = [v for k, v in enumerate(d.get("window_candidates", [])[:4])
                        if safe and (path.parent/sub/f"opening-{k}.png").is_file()]
            if (d.get("status") in ("hold", "reject") and len(reviews) < 24 and (rendered or openings)
                    and all(photo_by_id.get(k, {}).get("state", "withheld") != "withheld" for k in d.get("photos", []))):
                reviews.append(dict(target=g["target"], section=g["section"], status=d["status"],
                                    rendered=rendered, openings=openings,
                                    survey_view=bool(d.get("survey_view") and (path.parent/sub/"survey.png").is_file()),
                                    date=doc["created"][:10], reason=comment, ids=d.get("photos", []),
                                    projection=d.get("reprojection"), samples=d.get("samples"),
                                    preview=path.parent.name+"/"+sub+"/", holdout=d.get("holdout", False),
                                    cited=d.get("review", {}).get("evidence", []) if "preview" in d else []))
            if len(recent[g["target"]]) < 4:
                recent[g["target"]].append(len(jobs))
                jobs.append(dict(id=doc["id"], target=g["target"], date=doc["created"][:10],
                                 status=d["status"], reason=comment, needed=notes[0].get("needed", "")))
    queue = [group for group, _ in groups(store)]
    objects = []
    network, paths = network_shapes(store, head)
    for row in store.db.execute("SELECT * FROM targets ORDER BY kind,name"):
        key = row["id"]
        shape = network.get(key, sh.from_wkb(row["shape"]))
        if shape.geom_type in ("MultiLineString", "LineString") and shape.length > 4:
            shape = shape.simplify(.25)
        info = json.loads(row["details"])
        parts = [{k: p.get(k) for k in ("name", "height_m", "floors", "base_m", "basis", "notes", "refs")}
                 for p in info.get("parts", [])]
        geometry = []
        for geo in sh.get_parts(shape):
            if geo.geom_type in ("LineString", "Polygon"):
                geometry.append(sh.get_coordinates(geo.exterior if geo.geom_type == "Polygon" else geo).round(2).tolist())
        objects.append(dict(id=key, name=row["name"], kind=row["kind"], campus=row["campus"], geometry=geometry,
                            box=list(shape.bounds), levels=levels[key], parts=parts, photos=photo_ids[key],
                            versions=touched[key], recent=recent[key], note=info.get("note", ""),
                            tags=info.get("tags", {}), paths=paths.get(key, [])))
    batches = [dict(id=b["id"], created=b["created"], **json.loads(b["report"]))
               for b in store.db.execute("SELECT * FROM batches ORDER BY rowid DESC LIMIT 15")]
    notes = [dict(id=r["subject"], created=r["time"]) for r in store.db.execute(
        "SELECT time,subject FROM events WHERE kind='annotate' ORDER BY n DESC LIMIT 5")]
    return dict(base=store.get("base"), generated=now(), head=head, objects=objects, photos=photos, queue=queue,
                jobs=jobs, versions=revisions, reviews=reviews, notes=notes, campuses=CAMPUS, batches=batches,
                references=store.get("references"), notice=store.get("notice", ""))


def generate(store):
    data = records(store)
    text = dump(data).replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    html = Path(__file__).with_name("dashboard.html").read_text("utf-8")
    for name in ("annotations.html", "workbench.js"):
        content = Path(__file__).with_name(name).read_text("utf-8")
        html = html.replace("<!--"+name+"-->", content, 1)
    path = store.home / "index.html"
    write(path, html.replace("<!--CATALOG-->", text, 1).encode())
    return path
