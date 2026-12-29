"""A private retrieval index from already-cited photos and manually labeled references."""
from __future__ import annotations

from collections import defaultdict
import csv
import json
from pathlib import Path
import subprocess
import tempfile

from .store import ROOT, digest, sha, json_file, now
from .tools import VISION, clean_env

WORKER = Path(__file__).with_name("retrieval_worker.py")


def sources(store):
    tags = defaultdict(set)
    for row in store.db.execute("SELECT * FROM targets WHERE kind='building'"):
        for part in json.loads(row["details"])["parts"]:
            for ref in part["refs"].split(" / "):
                tags[ref.strip().upper()].add(row["id"])
    for r in store.db.execute("SELECT owner,info FROM levels"):
        for line in json.loads(r["info"])["refs"]:
            for ref in line.split(" / "):
                tags[ref.strip().upper()].add(r["owner"])
    # These groups were explicitly checked in campus/research/README.md. Do not
    # expand arbitrary prefixes such as a whole department's news picture series.
    groups = {"Memorial": "way/382877674", "Arch": "way/382877674", "Gate": "way/1023634498",
              **{g: "way/218454589" for g in ("Mining", "MineWing", "MineBack", "RedHall", "BlueHall")}}
    studies = json.loads((ROOT / "campus/data/ai_checks.json").read_bytes())
    for study in studies["relative_depth"].values():
        for group in study["sets"]:
            if group["group"] in groups:
                for code in group["inputs"]:
                    tags[code.upper()].add(groups[group["group"]])
    files = {f.stem.upper(): f for f in (ROOT/"local/tri").glob("*.jpg")}
    seen = set()
    with (ROOT / "campus/data/photos.csv").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            code = r["编号"].upper()
            if len(tags[code]) != 1 or code not in files:
                continue
            expected = r["SHA-256"]
            if expected in seen or sha(files[code]) != expected:
                continue
            seen.add(expected)
            yield dict(code=code, target=next(iter(tags[code])), file=str(files[code]), sha=expected)
    for row in store.db.execute("""SELECT * FROM photos WHERE source='manual' AND state='ready'
                                AND area IN ('interior','exterior') ORDER BY hash"""):
        h = row["hash"]
        if h in seen:
            continue
        yield dict(code=h, target=row["target"], file=str(store.object(h)),
                   sha=json.loads(row["quality"])["jpeg_sha256"])


def invoke(action, rows, bank, temp):
    out = temp / "result.json"
    request = temp / "request.json"
    json_file(request, rows)
    try:
        with (temp / "error.log").open("wb") as log:
            subprocess.run([str(VISION), "-I", "-B", "-X", "utf8", str(WORKER), action,
                            str(request), str(bank), str(out)], stdout=log, stderr=subprocess.STDOUT,
                           env=clean_env(), check=True, timeout=900 if action == "build" else 180)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError("本地检索工具不可用，请检查独立视觉环境和参考图摘要") from exc
    return json.loads(out.read_bytes())


def build(store):
    rows = list(sources(store))
    if not rows:
        raise ValueError("本地没有带校验摘要的既有照片或人工归属的实拍")
    public = [{k: v for k, v in r.items() if k != "file"} for r in rows]
    sig = digest([sha(WORKER), public])[:24]
    root = store.home / "references"
    root.mkdir(exist_ok=True)
    bank = root / sig
    if not bank.exists():
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            new = Path(tmp) / "bank"
            new.mkdir()
            data = invoke("build", rows, new, Path(tmp))
            json_file(new / "mapping.json", public)
            json_file(new / "meta.json", dict(**data, id=sig, buildings=len(set(r["target"] for r in rows)),
                                              created=now(), index=sha(new / "index.npz")))
            new.rename(bank)
    result = json.loads((bank/"meta.json").read_bytes())
    with store.transaction():
        store.set("references", result)
        store.log("references", sig, result)
    return result


def retrieve(store, rows):
    ref = store.get("references")
    if not ref or not rows:
        return [[] for _ in rows]
    bank = store.home / "references" / ref["id"]
    mapping = json.loads((bank/"mapping.json").read_bytes())
    if digest([sha(WORKER), mapping])[:24] != ref["id"] or sha(bank / "index.npz") != ref["index"]:
        raise ValueError("参考库有变化，请重新建立 references")
    query = [dict(file=str(store.object(r["hash"])), sha=json.loads(r["quality"])["jpeg_sha256"]) for r in rows]
    with tempfile.TemporaryDirectory(dir=store.home) as tmp:
        hits = invoke("match", query, bank, Path(tmp))
    results = []
    for q, match in zip(rows, hits):
        candidates = []
        for a in match:
            record = mapping[a.pop("i")]
            if len(record["code"]) == 64:
                r = store.photo(record["code"])
                if r["state"] != "ready" or r["target"] != record["target"]:
                    continue
            target = store.target(record["target"])
            candidates.append(dict(**a, code=record["code"], name=target["name"], target=target["id"],
                                   campus=target["campus"], same=q["hash"] in (record["code"], record["sha"])))
        results.append(sorted(candidates, key=lambda a: -a["inliers"])[:6])
    return results
