"""Optional full v40 integration. Synthetic images and a loopback API, never publishes."""
import json
import os
from pathlib import Path
import tempfile
import unittest

import numpy as np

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
WINDOW = "relation/6036156"
# An imaginary path in a spare grass strip. The fifth point is never used to build it.
WALK = [[-847.0784, 1146.0405, 6.8801], [-840.2213, 1151.7832, 6.7775],
        [-841.8366, 1158.5740, 6.6567], [-850.5452, 1160.6141, 6.6822],
        [-841.0290, 1155.1786, 6.7176]]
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
                     up=4.1, inset=0., copies=1, pitch=0., material="metal", measurements=[]), **kwargs)


def resize():
    return part(kind="resize", face=1671, height=1.08, width=1.11, up=5.133, along=0., depth=0.)


def measured_window(path, model, defaults):
    """Known change at a real linked bay. The four phone-like views are artificial."""
    from model import enu
    from photo_agent.tests.test_tools import grid
    from photo_agent.tests.test_projection import synthetic
    i = 1671
    origin = enu(model.offset[i])
    axis = enu(model.linear[i][:, 0])
    axis /= np.linalg.norm(axis)
    center = origin+[0., 0., 34.13715-origin[2]]
    boxes = [(.18, .48, .2, .72), (.49, .87, .39, .86), (.24, .83, .31, .75), (.13, .35, .1, .42)]
    meta = []
    for n, (a,b,c,d) in enumerate(boxes):
        anchors = grid()
        for pt in anchors:
            u,v = pt["uv"]
            x = ((u-a)/(b-a)-.5)*2.5002
            z = (.5-(v-c)/(d-c))*2.6216
            pt["xyz"] = (center+axis*x+[0, 0, z]).tolist()
        (path/f"{n}.jpg").write_bytes(synthetic(a=a,b=b,c=c,d=d))
        meta.append(dict(file=f"{n}.jpg", anchors=anchors, note=f"fixture-{n}"))
    json_file(path/"manifest.json", dict(defaults=defaults, photos=meta))
    return boxes


def rendered_window(path, model, target, before=False):
    """Capture the actual linked v40 mesh, once unchanged and once with a larger opening."""
    from photo_agent.scene import UP, normalized
    from photo_agent.review import project
    from photo_agent.tests.test_tools import grid
    from model import enu
    from PIL import Image
    scene = Scene(model)
    i = 1671
    axis = normalized(enu(model.linear[i][:, 0]))
    front = np.cross(axis, UP)
    center = enu(model.offset[i]).copy()
    center[2] = 34.13715
    group = dict(target=WINDOW, area="exterior", section="南立面")
    if not before:
        build(scene, target, "exterior", "", resize())
    meta = []
    for k, (span, dx, dz) in enumerate([(6., .34, .27), (7.2, -.84, -.47), (5.9, .54, -.26), (6.1, -.33, .4)]):
        c = center+dx*axis+UP*dz
        pixels = project(scene, group, c, span, front, span, 960, 824)
        Image.fromarray(pixels).save(path/f"{k}.jpg", quality=93)
        pts = grid()
        for pt in pts:
            u, v = pt["uv"]
            pt["xyz"] = (c+span*(u-.5)*axis+(.5-v)*span*(824/960)*UP).tolist()
        meta.append(dict(file=f"{k}.jpg", anchors=pts))
    json_file(path/"manifest.json", dict(defaults=group, photos=meta))
    return meta


def path_survey():
    return [dict(id="S"+str(i), xyz=xyz.copy(), check=i == 4) for i, xyz in enumerate(WALK)]


