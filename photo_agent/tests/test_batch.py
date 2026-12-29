"""Regression cases for overlapping batches, annotations and evidence integrity."""
import json
from PIL import Image

from photo_agent.agent import reserve, run, evidence_context
from photo_agent.annotations import apply, fingerprint, undo, FORMAT
from photo_agent.api import Client
from photo_agent.intake import ingest, assign, groups
from photo_agent.store import json_file
from photo_agent.tools import run_tool
from photo_agent.tests.test_intake import PrivateCase, picture
from photo_agent.tests.test_api import response, responder


class Batch(PrivateCase):
    def setUp(self):
        super().setUp()
        self.p = self.folder / "a.jpg"
        self.notes = self.root / "notes.json"
        self.manifest = self.folder / "manifest.json"
        picture(self.p, 4)

    def photos(self):
        return self.s.db.execute("SELECT * FROM photos ORDER BY rowid").fetchall()

    def corrections(self, *items):
        json_file(self.notes, dict(format=FORMAT, base=self.s.get("base")["sha256"], photos=items))

    def request(self, index=0, **attrs):
        row = self.photos()[index]
        return dict(id=row["hash"], expected=fingerprint(row), target="way/1", area="exterior", **attrs)

    def test_atomic_annotations_and_manual_override(self):
        picture(self.folder/"b.jpg", 5)
        ingest(self.s, self.folder, cleared=True)
        a, b = self.request(note="重拍"), self.request(1, anchors=[dict(id="x", uv=[.1,.8], xyz=[1.,2.,3.])])
        self.corrections(a, dict(b, expected="stale"))
        with self.assertRaisesRegex(ValueError, "过期"):
            apply(self.s, self.notes)
        self.assertTrue(all(r["consent"] and r["state"] == "unassigned" for r in self.photos()))
        self.corrections(a, b)
        apply(self.s, self.notes, dry_run=True)
        self.assertTrue(all(r["consent"] for r in self.photos()))
        record = apply(self.s, self.notes)
        self.assertTrue(all(not r["consent"] and r["state"] == "ready" for r in self.photos()))
        self.assertIn("重拍", self.photos()[0]["meta"])
        picture(self.folder/"c.jpg", 6)
        ingest(self.s, self.folder)
        self.assertEqual(self.photos()[0]["target"], "way/1")
        undo(self.s, record["annotation"])
        self.assertTrue(all(not r["consent"] and r["state"] == "unassigned" for r in self.photos()))
        with self.assertRaisesRegex(ValueError, "后续"):
            undo(self.s, record["annotation"])

    def test_unknown_fields_and_stale_assignments(self):
        ingest(self.s, self.folder)
        for item in (self.request(allow_api=True), self.request(anchors=[{"id":"one"}]),
                     self.request(note="short", survey=[dict(id="x", xyz=[1., 2., 3.])])):
            self.corrections(item)
            with self.assertRaises(ValueError):
                apply(self.s, self.notes)
        self.corrections(self.request())
        change = apply(self.s, self.notes)
        assign(self.s, self.photos()[0]["hash"], "way/382786880", "interior", "1")
        with self.assertRaisesRegex(ValueError, "后续"):
            undo(self.s, change["annotation"])
        self.assertEqual(self.photos()[0]["target"], "way/382786880")

    def test_repeated_folder_after_manual_correction(self):
        json_file(self.manifest, dict(defaults=dict(target="way/1")))
        ingest(self.s, self.folder)
        assign(self.s, self.photos()[0]["hash"], "way/382786880", "interior", "2")
        picture(self.folder/"b.jpg", 55)
        self.assertEqual(ingest(self.s, self.folder)["conflicts"], 0)
        self.assertEqual(self.photos()[0]["target"], "way/382786880")
        self.assertEqual(self.photos()[1]["target"], "way/1")

    def test_nested_approval_cannot_override_a_restriction(self):
        json_file(self.manifest, dict(defaults=dict(allow_api=False)))
        json_file(self.folder/"a.jpg.json", dict(target="way/1", allow_api=True, redacted=True,
                  observations=[{"作者": "secret", "文件路径": "secret", "窗洞组数": "8", "lat": "secret"}]))
        ingest(self.s, self.folder, cleared=True)
        row = self.photos()[0]
        self.assertFalse(row["consent"])
        with self.assertRaisesRegex(ValueError, "禁止外发"):
            assign(self.s, row["hash"], "way/1", "exterior", consent=True)
        message = str(evidence_context([row]))
        self.assertNotIn("secret", message)
        self.assertIn("窗洞组数", message)
        self.assertFalse(list(groups(self.s, share=True)))

    def test_folder_name_and_better_duplicate(self):
        f = self.folder/"采矿楼"
        f.mkdir()
        picture(f/"one.jpg", 901)
        with Image.open(f/"one.jpg") as im:
            im.save(f/"two.jpg", quality=95, exif=im.getexif())
        json_file(f/"two.jpg.json", dict(anchors=[dict(id="P1", xyz=[1,2,3], uv=[.1,.8])]))
        ingest(self.s, f)
        group, rows = list(groups(self.s))[0]
        self.assertEqual(group["target"], "way/1")
        self.assertEqual(group["unique"], 1)
        self.assertIn("P1", rows[0]["meta"])

    def test_tool_cache_check(self):
        ingest(self.s, self.folder)
        result = run_tool(self.s, "plane", self.photos())
        self.assertEqual(run_tool(self.s, "plane", self.photos()), result)
        path = self.s.home/"tools"/result["id"]/"tool.json"
        json_file(path, dict(result, qc=dict(metric=True)))
        with self.assertRaisesRegex(ValueError, "工具记录"):
            run_tool(self.s, "plane", self.photos())
        self.assertNotEqual(run_tool(self.s, "plane", self.photos(), refresh=True)["id"], result["id"])

    def test_holdout_coverage(self):
        samples = [dict(meta=json.dumps(dict(survey=[dict(id=k, check=k=="C")])), id=k)
                   for k in ("A", "B", "C", "D", "D")]
        ordered, held = reserve(samples)
        self.assertTrue(held)
        self.assertEqual({r["id"] for r in ordered[:-1]}, set("ABCD"))

    def test_only_changed_chunks_requeued(self):
        json_file(self.manifest, dict(defaults=dict(target="way/1")))
        for i in range(15):
            picture(self.folder/f"drop{i}.jpg", 10+i)
        intake = ingest(self.s, self.folder, cleared=True)
        with responder(lambda url, body: response(dict(action="hold", reason="缺背面", needed="背面"))) as base:
            c = Client(self.s, "responses", share=True, model="test", url=base+"responses")
            r = run(self.s, client=c, intake=intake)
            self.assertEqual(r["intake"]["added"], 16)
            self.assertEqual(r["counts"], {"hold":3})
            picture(self.folder/"plus.jpg", 546)
            ingest(self.s, self.folder, cleared=True)
            nxt = run(self.s, client=c)
            self.assertEqual(nxt["counts"], {"hold":1})
            self.assertEqual(nxt["cached"], 2)
