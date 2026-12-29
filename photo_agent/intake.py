"""Turn an unordered drop or field sheets into private, replayable evidence."""
import csv
import hashlib
import io
import json
import math
import re
import warnings
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
from scipy.fft import dctn
from scipy.ndimage import laplace

from .catalog import Index, ALIAS, XY
from .store import CAMPUS, digest, dump, now, sha, write

SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".heic", ".heif", ".avif", ".bmp"}
AREAS = {"building": ("exterior", "interior"), "road": ("road",),
         "route": ("road",), "terrain": ("terrain",)}
ALLOWED = {"target", "campus", "area", "section", "series", "lat", "lon", "heading", "date",
           "note", "rights", "redacted", "allow_api", "anchors", "survey", "ref", "observations"}
RIGHTS = {"可随项目发布", "限内部参考", "待确认"}
LIMIT = 80 * 1024**2


def _document(path):
    if path.is_symlink() or path.stat().st_size > 16 * 1024**2:
        raise ValueError("清单或标注不可为链接或超过 16 MiB")
    try:
        return json.loads(path.read_text("utf-8-sig"))
    except RecursionError as exc:
        raise ValueError("清单嵌套过深") from exc


def _csv(path):
    if path.is_symlink():
        raise ValueError("不接受符号链接形式的采集表")
    with path.open(encoding="utf-8-sig", newline="") as f:
        try:
            return list(csv.DictReader(f))
        except csv.Error as exc:
            raise ValueError("采集表格式有误") from exc


def merge_sources(*sources):
    """Narrow restrictions always survive a more specific, permissive file."""
    meta = {}
    denied, rights = set(), set()
    for attrs in sources:
        if not isinstance(attrs, dict):
            raise ValueError("照片信息需为对象")
        denied.update(k for k in ("allow_api", "redacted") if attrs.get(k) is False)
        if "rights" in attrs:
            if not isinstance(attrs["rights"], str) or attrs["rights"] not in RIGHTS:
                raise ValueError("使用范围无效")
            rights.add(attrs["rights"])
        meta.update(attrs)
    for k in denied:
        meta[k] = False
    if "待确认" in rights:
        meta["rights"] = "待确认"
    elif "限内部参考" in rights:
        meta["rights"] = "限内部参考"
    return meta


def transferable(meta):
    return not (meta.get("allow_api") is False or meta.get("redacted") is False or meta.get("rights") == "待确认")


def field_index(root):
    """Keep volunteer observations with each photo without parsing guesses as measurements."""
    out = {}
    sheets = defaultdict(list)
    aliases = {}
    for name in ("楼栋", "立面", "楼层与房间", "路线"):
        path = root / (name + ".csv")
        if not path.is_file():
            continue
        for row in _csv(path):
            if name == "楼栋" and row.get("楼号"):
                aliases[row["楼号"]] = row.get("楼名与俗称", "").split("|")[0]
            for ref in filter(None, (row.get("资料编号") or "").split("|")):
                sheets[ref.strip()].append({"表": name, **{k: v for k, v in row.items() if k and v}})
    index = root / "素材索引.csv"
    if index.is_file():
        for row in _csv(index):
            file = (row.get("文件相对路径或网页") or "").strip().replace("\\", "/")
            if not file or "://" in file:
                continue
            key = row.get("对象编号") or ""
            if key not in ALIAS:
                key = aliases.get(key) or key
            ref = row.get("资料编号", "")
            records = sheets[ref]
            spaces = [r for r in records if r["表"] == "楼层与房间"]
            floors = {r.get("楼层") for r in spaces} - {None, ""}
            m = dict(ref=ref, target=key, rights=row.get("使用范围") or "待确认",
                     redacted=row.get("是否已去除个人信息") == "是", date=row.get("拍摄日期或资料年份") or "",
                     note=" ".join(row.get(k) or "" for k in ("楼层或拍摄方向", "可辨认内容", "未覆盖内容")),
                     observations=records)
            if len(floors) == 1 and spaces and not any(r["表"] == "立面" for r in records):
                m.update(area="interior", section=next(iter(floors)))
            if file in out:
                raise ValueError("素材索引中路径重复 " + file)
            out[file] = m
    return out


