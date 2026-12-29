import json
import unittest
import numpy as np

from photo_agent.building import intersects_box
from photo_agent.land import kernel, field, survey
from photo_agent.refine import split
from photo_agent.scene import Addition, gltf, samples
from photo_agent.versions import _proof
from photo_agent.catalog import Model
from model import enu


class Geometry(unittest.TestCase):
    def test_coordinates_box_and_ground(self):
        pt = np.array([[4., 5., 6.]])
        np.testing.assert_allclose(gltf(pt), [[4., 6., -5.]])
        np.testing.assert_allclose(enu(gltf(pt)), pt)
        new = Addition("test", {})
        new.box("concrete", np.array([1., 1., 1.]), [2, 2, 2], np.array([1., 0., 0.]))
        triangles = next(new.triangles())[1]
        np.testing.assert_allclose(samples(triangles, [[.5, .5], [1.5, 1.5]]), [2, 2])
        self.assertFalse(np.isfinite(samples(triangles, [[3, 3]])[0]))

    def test_wall_through_desk_and_near_miss(self):
        t = np.array([[[0., -2., -1], [0, 2, -1], [0, 0, 3]]])
        self.assertTrue(intersects_box(t, np.ones(3)*.3))
        self.assertFalse(intersects_box(t+np.array([.31, 0, 0]), np.ones(3)*.3))
        near = np.array([[[1.7, 1., 0.], [.92, 1.7, 0.], [1.7, .92, 0.]]])
        self.assertFalse(intersects_box(near, np.ones(3)))

    def test_conforming_edge_splits(self):
        vertices = np.array([[0, 0, 0], [13, 0, 0], [13, 11, 0], [0, 11, 0]], float)
        v, (indices, normal, uv) = split(vertices, np.array([[0, 1, 2], [2, 3, 0]]),
                                        np.tile([0., 0., 1.], (4, 1)), vertices[:, :2],
                                        np.array([[2., 2.], [5., 6.]]))
        self.assertGreater(len(v), 4)
        a, b, c = np.moveaxis(v[indices], 1, 0)
        area = np.cross(b-a, c-a)[:, 2]
        self.assertTrue(np.all(area > 0))
        self.assertAlmostEqual(area.sum()/2, 13*11)
        np.testing.assert_allclose(normal[:, 2], 1)
        np.testing.assert_allclose(uv, v[:, :2])
        edges = np.sort(np.stack([indices, np.roll(indices, 1, axis=1)], axis=-1).reshape(-1, 2), axis=1)
        edges, counts = np.unique(edges, axis=0, return_counts=True)
        boundary = v[edges[counts == 1]].mean(1)
        self.assertTrue(((boundary[:, 0] == 0) | (boundary[:, 0] == 13) |
                         (boundary[:, 1] == 0) | (boundary[:, 1] == 11)).all())

    def test_survey_scope(self):
        fit = dict(centers=[[0., 0.]], weights=[[0, 0, .12]], radius=7)
        np.testing.assert_allclose(field([[0., 0.], [7., 0.], [-4, 6]], fit)[:, 2], [.12, 0, 0])
        def point(height):
            return dict(meta=json.dumps(dict(survey=[dict(id="x", xyz=[0., 0., height])])))
        self.assertEqual(len(survey([point(1), point(1.01)])), 1)
        with self.assertRaises(ValueError):
            survey([point(1), point(1.2)])

    def test_qa_rejects_unresolved_issues(self):
        with self.assertRaises(ValueError):
            _proof(None, dict(review=dict(verdict="accept", issues=["存在遮挡"], confidence=.99)))
