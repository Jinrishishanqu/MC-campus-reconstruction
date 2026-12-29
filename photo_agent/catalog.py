"""Join exported objects, survey geometry and walk profiles once, by stable ID."""
import contextlib
import io
import json
import math
import re
import sys
from collections import Counter, defaultdict

import shapely as sh
from pyproj import Transformer

from .store import CAMPUS, ROOT, dump, sha, write

# Import the existing campus scripts in exactly the same layout as assemble.py.
sys.path.insert(0, str(ROOT / "campus"))
from extract import CRS, ATTR  # noqa: E402
from model import Model  # noqa: E402

XY = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
ALIAS = {"XX-TA": "way/382786880", "XX-LIB": "way/272333087",
         "YL-LIB": "way/791601351", "LN-T1": "way/382786877"}
TILE = 100


def base_path(store):
    return store.home / "base" / "CSU.glb"


def baseline(store):
    model = Model(base_path(store))
    if model.digest != store.get("base")["sha256"]:
        raise ValueError("基线模型与档案不匹配，拒绝套用修改")
    return model


def initialize(store):
    (store.home / "inbox").mkdir(exist_ok=True)
    if store.get("base"):
        if sha(base_path(store)) != store.get("base")["sha256"]:
            raise ValueError("已登记基线损坏，请从同一发布版恢复到原位置")
        return stats(store)
    from tools.extract_preview import extract
    import layout
    assets = ROOT / "docs/assets"
    views = json.loads((assets / "views.json").read_bytes())
    with contextlib.redirect_stdout(io.StringIO()):
        extract(assets, base_path(store))
    glb = Model(base_path(store))
    if glb.digest != views["sha256"]:
        raise ValueError("模型与视图索引不匹配")
    write(store.home / "base/views.json", (assets / "views.json").read_bytes())
    base = dict(version=views["version"], sha256=glb.digest, crs=CRS, datum=views["datum"],
                views=sha(store.home / "base/views.json"), attribution=ATTR)

    def add(key, kind, campus, name, shape, info):
        if shape.is_empty or not shape.is_valid:
            raise ValueError(f"无有效几何 {key}")
        store.db.execute("INSERT INTO targets VALUES(?,?,?,?,?,?)",
                         (key, kind, campus, name, shape.wkb, dump(info)))

    parts = defaultdict(list)
    counts = defaultdict(Counter)
    for i in glb.doc["scenes"][0]["nodes"]:
        n = glb.nodes[i]
        e = n["extras"]
        if e["role"] == "building":
            parts[e["osm"]].append(dict(node=i, name=n["name"], bounds=glb.bounds_enu(i).round(3).tolist(), **e))
        elif e.get("parent_osm"):
            counts[e["parent_osm"]][e["role"]] += 1
    if sum(map(len, parts.values())) != views["buildings"]:
        raise ValueError("建筑分件数与发布版不符")
    with store.transaction():
        for key, items in parts.items():
            oid = int(key.split("/")[1])
            region = layout.GEOM[oid]
            name = items[0]["name"].split(" | ")[0] if len(items) > 1 else items[0]["name"]
            add(key, "building", items[0]["campus"], name, region,
                dict(parts=items, counts=counts[key], tags=layout.TAGS[oid],
                     alias=[a for a, value in ALIAS.items() if value == key]))
        for v in views["levels"]:
            store.db.execute("INSERT INTO levels VALUES(?,?,?)", (v["parent"], str(v["storey"]), dump(v)))
        for route in views["routes"]:
            line = sh.LineString([pt[1:3] for pt in route["points"]])
            add("route/" + route["key"], "route", route["campus"], route["title"], line, route)
        # Several map extracts can contain disjoint sections of one way.
        roads = defaultdict(list)
        for campus, kind, oid, g, p in layout.FEATURES:
            if p.get("highway") and g.geom_type in ("LineString", "MultiLineString"):
                roads[(campus, oid)].append((g, p))
        for (campus, oid), rows in roads.items():
            shape = sh.union_all([a for a, _ in rows])
            if campus == "XX":
                shape = sh.intersection(shape, layout.BORDERS[campus].buffer(1))
            if shape.is_empty or shape.length < 1:
                continue
            tags = rows[0][1]
            add(f"road/{campus}/{oid}", "road", campus, tags.get("name", tags["highway"] + " " + str(oid)),
                shape, dict(tags=tags, osm=f"way/{oid}", length_m=round(shape.length, 2)))
        for campus, border in layout.BORDERS.items():
            x, y, u, v = border.bounds
            for i in range(math.floor(x / TILE), math.ceil(u / TILE)):
                for j in range(math.floor(y / TILE), math.ceil(v / TILE)):
                    tile = sh.box(i*TILE, j*TILE, (i+1)*TILE, (j+1)*TILE).intersection(border)
                    if tile.area > 0.1:
                        add(f"terrain/{campus}/{i}/{j}", "terrain", campus,
                            f"{CAMPUS[campus]}地形 {i},{j}", tile, dict(datum_m=views["datum"], grid_m=TILE))
        store.set("base", base)
        store.set("head", "base")
        store.log("init", "base", base)
    return stats(store)


