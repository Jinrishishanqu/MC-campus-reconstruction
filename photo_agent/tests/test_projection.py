import io
import json
import unittest

import numpy as np
from PIL import Image, ImageDraw

from photo_agent.plane import fit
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

    def test_sfm_projection(self):
        cams = cameras()
        aligned = register(cams, points(cams))
        local = [[-.5, -1, 10], [.5, -1, 10], [.5, 1, 10], [-.5, 1, 10]]
        for i, stored in enumerate(aligned["cameras"]):
            np.testing.assert_allclose(project(stored, [world(x) for x in local]),
                                       [xy(x, cams[i]) for x in local])
