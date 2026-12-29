import io
import json
import unittest

import numpy as np
from PIL import Image, ImageDraw

from photo_agent.plane import fit, transform
from photo_agent.window_match import detect, selected, check_alternate
from photo_agent.reprojection import rectangle, project, inspect_view, verify
from photo_agent.tests.test_control3d import cameras, points, world, xy
from photo_agent.control3d import register
from photo_agent.tests.test_tools import grid, corners


def synthetic(width=890, height=660, a=.25, b=.45, c=.5, d=.8, noise=False):
    if noise:
        image = Image.fromarray(np.random.default_rng(58).integers(10, 225, (height, width), dtype="u1"))
    else:
        image = Image.new("RGB", (width, height), "#b8ac95")
        ImageDraw.Draw(image).rectangle((int(a*width), int(c*height), int(b*width), int(d*height)),
                                        fill="#24414c")
    stream = io.BytesIO()
    image.save(stream, "JPEG", quality=93)
    return stream.getvalue()


class Projection(unittest.TestCase):
    def setUp(self):
        self.frame = fit(grid())
        self.quad = rectangle(np.array([3.5, 20., 3.5]), np.array([1., 0, 0]), 2., 3.)
        self.evidence = [("one", synthetic()), ("two", synthetic(1000, 810))]
        self.row = {"meta": json.dumps(dict(anchors=grid()))}

    def test_photo_edges_and_holdout(self):
        checked = verify(self.quad, [self.frame]*2, [corners(0), corners(1)], self.evidence,
                         (self.row, synthetic(620,510)))
        self.assertTrue(checked["independent"])
        self.assertTrue(checked["views"][-1]["holdout"])
        checked = verify(self.quad, [self.frame]*2, [corners(0), corners(1)], self.evidence)
        self.assertFalse(checked["independent"])
        with self.assertRaisesRegex(ValueError, "留出图"):
            verify(self.quad, [self.frame]*2, [corners(0), corners(1)], self.evidence,
                   (self.row, synthetic(a=.55,b=.85,c=.1,d=.4)))

    def test_false_alignment(self):
        with self.assertRaisesRegex(ValueError, "四角"):
            inspect_view(self.quad, self.frame, synthetic(), corners(0, .06)["corners"])
        with self.assertRaisesRegex(ValueError, "量测立面"):
            project(self.frame, np.array(self.quad)+np.array([0, 1., 0]))
        with self.assertRaisesRegex(ValueError, "过小"):
            inspect_view(self.quad, self.frame, synthetic(60, 50))
        with self.assertRaisesRegex(ValueError, "边缘不足"):
            verify(self.quad, [self.frame]*2, [corners(0), corners(1)], [("n",synthetic(noise=True))]*2)

    def test_measure_known_bay_with_perspective(self):
        # A non-affine warp of the surveyed rectangle, reversed model orientation.
        matrix = np.array([[.86, .14, .015], [.08, .87, .03], [.19, -.08, 1.]])
        anchors = grid()
        for a in anchors:
            a["uv"] = transform(matrix, [a["uv"]])[0].tolist()
        f = fit(anchors)
        image = Image.new("L", (1010, 804), 172)
        uv = transform(matrix, corners(0)["corners"])
        ImageDraw.Draw(image).polygon([tuple(q) for q in uv*[1009, 803]], fill=35)
        box, dims, edge = detect(np.asarray(image), f, np.array([3.5, 20., 3.5]),
                                 np.array([-1., 0, 0]), 1.85, 2.74, "plain")
        self.assertEqual(edge, "wall")
        np.testing.assert_allclose(dims, [3.5, 20., 3.5, 2., 3.], atol=.032)
        np.testing.assert_allclose(box, uv, atol=.003)

    def test_reject_ambiguous_measurement(self):
        frame = self.frame
        center, axis = np.array([3.5, 20., 3.5]), np.array([1., 0, 0])
        def attempt(gray, direction=axis):
            return detect(gray, frame, center, direction, 2., 3., "plain")
        image = np.full((801, 1001), 165, dtype="u1")
        with self.assertRaisesRegex(ValueError, "连续"):
            attempt(image)
        image[400:640, 250:450] = 54
        with self.assertRaisesRegex(ValueError, "方向"):
            attempt(image, np.array([0., 1, 0]))
        with self.assertRaisesRegex(ValueError, "像素"):
            attempt(image[::10, ::10])
        # Occlude most of the edges.
        partial = image.copy()
        partial[402:580] = 165
        with self.assertRaises(ValueError):
            attempt(partial)
        with self.assertRaisesRegex(ValueError, "中心"):
            attempt(np.roll(image, 12, axis=1))
        image[400:640, 262:268] = 165
        with self.assertRaisesRegex(ValueError, "复线"):
            attempt(image)

    def test_only_confirmed_photo_ids(self):
        # Only the first three of these four valid images were shown to the decision maker.
        info = dict(views=[0, 1, 2, 3], original_m=[1.85, 2.74], frame_allowance_m=[0., 0.], boundary="wall")
        options = [(info, dict(measurements=[corners(i) for i in range(4)]))]
        frames = [self.frame]*4
        self.assertEqual(selected(options, frames, 0, [1, 2], "wall")["measurements"],
                         [corners(1), corners(2)])
        for index, ids, edge in [(1, [0, 1], "wall"), (0, [1, 3], "wall"), (0, [1, 1], "wall"),
                                 (0, [0], "wall"), (0, [0, 1], "glass"), (0, [0, 1], "unknown")]:
            with self.assertRaises(ValueError):
                selected(options, frames, index, ids, edge)

    def test_alternate_path_cannot_overrule_measurement(self):
        info = dict(node=42, up=5.12, observed_m=[2., 3.], boundary="wall")
        op = dict(face=42, up=5.12, measurements=[corners(0), corners(1)])
        change = dict(size=[2.01, 3.02])
        check_alternate([(info, {})], op, change)
        with self.assertRaisesRegex(ValueError, "冲突"):
            check_alternate([(info, {})], op, dict(size=[2.2, 3.]))
        with self.assertRaisesRegex(ValueError, "边界"):
            check_alternate([(info, {})], dict(op, measurements=[]), change)
        with self.assertRaisesRegex(ValueError, "边界"):
            check_alternate([(dict(info, boundary="glass"), {})], op, change)

    def test_sfm_projection(self):
        cams = cameras()
        aligned = register(cams, points(cams))
        local = [[-.5, -1, 10], [.5, -1, 10], [.5, 1, 10], [-.5, 1, 10]]
        for i, stored in enumerate(aligned["cameras"]):
            np.testing.assert_allclose(project(stored, [world(x) for x in local]),
                                       [xy(x, cams[i]) for x in local])