def stats(store):
    db = store.db
    return dict(base=store.get("base"), head=store.get("head"),
                counts=dict(db.execute("SELECT kind,count(*) FROM targets GROUP BY kind")),
                buildings=dict(db.execute("SELECT campus,count(*) FROM targets WHERE kind='building' GROUP BY campus")),
                parts=sum(len(json.loads(r[0])["parts"]) for r in db.execute(
                    "SELECT details FROM targets WHERE kind='building'")),
                levels=db.execute("SELECT count(*) FROM levels WHERE floor NOT LIKE 'T%'").fetchone()[0],
                unplaced=db.execute("SELECT count(*) FROM levels WHERE floor LIKE 'T%'").fetchone()[0],
                photos=dict(db.execute("SELECT state,count(*) FROM photos GROUP BY state")))


def brief(row):
    return {k: row[k] for k in ("id", "name", "campus", "kind")}


def show(store, key):
    row = store.target(key)
    info = json.loads(row["details"])
    info.pop("points", None)
    from .versions import history, manifest, network_shapes
    head = store.get("head")
    shape = sh.from_wkb(row["shape"])
    if row["kind"] in ("road", "route"):
        network, paths = network_shapes(store, head)
        shape = network.get(key, shape)
        info["length_m"] = round(shape.length, 2)
        info["additional_paths"] = paths.get(key, [])
    changes = []
    for version in history(store)["versions"]:
        for item in manifest(store, version["id"], False)["changes"]:
            if item["group"]["target"] == key:
                changes.append(dict(version=version["id"], state=version["state"], change=item["change"]["kind"],
                                    section=item["group"]["section"], photos=item["photos"]))
    return dict(**brief(row), **info, head=head, versions=changes, bounds=list(shape.bounds),
                levels=[json.loads(x[0]) for x in store.db.execute("SELECT info FROM levels WHERE owner=?", (key,))],
                photos=[dict(p) for p in store.db.execute(
                    "SELECT hash,state,area,section,series,source,batch FROM photos WHERE target=?", (key,))])


def clean(text):
    return re.sub(r"[\s_|·（）()\-]+", "", text).casefold()


class Index:
    """GPS describes where the camera was, not what it saw. Only return hints."""
    def __init__(self, store):
        self.rows = [brief(r) | {"shape": sh.from_wkb(r["shape"])} for r in
                     store.db.execute("SELECT id,name,campus,kind,shape FROM targets ORDER BY id")]
        self.tree = sh.STRtree([r["shape"] for r in self.rows])
        self.by_id = {r["id"]: r for r in self.rows}
        self.names = defaultdict(set)
        for r in self.rows:
            name = r["name"].removeprefix(CAMPUS[r["campus"]] + " · ")
            for label in (r["name"], name, name.split(" | ")[0]):
                if len(clean(label)) >= 3 and r["kind"] != "terrain":
                    self.names[clean(label)].add(r["id"])

    def nearby(self, x, y, radius=75, limit=12, heading=None, kind=None):
        p = sh.Point(x, y)
        output = []
        for i in self.tree.query(p, predicate="dwithin", distance=radius):
            r = self.rows[i]
            if kind and r["kind"] != kind:
                continue
            g = r["shape"]
            dist = p.distance(g)
            score = dist
            if heading is not None and dist > 2:
                a = math.degrees(math.atan2(g.centroid.x - x, g.centroid.y - y))
                score += 35 * (1 - math.cos(math.radians(a - heading)))
            output.append((score, r["id"], dict(**brief(r), distance_m=round(dist, 1))))
        return [o[2] for o in sorted(output)[:limit]]

    def match(self, label, campus=""):
        key = ALIAS.get(label.upper(), label)
        if key in self.by_id:
            return [key] if not campus or self.by_id[key]["campus"] == campus else []
        return sorted(k for k in self.names.get(clean(label), []) if not campus or self.by_id[k]["campus"] == campus)