def read_manifest(root):
    headers = field_index(root)
    manifest = root / "manifest.json"
    defaults = {}
    if manifest.is_file():
        data = _document(manifest)
        if isinstance(data, list):
            data = dict(photos=data)
        if not isinstance(data, dict) or set(data) - {"defaults", "photos"}:
            raise ValueError("manifest.json 顶层仅支持 defaults 与 photos")
        defaults = data.get("defaults", {})
        if not isinstance(defaults, dict) or not isinstance(data.get("photos", []), list):
            raise ValueError("清单的 defaults 需为对象，photos 需为列表")
        seen = set()
        for row in data.get("photos", []):
            if not isinstance(row, dict) or not isinstance(row.get("file"), str) or not row["file"].strip():
                raise ValueError("清单中的照片需要 file 相对路径")
            key = row["file"].replace("\\", "/")
            if Path(key).is_absolute() or ".." in Path(key).parts:
                raise ValueError("清单中的 file 只能指向本批次文件")
            if key in seen:
                raise ValueError("manifest.json 中路径重复 " + key)
            seen.add(key)
            headers[key] = merge_sources(headers.get(key, {}), {k: v for k, v in row.items() if k != "file"})
    return defaults, headers


def vector(value, n):
    if not isinstance(value, list) or len(value) != n or not all(
            type(v) in (int, float) and math.isfinite(v) and abs(v) < 10000 for v in value):
        raise ValueError(f"需要 {n} 个有限坐标")
    return value


def validate(meta):
    if not isinstance(meta, dict):
        raise ValueError("照片信息需为对象")
    if meta.keys() - ALLOWED:
        raise ValueError("无法识别的字段 " + str(set(meta) - ALLOWED))
    for k in ("section", "target", "campus", "area", "series", "ref", "note", "date"):
        if k in meta and (not isinstance(meta[k], str) or len(meta[k]) > (2000 if k == "note" else 120)):
            raise ValueError("文本字段无效 " + k)
    for k in ("allow_api", "redacted"):
        if k in meta and type(meta[k]) is not bool:
            raise ValueError(k + " 必须为布尔值")
    if meta.get("rights", "限内部参考") not in RIGHTS:
        raise ValueError("使用范围无效")
    if ("lat" in meta) != ("lon" in meta):
        raise ValueError("需同时提供 WGS84 经纬度")
    for k, lo, hi in (("lat", -90, 90), ("lon", -180, 180), ("heading", 0, 360)):
        if k in meta and not (type(meta[k]) in (float, int) and lo <= meta[k] <= hi):
            raise ValueError("坐标或方向超出范围")
    if meta.get("area") not in {None, "", "exterior", "interior", "road", "terrain", "unknown"}:
        raise ValueError("区域类别无效")
    if "observations" in meta:
        rows = meta["observations"]
        if (not isinstance(rows, list) or len(rows) > 100 or
                any(not isinstance(r, dict) or any(not isinstance(k, str) or not isinstance(v, str)
                                                   for k, v in r.items()) for r in rows) or
                len(dump(rows)) > 50000):
            raise ValueError("observations 应为不超过 100 条文本记录")
    for k in ("anchors", "survey"):
        points = meta.get(k, [])
        if not isinstance(points, list) or len(points) > 100:
            raise ValueError("单图控制点过多或格式不正确")
        ids = set()
        for a in points:
            if not isinstance(a, dict) or set(a) - {"id", "xyz", "uv", "check"}:
                raise ValueError("控制点字段不正确")
            if (not isinstance(a.get("id"), str) or not re.fullmatch(r"[\w.-]{1,48}", a["id"]) or
                    a["id"] in ids or "xyz" not in a or (k == "anchors" and "uv" not in a)):
                raise ValueError("控制点编号缺失或重复")
            ids.add(a["id"])
            vector(a["xyz"], 3)
            if k == "anchors" and not all(0 <= z <= 1 for z in vector(a["uv"], 2)):
                raise ValueError("像素位置需归一化至 0 到 1")
            if type(a.get("check", False)) is not bool:
                raise ValueError("check 必须为布尔值")