def walkway():
    return dict(kind="walkway", radius=0., width=1.4, points=["S0", "S1", "S2", "S3"])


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
            defaults["survey"] = path_survey() if section == "草地步道" else survey_for(target)
        if target == FACADE:
            from photo_agent.tests.test_tools import grid
            defaults["anchors"] = grid()
        if target == WINDOW:
            self.boxes = measured_window(f, self.model, defaults)
        else:
            json_file(f/"manifest.json", dict(defaults=defaults))
            for i in range(4):
                picture(f/f"{i}.jpg", seed+i)
        self.assertEqual(ingest(self.store, f, cleared=True)["added"], 4)

    def test_01_registry_and_floor(self):
        self.assertEqual((self.info["counts"]["building"], self.info["parts"], self.info["levels"],
                          self.info["unplaced"]), (362, 364, 78, 2))
        before = Scene(self.model)
        with self.assertRaisesRegex(ValueError, "玻璃"):
            build(before.fork(), self.store.target(FACADE), "exterior", "", part(up=2.6))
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
        self.assertEqual(c["samples"][-1]["id"], "P3")
        self.assertTrue(c["samples"][-1]["check"])
        self.assertGreater(c["samples"][0]["old_error_m"], .2)
        self.assertAlmostEqual(c["samples"][-1]["error_m"], c["check_max_m"])
        affected = adjust_routes(scene, parent_routes(self.store, "base"), [c])
        self.assertIn("Avenue", affected)
        self.assertIn("Qiuzhi", affected)
        pts[-1]["xyz"][2] += .3
        with self.assertRaises(ValueError):
            apply_land(Scene(self.model), self.store, self.store.target(ROAD), dict(grade(), kind="align"), pts)

    def test_02_opening_and_path_limits(self):
        before = Scene(self.model)
        trial = before.fork()
        target = self.store.target(WINDOW)
        with self.assertRaisesRegex(ValueError, "窗台"):
            build(before.fork(), target, "exterior", "", dict(resize(), up=2.4))
        with self.assertRaisesRegex(ValueError, "标准矩形"):
            build(before.fork(), target, "exterior", "", dict(resize(), face=1673))
        build(trial, target, "exterior", "", resize())
        with self.assertRaises(ValueError):
            build(trial, target, "exterior", "", dict(resize(), width=.94))
        for (i, j), v in trial.fixed.items():
            self.assertEqual(i, 1671)
            p = self.model.parts(i)[j]
            outside = (p.positions[:, 1] < 3.259) | (p.positions[:, 1] > 6.521)
            np.testing.assert_array_equal(v[outside], before.vertices(i, j)[outside])
        with self.assertRaisesRegex(ValueError, "检查点"):
            apply_land(before.fork(), self.store, self.store.target(ROAD), walkway(), path_survey()[:4])
        checks = path_survey()
        checks[-1]["xyz"][0] += .5
        with self.assertRaisesRegex(ValueError, "独立检查点"):
            apply_land(before.fork(), self.store, self.store.target(ROAD), walkway(), checks)

    def test_02_calibrated_opening(self):
        from photo_agent.agent import evaluate
        from photo_agent.intake import groups
        from photo_agent.plane import fit
        from photo_agent.window_match import candidates
        target = self.store.target(WINDOW)
        scene = Scene(self.model)
        # The rendered clear glass is ~7% smaller than the aperture on all views.
        # That agreement alone must not shrink the original geometry.
        path = self.root/"unchanged"
        path.mkdir()
        views = rendered_window(path, self.model, target, before=True)
        imgs = [("fixture", (path/a["file"]).read_bytes()) for a in views]
        frames = [fit(a["anchors"]) for a in views]
        self.assertEqual(candidates(scene, target, frames, imgs), [])
        self.assertEqual(candidates(scene, target, frames[:1], imgs[:1]), [])

        path = self.root/"changed"
        path.mkdir()
        rendered_window(path, self.model, target)
        requests = []
        def mock(url, payload):
            inputs = payload["input"][0]["content"]
            prompt = inputs[0]["text"]
            rule = payload["text"]["format"]["schema"]["properties"]
            requests.append((len([p for p in inputs if p["type"] == "input_image"]), prompt))
            if "needed" in rule:
                return response(dict(action="inspect_opening", reason="test", needed=""))
            if "selected" in rule:
                return response(dict(verdict="confirm", selected=0, boundary=answer,
                                     confidence=.98, evidence=[0, 1, 2], reason="edge check"))
            return response(dict(verdict="accept", reason="test", confidence=.98, evidence=[0, 1, 3], issues=[]))
        with Store(self.root/"measure", init=True) as s, responder(mock) as base:
            initialize(s)
            self.assertEqual(ingest(s, path, cleared=True)["added"], 4)
            group, rows = next(iter(groups(s)))
            self.assertEqual(len(rows), 4)
            for answer in ("wall", "glass"):
                requests.clear()
                client = Client(s, "responses", share=True, calls=3, model="test-"+answer, url=base+"responses")
                result, item = evaluate(s, client, group, rows, lambda: scene, self.root/"checks", False)
                self.assertTrue((self.root/"checks/opening-0.png").is_file())
                self.assertNotIn("frame_allowance_m", requests[1][1])
                self.assertNotIn('"boundary":"glass"', requests[1][1])
                if answer == "wall":
                    self.assertIsNone(item)
                    self.assertEqual(result["status"], "hold")
                    self.assertIn("独立确认", result["reason"])
                    self.assertEqual(len(requests), 2)
                    continue
                self.assertEqual(result["status"], "qualified", result)
                self.assertFalse(result["auto"])
                self.assertEqual([n for n, _ in requests], [3, 1, 7])
                self.assertNotIn("edge check", requests[-1][1])
                self.assertNotIn("glass_m", requests[-1][1])
                change = item[0]["change"]
                self.assertFalse(change["calibrated"])
                self.assertTrue(change["reprojection"]["independent"])
                self.assertEqual(change["boundary"], "glass")
                np.testing.assert_allclose(change["size"], [2.5002, 2.6216], atol=.021)
                np.testing.assert_allclose(change["measured_visible_m"], [2.337, 2.443], atol=.021)
                # The actual rim is recessed from the outer face of the brick wall.
                depth = np.mean(change["visible"], axis=0)-np.mean(change["aperture"], axis=0)
                self.assertAlmostEqual(np.linalg.norm(depth), .1815, places=3)
                self.assertFalse(scene.fixed)
                self.assertEqual(s.get("head"), "base")

    def test_03_full_loop(self):
        self.group("a", FACADE, "exterior", 7)
        self.group("b", HILL, "terrain", 23)
        self.group("c", ROAD, "road", 42)
        self.group("d", "way/218454589", "interior", 58, "1")
        self.group("e", WINDOW, "exterior", 70, "南立面")
        self.group("f", ROAD, "road", 83, "草地步道")
        requests, prompts = [], []
        def mock(url, payload):
            inputs = payload["input"][0]["content"]
            prompt = inputs[0]["text"]
            rule = payload["text"]["format"]["schema"]["properties"]
            requests.append(len([p for p in inputs if p["type"] == "input_image"]))
            if '"area":"road"' in prompt or '"area":"terrain"' in prompt:
                prompts.append((rule, prompt))
            if "needed" in rule:
                if "grade" in rule["action"]["enum"]:
                    return response(dict(action="grade", reason="synthetic matching surface", needed="",
                                         evidence=[0, 1], confidence=.96))
                if "plane" in rule["action"]["enum"]:
                    return response(dict(action="plane", reason="synthetic test", needed=""))
                return response(dict(action="model", reason="synthetic test", needed=""))
            if "operations" in rule:
                op = (walkway() if "草地步道" in prompt else grade() if "controls" in prompt else
                      resize() if "南立面" in prompt else part(kind="desk", along=29.8, width=1.2,
                      height=.76, up=0., inset=3.) if "floor_z" in prompt else part())
                if op["kind"] == "resize":
                    context = json.loads(prompt.split("对象与证据 ")[1].split("\n")[0])
                    for view in context["photos"][:2]:
                        a,b,c,d = self.boxes[int(view["note"].split("-")[-1])]
                        op["measurements"].append(dict(index=view["index"], corners=[[a,c],[b,c],[b,d],[a,d]]))
                if "measurements" not in rule["operations"]["items"]["properties"]:
                    op.pop("measurements", None)
                return response(dict(action="propose", reason="synthetic test", confidence=.96,
                                     operations=[op], evidence=[0, 1]))
            reject = '"area":"road"' in prompt and "草地步道" not in prompt
            return response(dict(verdict="reject" if reject else "accept",
                                 reason="synthetic test", confidence=.98, evidence=[0, 1, 3],
                                 issues=["unverified"] if reject else []))
        with responder(mock) as base:
            client = Client(self.store, "responses", share=True, calls=20, model="test", url=base+"responses")
            report = run(self.store, client=client, advance=True)
            self.assertIsNotNone(report["candidate"], report)
            self.assertEqual(report["counts"], {"qualified": 5, "reject": 1}, report)
            self.assertIn(7, requests)
            self.assertEqual(requests.count(8), 3)  # four sources, render triplet, check map
            self.assertEqual(len(prompts), 7)
            for rule, prompt in prompts:
                if "verdict" in rule:
                    self.assertIn('"check":true', prompt)
                    self.assertIn('"new_z_m"', prompt)
                else:
                    self.assertNotIn('"P3"', prompt)
                    self.assertNotIn('"S4"', prompt)
                    self.assertNotIn('7.7369', prompt)
                    self.assertIn('"delta_z_m"', prompt)
                    if "operations" in rule:
                        self.assertIn('"model_z_m"', prompt)
            slope = next(d for d in report["decisions"] if d["group"]["target"] == HILL)
            self.assertEqual([r["id"] for r in slope["samples"] if r["check"]], ["P3"])
            self.assertLess(slope["samples"][-1]["error_m"], .02)
            self.assertTrue(slope["survey_view"])
            self.assertEqual(slope["grade_check"]["radius_m"], 20)
            self.assertEqual(slope["proposal"]["operations"][0]["radius"], 20)
            path = next(d for d in report["decisions"] if d["group"]["section"] == "草地步道")
            self.assertEqual(len(path["samples"]), 5)
            self.assertIsNone(path["samples"][0]["old_error_m"])
            self.assertAlmostEqual(path["samples"][-1]["error_m"], .018, delta=.01)
            self.assertFalse(report["advanced"])
            rev = report["candidate"]
            s = self.store
            self.assertEqual(s.get("head"), "base")
            again = run(s, client=client)
            self.assertEqual(again["cached"], 6)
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
            self.assertEqual(len(info["changes"]), 5)
            self.assertEqual(sum(f.endswith("/survey.png") for f in info["files"]), 2)
            k = next(i for i, entry in enumerate(info["changes"], 1) if entry["group"]["target"] == FACADE)
            archive = json.loads((folder(s, rev)/f"review-{k}"/"evidence.json").read_bytes())
            self.assertEqual(len(archive["tools"]), 1)
            self.assertEqual(archive["tools"][0]["tool"], "plane")
            self.assertEqual(len(archive["tools"][0]["photos"]), 3)
            self.assertEqual(len(archive["photos"]), 4)
            opening = next(x for x in info["changes"] if x["group"]["target"] == WINDOW)
            self.assertTrue(opening["change"]["reprojection"]["independent"])
            self.assertEqual(opening["window_candidates"][0]["node"], 1671)
            i = info["changes"].index(opening)+1
            self.assertTrue((folder(s, rev)/f"review-{i}/opening-0.png").is_file())
            self.assertFalse(opening["auto"])
            np.testing.assert_allclose(opening["change"]["size"], [2.5,2.622], atol=.001)
            routes = parent_routes(s, rev)
            self.assertEqual(len(routes), 45)
            self.assertTrue(routes[-1]["key"].startswith("Photo"))
            check_blend = os.environ.get("CAMPUS_TEST_BLEND") == "1"
            result = export(s, rev, blend=check_blend)
            if check_blend:
                report = json.loads((Path(result["folder"])/"blend-check.json").read_bytes())
                self.assertGreaterEqual(report["changed_objects"], 5)
                self.assertEqual(len(report["cameras"]), 3)
            self.assertEqual(result["sha256"], info["stats"]["sha256"])
            from photo_agent.catalog import Model
            exported = Model(Path(result["folder"])/"CSU.glb")
            original = self.model.nodes[1671]["mesh"]
            self.assertNotEqual(exported.nodes[1671]["mesh"], original)
            peers = [i for i, n in enumerate(self.model.nodes) if n.get("mesh") == original and i != 1671]
            self.assertTrue(peers)
            self.assertTrue(all(exported.nodes[i] == self.model.nodes[i] for i in peers))
            for p, q in zip(self.model.parts(peers[0]), exported.parts(peers[0])):
                np.testing.assert_array_equal(p.positions, q.positions)
            # Read the exported masonry opening independently of its metadata.
            brick = next(p for p in exported.parts(1671) if p.material == "brick")
            middle = brick.positions[(brick.positions[:, 1] > 3.261) & (brick.positions[:, 1] < 6.519)]
            np.testing.assert_allclose(np.ptp(middle[:, :2], axis=0)*exported.nodes[1671]["scale"][:2],
                                       [2.5, 2.622], atol=.001)
            del exported
            if os.environ.get("CAMPUS_TEST_REPORT"):
                publish_demo(s, os.environ["CAMPUS_TEST_REPORT"],
                             "隔离演示　·　使用模拟测点、测试图案和模拟接口回答。几何经实际整模读写，所有试验均未进入校园正式版本。")
            self.assertEqual(switch(s)["head"], "base")
            self.assertEqual(history(s)["head"], "base")
            self.assertEqual(switch(s, rev)["head"], rev)
            switch(s)
            self.assertEqual(promote(s, other, automatic=True)["head"], other)
            switch(s)
            from photo_agent.maintenance import audit, backup
            duplicate = self.root/"restored"
            self.assertTrue(audit(s)["ok"])
            with self.assertRaises(ValueError):
                backup(s, s.home/"duplicate")
            self.assertEqual(backup(s, duplicate)["revisions"], 2)
            with self.assertRaises(ValueError):
                backup(s, duplicate)
            (folder(s, other)/"review-1"/"after.png").write_bytes(b"invalid")
            with self.assertRaises(ValueError):
                audit(s)
            with Store(duplicate) as recovered:
                self.assertEqual(audit(recovered, full=True)["rebuilt"], 2)
                self.assertEqual(switch(recovered, other)["head"], other)
                self.assertEqual(list((recovered.home/"inbox").iterdir()), [])
                self.assertTrue((recovered.home/"index.html").is_file())
            with self.assertRaises(ValueError):
                switch(s, other)
            self.assertEqual(s.get("head"), "base")
            self.assertEqual(sha(s.home/"base/CSU.glb"), self.info["base"]["sha256"])


def publish_demo(store, name, notice):
    """Keep only the offline report and its synthetic image assets on explicit request."""
    from photo_agent.report import generate
    import re
    import shutil
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,48}", name):
        raise ValueError("请给示例一个新的目录名")
    dest = ROOT/"build"/name
    dest.mkdir()
    with store.transaction():
        store.set("notice", notice)
    page = generate(store)
    shutil.copyfile(page, dest/page.name)
    for directory, pattern in [("objects", "*.jpg"), ("versions", "*.png"), ("runs", "*.png")]:
        for p in (store.home/directory).rglob(pattern):
            other = dest/p.relative_to(store.home)
            other.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, other)
    return dest
