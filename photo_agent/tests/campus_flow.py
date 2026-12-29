"""Optional full v40 integration. Synthetic images and a loopback API, never publishes."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from photo_agent.agent import run
from photo_agent.api import Client
from photo_agent.building import build
from photo_agent.catalog import initialize, baseline
from photo_agent.intake import ingest
from photo_agent.land import apply_land
from photo_agent.scene import Scene
from photo_agent.store import Store, json_file, ROOT, sha
from photo_agent.tests.test_intake import picture
from photo_agent.tests.test_api import responder, response
from photo_agent.versions import (adjust_routes, export, folder, history, manifest, parent_routes,
                                  promote, restore, switch)

FACADE = "way/382877674"
ROAD = "route/Qiuzhi"
HILL = "terrain/XX/1/-7"
CONTROLS = {
    HILL: [[139., -691., -2.258], [145., -691., -2.2763], [142., -685., -1.8585], [142., -688., -2.059]],
    ROAD: [[-863.274, 1255.089, 7.6367], [-863.833, 1259.3, 7.7102],
           [-864.391, 1263.511, 7.7764], [-864.056, 1260.985, 7.7369]],
}


def survey_for(key):
    return [dict(id="P"+str(i), xyz=xyz, check=i == 3) for i, xyz in enumerate(CONTROLS[key])]


def part(**kwargs):
    return dict(dict(kind="awning", face=0, along=24.1, width=2., height=.25, depth=.8,
                     up=2.6, inset=0., copies=1, pitch=0., material="metal", measurements=[]), **kwargs)


def grade():
    return dict(kind="grade", radius=12., width=0., points=[])


class Campus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT/"build").mkdir(exist_ok=True)
        cls.tmp = tempfile.TemporaryDirectory(dir=ROOT/"build")
        cls.root = Path(cls.tmp.name)
        cls.store = Store(cls.root / "state", init=True)
        cls.info = initialize(cls.store)
        cls.model = baseline(cls.store)

    @classmethod
    def tearDownClass(cls):
        cls.store.db.close()
        cls.tmp.cleanup()

    def group(self, name, target, area, seed, section=""):
        f = self.root / name
        f.mkdir()
        defaults = dict(target=target, area=area, section=section)
        if target in CONTROLS:
            defaults["survey"] = survey_for(target)
        json_file(f/"manifest.json", dict(defaults=defaults))
        for i in range(4):
            picture(f/f"{i}.jpg", seed+i)
        self.assertEqual(ingest(self.store, f, cleared=True)["added"], 4)

    def test_01_registry_and_floor(self):
        self.assertEqual((self.info["counts"]["building"], self.info["parts"], self.info["levels"],
                          self.info["unplaced"]), (362, 364, 78, 2))
        before = Scene(self.model)
        mine = self.store.target("way/218454589")
        op = part(kind="desk", along=21.3, width=1.2, height=.76, up=0., inset=3.)
        with self.assertRaisesRegex(ValueError, "相交"):
            build(before.fork(), mine, "interior", "1", op)
        with self.assertRaisesRegex(ValueError, "未定位"):
            build(before.fork(), mine, "interior", "T302", op)
        op.update(along=29.8)
        scene = before.fork()
        build(scene, mine, "interior", "1", op)
        self.assertEqual(len(scene.additions), 1)
        self.assertEqual(len(before.additions), 0)

    def test_02_road(self):
        scene = Scene(self.model)
        pts = survey_for(ROAD)
        for p in pts:
            x, y, z = p["xyz"]
            p["xyz"] = [x+.21, y, z-.073]
        c = apply_land(scene, self.store, self.store.target(ROAD), dict(grade(), kind="align"), pts)
        self.assertLess(max(c["after_m"]), .025)
        affected = adjust_routes(scene, parent_routes(self.store, "base"), [c])
        self.assertIn("Avenue", affected)
        self.assertIn("Qiuzhi", affected)
        pts[-1]["xyz"][2] += .3
        with self.assertRaises(ValueError):
            apply_land(Scene(self.model), self.store, self.store.target(ROAD), dict(grade(), kind="align"), pts)

    def test_03_full_loop(self):
        self.group("a", FACADE, "exterior", 7)
        self.group("b", HILL, "terrain", 23)
        self.group("c", ROAD, "road", 42)
        self.group("d", "way/218454589", "interior", 58, "1")
        requests = []
        def mock(url, payload):
            inputs = payload["input"][0]["content"]
            prompt = inputs[0]["text"]
            rule = payload["text"]["format"]["schema"]["properties"]
            requests.append(len([p for p in inputs if p["type"] == "input_image"]))
            if "needed" in rule:
                return response(dict(action="model", reason="synthetic test", needed=""))
            if "operations" in rule:
                op = (grade() if "controls" in prompt else part(kind="desk", along=29.8, width=1.2,
                      height=.76, up=0., inset=3.) if "floor_z" in prompt else part())
                op.pop("measurements", None)
                return response(dict(action="propose", reason="synthetic test", confidence=.96,
                                     operations=[op], evidence=[0, 1]))
            reject = '"area":"road"' in prompt
            return response(dict(verdict="reject" if reject else "accept",
                                 reason="synthetic test", confidence=.98, evidence=[0, 1, 3],
                                 issues=["unverified"] if reject else []))
        with responder(mock) as base:
            client = Client(self.store, "responses", share=True, calls=20, model="test", url=base+"responses")
            report = run(self.store, client=client, advance=True)
            self.assertIsNotNone(report["candidate"], report)
            self.assertEqual(report["counts"], {"qualified": 3, "reject": 1})
            self.assertIn(7, requests)
            self.assertFalse(report["advanced"])
            rev = report["candidate"]
            s = self.store
            self.assertEqual(s.get("head"), "base")
            again = run(s, client=client)
            self.assertEqual(again["cached"], 4)
            with self.assertRaises(ValueError):
                promote(s, rev, automatic=True)
            # A second branch out of the same base must not silently replace a newer HEAD.
            second = run(s, client=client, target=HILL, refresh=True)
            other = second["candidate"]
            self.assertIsNotNone(other, second)
            promote(s, rev)
            with self.assertRaises(ValueError):
                promote(s, other)
            info = manifest(s, rev)
            self.assertIn("Hillside", info["affected_routes"])
            self.assertEqual(len(info["changes"]), 3)
            check_blend = os.environ.get("CAMPUS_TEST_BLEND") == "1"
            result = export(s, rev, blend=check_blend)
            if check_blend:
                report = json.loads((Path(result["folder"])/"blend-check.json").read_bytes())
                self.assertGreaterEqual(report["changed_objects"], 3)
                self.assertEqual(len(report["cameras"]), 3)
            self.assertEqual(result["sha256"], info["stats"]["sha256"])
            self.assertEqual(switch(s)["head"], "base")
            self.assertEqual(history(s)["head"], "base")
            self.assertEqual(switch(s, rev)["head"], rev)
            switch(s)
            self.assertEqual(promote(s, other, automatic=True)["head"], other)
            switch(s)
            (folder(s, other)/"review-1"/"after.png").write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                switch(s, other)
            self.assertEqual(s.get("head"), "base")
            self.assertEqual(sha(s.home/"base/CSU.glb"), self.info["base"]["sha256"])