def exif_hints(image):
    info = {}
    try:
        exif = image.getexif()
        date = exif.get_ifd(34665).get(36867) or exif.get(306)
        if date:
            info["date"] = str(date)[:32]
        gps = exif.get_ifd(34853)
        if gps:
            def decimal(tag):
                d, m, s = map(float, gps[tag])
                return (d + m / 60 + s / 3600) * (-1 if gps[tag - 1] in ("W", "S") else 1)
            info.update(lat=decimal(2), lon=decimal(4))
            if 17 in gps and gps.get(16) == "T":
                info["heading"] = float(gps[17])
        validate(info)
    except (TypeError, ValueError, KeyError, IndexError, ZeroDivisionError, OSError, SyntaxError):
        return {}
    return info


def normalize(data, suffix):
    if suffix in (".heic", ".heif"):
        try:
            import pillow_heif
        except ImportError as exc:
            raise ValueError("HEIC 需安装 pillow-heif，或另存为 JPEG") from exc
        pillow_heif.register_heif_opener()
    with warnings.catch_warnings(), Image.open(io.BytesIO(data)) as raw:
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        if raw.width * raw.height > 65_000_000 or max(raw.size) > 30000 or getattr(raw, "n_frames", 1) > 1:
            raise ValueError("像素过多或多帧文件")
        info = exif_hints(raw)
        frame = ImageOps.exif_transpose(raw).convert("RGB")
    w, h = frame.size
    gray = frame.convert("L")
    gray.thumbnail((640, 640))
    a = np.asarray(gray, dtype=np.float32)
    sharp = float(laplace(a).var())
    clipped = float(np.mean((a < 4) | (a > 251)))
    reasons = []
    if min(w, h) < 180 or max(w, h) < 360:
        reasons.append("分辨率低")
    if sharp < 8:
        reasons.append("细节不足")
    if clipped > .83 or a.std() < 7:
        reasons.append("曝光或对比度异常")
    small = np.asarray(gray.resize((32, 32), Image.Resampling.LANCZOS), dtype=float)
    low = dctn(small, norm="ortho")[:8, :8].ravel()
    signature = np.packbits(low > np.median(low[1:])).tobytes().hex()
    frame.thumbnail((3072, 3072), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    frame.info.clear()
    frame.save(buf, "JPEG", quality=95, subsampling=0)
    image = buf.getvalue()
    quality = dict(width=w, height=h, sharpness=round(sharp, 2), clipped=round(clipped, 4),
                   warnings=reasons, jpeg_sha256=hashlib.sha256(image).hexdigest())
    return info, quality, signature, image


def locate(index, file, meta):
    campus = meta.get("campus", "").removesuffix("校区")
    campus = {v: k for k, v in CAMPUS.items()}.get(campus, campus)
    if campus and campus not in CAMPUS:
        raise ValueError("校区名无效")
    hints = []
    if "lat" in meta:
        x, y = XY.transform(meta["lon"], meta["lat"])
        if math.isfinite(x+y) and max(abs(x), abs(y)) < 10000:
            hints = index.nearby(x, y, heading=meta.get("heading"))
    label = meta.get("target", "").strip()
    keys = index.match(label, campus) if label else []
    source = "manifest" if label else "unknown"
    if not label:
        # Preserve ambiguity when a file name and its parent folders disagree.
        for text in (*Path(file).parent.parts, Path(file).stem):
            keys.extend(index.match(text, campus))
            keys.extend(index.match(text.split("_")[0], campus))
        keys = sorted(set(keys))
        if keys:
            source = "filename"
    if len(keys) == 1:
        key = keys[0]
        kind = index.by_id[key]["kind"]
        if meta.get("area") not in ("", None, "unknown") and meta["area"] not in AREAS[kind]:
            return None, "conflict", hints
        if "lat" in meta and kind != "terrain":
            x, y = XY.transform(meta["lon"], meta["lat"])
            import shapely as sh
            if not math.isfinite(x+y) or index.by_id[key]["shape"].distance(sh.Point(x, y)) > 350:
                return None, "conflict", hints
        return key, source, hints
    return None, "ambiguous" if len(keys) > 1 else "unresolved" if label else source, hints


def status(target, source, quality):
    if quality["warnings"]:
        return "poor"
    if source == "conflict":
        return "conflict"
    return "ready" if target else "unassigned"


def annotated_name(name):
    """The volunteer convention XX-TA_F02_COR_01 is unambiguous about storey and subject."""
    hints = {}
    text = Path(name).with_suffix("").as_posix()
    floor = re.search(r"(?:^|[/_ -])(F|B)0*([1-9]\d?)(?:[/_ -]|$)", text.upper())
    digits = re.search(r"(?:^|[/_ -])([一二三四五六七八九十]|[1-9]\d?)[楼层](?:[/_ -]|$)", text)
    if re.search(r"室内|走廊|教室|楼梯间|门厅|报告厅|(?:^|[/_ -])(COR|ROOM|INDOOR|HALL)(?:[/_ -]|$)", text.upper()):
        hints["area"] = "interior"
        if floor:
            hints["section"] = ("-" if floor[1] == "B" else "") + floor[2]
        elif digits:
            hints["section"] = digits[1] if digits[1].isdigit() else str("一二三四五六七八九十".index(digits[1])+1)
    elif face := re.search(r"(东北|西北|东南|西南|东|西|南|北)立面", text):
        hints.update(area="exterior", section=face[0])
    return hints


def ingest(store, source, *, cleared=False, target=None, area=None, section=None, series=None):
    if Path(source).is_symlink():
        raise ValueError("只接收直接指定的批目录或照片，不接受链接")
    folder = Path(source).resolve(strict=True)
    singles = folder.is_file()
    root = folder.parent if singles else folder
    defaults, headers = read_manifest(root)
    index = Index(store)
    overrides = {k: v for k, v in dict(target=target, area=area, section=section, series=series).items() if v is not None}
    if target and not index.match(target):
        raise ValueError("指定对象不存在")
    files = [folder] if singles else sorted(
        (p for p in root.rglob("*") if p.suffix.lower() in SUFFIXES),
        key=lambda p: [int(i) if i.isdigit() else i.casefold() for i in re.split(r"(\d+)", p.as_posix())])
    nested = {root: (defaults, headers)}
    rows, errors, found = [], [], set()
    for path in files:
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root):
            continue
        if path.resolve().is_relative_to(store.home):
            relative = path.resolve().relative_to(store.home)
            if relative.parts[0] != "inbox":
                continue
        name = path.relative_to(root).as_posix()
        found.add(name)
        try:
            if path.stat().st_size > LIMIT:
                raise ValueError("文件大于 80 MiB")
            sidecar = path.with_name(path.name + ".json")
            if sidecar.is_symlink():
                raise ValueError("不接受符号链接形式的单图信息")
            per_file = _document(sidecar) if sidecar.is_file() else {}
            layers = [annotated_name(root.name + "/" + name)]
            for parent in reversed([p for p in path.parents if p.is_relative_to(root)]):
                if parent not in nested:
                    nested[parent] = read_manifest(parent)
                common, mapping = nested[parent]
                layers.extend((common, mapping.get(path.relative_to(parent).as_posix(), {})))
            m = merge_sources(*layers, per_file, overrides)
            validate(m)
            if m.get("rights") == "待确认":
                # No derived pixels, EXIF or content analysis for unconfirmed use.
                rows.append((name, sha(path), {"rights": "待确认", "ref": m.get("ref", "")}))
                continue
            rows.append((name, sha(path), m))
        except (OSError, TypeError, ValueError, AttributeError, KeyError, OverflowError) as exc:
            errors.append([name, str(exc)[:200]])
    if not singles:
        for parent, (_, mapping) in nested.items():
            expected = {(parent.relative_to(root) / key).as_posix() for key in mapping}
            errors.extend([key, "索引没有对应文件"] for key in sorted(expected - found))
    report = dict(files=len(found), added=0, same=0, withheld=0, conflicts=0, errors=errors)
    bid = digest([rows, errors, root.name, cleared])[:20]
    with store.transaction():
        prev = store.db.execute("SELECT report FROM batches WHERE id=?", (bid,)).fetchone()
        if prev:
            return dict(batch=bid, repeated=True, previous=json.loads(prev[0]))
        store.db.execute("INSERT INTO batches VALUES(?,?,?,?)", (bid, now(), root.name, "{}"))
        for name, key, meta in rows:
            try:
                db = store.db
                db.execute("INSERT INTO sightings VALUES(?,?,?,?)", (bid, name, key, dump(meta)))
                old = db.execute("SELECT * FROM photos WHERE hash=?", (key,)).fetchone()
                if meta.get("rights") == "待确认":
                    report["withheld"] += 1
                    if old:
                        db.execute("UPDATE photos SET state='withheld',consent=0 WHERE hash=?", (key,))
                    continue
                if old:
                    report["same"] += 1
                    original = json.loads(old["meta"])
                    # Re-scanning an expanded inbox must not undo a manual correction or
                    # the metadata recorded after the first scan of the same file.
                    prior = db.execute("""SELECT 1 FROM sightings WHERE hash=? AND file=? AND info=?
                                        AND batch!=? LIMIT 1""", (key, name, dump(meta), bid)).fetchone()
                    if prior and old["source"] == "manual" and old["state"] != "withheld":
                        if not transferable(meta):
                            db.execute("UPDATE photos SET consent=0 WHERE hash=?", (key,))
                        continue
                    merged = {**original, **{k: v for k, v in meta.items() if v != ""}}
                    key2, src, hints = locate(index, root.name+"/"+name, {**merged, "target": meta.get("target", "")})
                    different = key2 and old["target"] and key2 != old["target"]
                    changed = any(meta.get(k) and old[k] not in ("", "unknown") and meta[k] != old[k]
                                  for k in ("area", "section", "series"))
                    changed |= any(original.get(k) and meta.get(k) and meta[k] != original[k]
                                   for k in ("survey", "anchors"))
                    if different or changed or src == "conflict" or (meta.get("target") and not key2):
                        db.execute("UPDATE photos SET state='conflict',consent=0 WHERE hash=?", (key,))
                        store.log("conflict", key, dict(batch=bid, other=key2))
                        report["conflicts"] += 1
                    elif old["state"] not in ("withheld", "conflict"):
                        owner = old["target"] or key2
                        zone = meta.get("area") or old["area"]
                        if owner and zone == "unknown":
                            zone = AREAS[index.by_id[owner]["kind"]][0]
                        source = old["source"] if old["target"] else src
                        state = status(owner, source, json.loads(old["quality"]))
                        db.execute("""UPDATE photos SET target=?,area=?,section=?,series=?,state=?,source=?,
                                   meta=?,hints=? WHERE hash=?""",
                                   (owner, zone, meta.get("section") or old["section"],
                                    meta.get("series") or old["series"], state, source, dump(merged), dump(hints), key))
                        if not cleared and dump(merged) != old["meta"]:
                            db.execute("UPDATE photos SET consent=0 WHERE hash=?", (key,))
                    if not transferable(merged):
                        db.execute("UPDATE photos SET consent=0 WHERE hash=?", (key,))
                    elif cleared and old["state"] not in ("withheld", "conflict"):
                        db.execute("UPDATE photos SET consent=1 WHERE hash=? AND state NOT IN ('conflict','withheld')", (key,))
                    continue
                data = (root / name).read_bytes()
                if len(data) > LIMIT or hashlib.sha256(data).hexdigest() != key:
                    raise ValueError("归档中原片发生变化")
                exif, quality, signature, jpeg = normalize(data, Path(name).suffix.lower())
                m = {**exif, **meta}
                owner, src, hints = locate(index, root.name+"/"+name, m)
                zone = m.get("area") or "unknown"
                if owner and zone == "unknown":
                    zone = AREAS[index.by_id[owner]["kind"]][0]
                floor = m.get("section", "").strip()
                consent = int(bool(cleared and transferable(m)))
                state = status(owner, src, quality)
                if state == "conflict":
                    report["conflicts"] += 1
                write(store.object(key), jpeg)
                db.execute("INSERT INTO photos VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (key, now(), bid, owner, zone, floor, m.get("series", ""), state, src,
                            dump(m), dump(quality), dump(hints), consent, signature))
                report["added"] += 1
            except (OSError, ValueError, TypeError, KeyError, OverflowError, UnidentifiedImageError,
                    Image.DecompressionBombError, Image.DecompressionBombWarning, SyntaxError) as exc:
                errors.append([name, str(exc)[:200]])
        store.db.execute("UPDATE batches SET report=? WHERE id=?", (dump(report), bid))
        store.log("ingest", bid, report)
    return dict(batch=bid, repeated=False, **report)


