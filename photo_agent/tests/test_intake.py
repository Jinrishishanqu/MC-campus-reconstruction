import csv
import io
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image
import shapely as sh

from photo_agent.catalog import Index, XY
from photo_agent.intake import assign, checked_jpeg, groups, ingest, locate, normalize
from photo_agent.store import Store, json_file


def picture(path, seed, width=640, height=400):
    # Synthetic, non-personal texture for testing the camera pipeline.
    rng = np.random.default_rng(seed)
    a = rng.integers(20, 230, (height // 8, width // 8), dtype=np.uint8)
    frame = Image.fromarray(a).resize((width, height))
    exif = Image.Exif()
    exif[270] = "private"
    exif[274] = 6
    frame.save(path, exif=exif)


class PrivateCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "photos"
        self.folder.mkdir()
        self.s = Store(self.root / "db", init=True)
        self.addCleanup(self.s.db.close)
        with self.s.transaction():
            self.s.set("base", {"sha256": "a"*64})
            self.s.set("head", "base")
            for key, name, x in (("way/382786880", "综合教学楼 A 座", 0), ("way/1", "岳麓山 · 采矿楼", 800)):
                self.s.db.execute("INSERT INTO targets VALUES(?,?,?,?,?,?)", (
                    key, "building", "XX" if x == 0 else "YL", name, sh.box(x, 0, x+25, 20).wkb, "{}"))


class Intake(PrivateCase):
    def test_raw_exif_quality_and_assignment(self):
        p = self.folder / "unknown.jpg"
        picture(p, 1)
        (self.folder / "bad.jpg").write_bytes(b"corrupt")
        Image.new("RGB", (500, 500)).save(self.folder / "black.png")
        report = ingest(self.s, self.folder)
        self.assertEqual(report["added"], 2)
        self.assertEqual(len(report["errors"]), 1)
        self.assertTrue(ingest(self.s, self.folder)["repeated"])
        row = self.s.db.execute("SELECT * FROM photos WHERE state='unassigned'").fetchone()
        self.assertEqual(row["consent"], 0)
        with Image.open(io.BytesIO(checked_jpeg(self.s, row))) as im:
            self.assertEqual(im.size, (400, 640))
            self.assertFalse(im.getexif())
        assign(self.s, row["hash"][:12], "way/1", "interior")
        self.assertIn("楼层", list(groups(self.s))[0][0]["hold"])
        self.s.object(row["hash"]).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            checked_jpeg(self.s, row)

    def test_batch_distinct_and_conflict(self):
        p = self.folder / "XX-TA_a.jpg"
        picture(p, 2)
        ingest(self.s, p)
        with Image.open(p) as im:
            im.save(self.folder / "XX-TA_b.jpg", quality=95, exif=im.getexif())
        ingest(self.s, self.folder)
        g = list(groups(self.s))[0][0]
        self.assertEqual((g["files"], g["unique"], g["ready"]), (2, 1, False))
        picture(self.folder / "XX-TA_c.jpg", 3)
        self.assertEqual(ingest(self.s, self.folder, cleared=True)["added"], 1)
        self.assertTrue(list(groups(self.s, share=True))[0][0]["ready"])
        self.assertEqual(ingest(self.s, p, target="way/1")["conflicts"], 1)
        self.assertEqual(self.s.db.execute("SELECT consent FROM photos WHERE state='conflict'").fetchone()[0], 0)

    def test_sidecars_and_rights(self):
        for i in range(4):
            picture(self.folder / f"{i}.jpg", i)
        json_file(self.folder / "manifest.json", dict(defaults=dict(target="采矿楼", allow_api=True, redacted=True),
                  photos=[dict(file="0.jpg", rights="待确认"), dict(file="1.jpg", lat=95, lon=2),
                          dict(file="2.jpg", survey=[dict(id="P", xyz=[1, 2])])]))
        json_file(self.folder / "3.jpg.json", dict(area="interior", section="2"))
        report = ingest(self.s, self.folder)
        self.assertEqual((report["withheld"], report["added"], len(report["errors"])), (1, 1, 2))
        self.assertEqual(len(list(self.s.home.rglob("*.jpg"))), 1)
        self.assertEqual(list(groups(self.s))[0][0]["section"], "2")
        self.assertFalse(list(groups(self.s, share=True)))

    def test_legacy_sheets(self):
        picture(self.folder / "a.jpg", 7)
        for title, header, row in (
            ("素材索引", "资料编号,对象编号,文件相对路径或网页,使用范围,是否已去除个人信息", "F1,XX-TA,a.jpg,限内部参考,否"),
            ("楼层与房间", "楼号,楼层,房间用途,资料编号", "XX-TA,2,办公室,F1|F2")
        ):
            (self.folder / (title + ".csv")).write_text(header + "\n" + row, encoding="utf-8-sig")
        ingest(self.s, self.folder, cleared=True)
        r = self.s.db.execute("SELECT * FROM photos").fetchone()
        self.assertEqual((r["target"], r["area"], r["section"], r["consent"]),
                         ("way/382786880", "interior", "2", 0))
        self.assertIn("办公室", r["meta"])

    def test_later_metadata_enriches_but_never_doubles(self):
        picture(self.folder / "a.jpg", 99)
        ingest(self.s, self.folder, cleared=True)
        json_file(self.folder / "a.jpg.json", dict(target="way/1", area="interior", section="3", note="补充"))
        report = ingest(self.s, self.folder)
        self.assertEqual((report["added"], report["same"]), (0, 1))
        r = self.s.db.execute("SELECT * FROM photos").fetchone()
        self.assertEqual((r["target"], r["area"], r["state"], r["consent"]), ("way/1", "interior", "ready", 0))
        json_file(self.folder / "a.jpg.json", dict(target="way/1", section="2"))
        self.assertEqual(ingest(self.s, self.folder)["conflicts"], 1)

    def test_nested_manifests_natural_names_and_years(self):
        f = self.folder / "XX-TA"
        f.mkdir()
        for i in (2, 10, 12):
            picture(f/f"XX-TA_F02_COR_{i}.jpg", i)
        json_file(f/"manifest.json", dict(defaults=dict(date="2025-01-01"), photos=[
            dict(file="XX-TA_F02_COR_12.jpg", date="2026")]))
        self.assertEqual(ingest(self.s, self.folder)["added"], 3)
        groups_ = list(groups(self.s))
        self.assertEqual([g["year"] for g, _ in groups_], ["2025", "2026"])
        self.assertEqual([g["section"] for g, _ in groups_], ["2", "2"])
        self.assertEqual([g["ready"] for g, _ in groups_], [True, False])
        self.assertEqual([g["area"] for g, _ in groups_], ["interior", "interior"])

    def test_phone_heic(self):
        try:
            import pillow_heif
        except ImportError:
            self.skipTest("optional HEIF decoder unavailable")
        pillow_heif.register_heif_opener()
        p = self.folder / "mobile.heic"
        Image.fromarray(np.random.default_rng(5).integers(0, 255, (400, 600, 3), dtype="u1")).save(p, "HEIF")
        self.assertEqual(ingest(self.s, p)["added"], 1)
        row = self.s.db.execute("SELECT * FROM photos").fetchone()
        with Image.open(io.BytesIO(checked_jpeg(self.s, row))) as decoded:
            self.assertEqual(decoded.format, "JPEG")
            self.assertFalse(decoded.getexif())

    def test_gps_is_not_an_assignment(self):
        i = Index(self.s)
        m = dict(lon=112.9355, lat=28.1575)
        k, _, hints = locate(i, "x.jpg", m)
        self.assertIsNone(k)
        self.assertEqual(hints[0]["id"], "way/382786880")
        self.assertEqual(locate(i, "x.jpg", dict(m, target="采矿楼"))[1], "conflict")
        self.assertEqual(locate(i, "采矿楼/1.jpg", {})[0], "way/1")