def assign(store, prefix, target, area, section="", series=None, *, source="manual", consent=None):
    with store.transaction():
        row = store.photo(prefix)
        dest = store.target(target)
        if row["state"] == "withheld":
            raise ValueError("照片使用范围待确认，不能参与建模")
        if consent and not transferable(json.loads(row["meta"])):
            raise ValueError("清单仍明确禁止外发，需先更新授权信息")
        if area not in AREAS[dest["kind"]]:
            raise ValueError("照片类别与目标不符")
        if source == "vision" and (row["state"] != "unassigned" or row["source"] != "unknown"):
            raise ValueError("已标注或标注有歧义，需人工确认")
        state = status(target, source, json.loads(row["quality"]))
        series = row["series"] if series is None else series
        validate(dict(section=section, series=series))
        if consent is None and source == "manual" and (target, area, section, series) != (
                row["target"], row["area"], row["section"], row["series"]):
            consent = False
        store.db.execute("""UPDATE photos SET target=?,area=?,section=?,series=?,state=?,source=?,
                          consent=coalesce(?,consent) WHERE hash=?""",
                         (target, area, section, series, state, source, consent, row["hash"]))
        store.log("assign", row["hash"], dict(old=row["target"], target=target, area=area,
                                             section=section, series=series, source=source, consent=consent))
    return dict(photo=row["hash"], state=state, target=target)


def checked_jpeg(store, row):
    raw = store.object(row["hash"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != json.loads(row["quality"])["jpeg_sha256"]:
        raise ValueError("照片副本损坏 " + row["hash"][:12])
    return raw


def distinct(rows):
    """pHash radius 5. At least one of 6 disjoint bit ranges must match."""
    buckets = defaultdict(list)
    for row in rows:
        n = int(row["signature"], 16)
        bands = [(i, (n >> i) & 1023) for i in range(0, 60, 10)]
        if any((n ^ prev).bit_count() <= 5 for b in bands for prev in buckets[b]):
            continue
        for b in bands:
            buckets[b].append(n)
        yield row


def preferred(rows):
    """Keep annotations if a recompressed or cropped near-duplicate has better evidence."""
    def rank(r):
        meta = json.loads(r["meta"])
        return (bool(meta.get("survey") or meta.get("anchors")), r["source"] == "manual",
                len(meta.get("anchors", []))+len(meta.get("survey", [])), bool(meta.get("note")))
    selected = {r["hash"] for r in distinct(sorted(rows, key=rank, reverse=True))}
    return [r for r in rows if r["hash"] in selected]


def groups(store, target=None, share=False):
    bins = defaultdict(list)
    for row in store.db.execute("SELECT * FROM photos WHERE state='ready' ORDER BY rowid"):
        if target and target != row["target"]:
            continue
        if share and not row["consent"]:
            continue
        date = json.loads(row["meta"]).get("date", "")
        year = date[:4] if not row["series"] and re.match(r"^(19|20)\d\d", date) else ""
        bins[(*[row[k] for k in ("target", "area", "section", "series")], year)].append(row)
    for (key, area, section, series, year), rows in bins.items():
        primary = preferred(rows)
        reason = ""
        if area == "interior" and not section:
            reason = "缺楼层或独立空间编号"
        elif len(primary) < 2:
            reason = "需要另一独立视角"
        elif area in ("terrain", "road"):
            points = [pt for r in primary for pt in json.loads(r["meta"]).get("survey", [])]
            regular = {pt["id"] for pt in points if not pt.get("check")}
            check = {pt["id"] for pt in points if pt.get("check")}
            if len(regular) < 3 or not check:
                reason = "坡路需要至少 3 个不同的实测点和 1 个独立检查点"
            elif regular & check:
                reason = "检查点与实测点编号冲突"
        yield dict(target=key, area=area, section=section, series=series, year=year,
                   files=len(rows), unique=len(primary), ready=not reason, hold=reason), primary
