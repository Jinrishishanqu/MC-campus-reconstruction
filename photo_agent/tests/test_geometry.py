import json
import unittest
import numpy as np

from photo_agent.building import intersects_box
from photo_agent.land import kernel, field, survey, training, verify_batch, suggest_grade
from photo_agent.refine import split
from photo_agent.scene import Addition, gltf, samples
from photo_agent.versions import _proof
from photo_agent.review import camera_axes, screen, horizontal_plane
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

    def test_ground_heatmap_shares_the_render_camera(self):
        center = np.array([-670., 1032., 7.])
        xyz = center+np.array([[1.2, 0., 0.], [0., 2.4, 0.], [-2.5, -1., 0.]])
        # On a vertical north-up view the first mark is east, the second north.
        uv = screen(xyz, center, [0., 0., 1.], 64., 640, 440)
        np.testing.assert_allclose(uv, [[332., 220.], [320., 196.], [295., 230.]])
        for view in ([.001, -.001, 1.], [.8, .2, .6], [0., 0., 1.]):
            uv = screen(xyz, center, view, 52., 640, 440)
            xy = horizontal_plane(uv, center, view, 52., 640, 440)
            np.testing.assert_allclose(xy, xyz[:, :2], atol=1.e-9)
            movement = xyz[0, :2]-xyz[1, :2]
            np.testing.assert_allclose(movement@camera_axes(view)[:2, :2], (uv[0]-uv[1])*52/640)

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

    def test_proposal_uses_fit_points_only(self):
        class Surface:
            @staticmethod
            def surface(xy, road):
                np.testing.assert_array_equal(xy, [[0, 0], [1, 2], [2, 3]])
                return np.array([3., 4.50, np.nan])
        pts = [dict(id="independent", xyz=[25, 10, 73.6], check=True),
               dict(id="a", xyz=[0, 0, 3.04], check=False),
               dict(id="b", xyz=[1, 2, 4.2], check=False),
               dict(id="c", xyz=[2, 3, 3.0], check=False)]
        controls = training(Surface(), pts, road=True)
        self.assertEqual([c["id"] for c in controls], ["a", "b", "c"])
        self.assertEqual([c["delta_z_m"] for c in controls], [.04, -.30, None])
        self.assertNotIn("independent", json.dumps(controls, allow_nan=False))

    def test_radius_uses_only_training_points_and_matches_explicit_refits(self):
        controls = [dict(id=str(i), xyz=[x, y, 2.], check=False, delta_z_m=dz)
                    for i, (x, y, dz) in enumerate([(0, 0, .085), (4, 0, .085), (8, .05, .086)])]
        suggested = suggest_grade(controls)
        self.assertIn(suggested["radius_m"], [16, 20, 24])
        xy = np.array([p["xyz"][:2] for p in controls])
        k = kernel(np.linalg.norm(xy[:, None]-xy[None, :], axis=2), suggested["radius_m"])
        z = np.array([p["delta_z_m"] for p in controls])
        explicit = []
        for i in range(len(xy)):
            keep = np.arange(len(xy)) != i
            weights = np.linalg.solve(k[keep][:, keep], z[keep])
            explicit.append(abs(z[i]-k[i, keep]@weights))
        self.assertAlmostEqual(max(explicit), suggested["leave_one_out_max_m"], places=4)
        for change in (dict(delta_z_m=-.08), dict(check=True), dict(delta_z_m=None),
                       dict(delta_z_m=.005), dict(delta_z_m=.24), dict(xyz=[0, 0, 2.])):
            self.assertIsNone(suggest_grade([*controls[:2], dict(controls[2], **change)]))

    def test_merged_surfaces_preserve_reviewed_points(self):
        class Surface:
            @staticmethod
            def surface(xy, road):
                return np.array([2.])
        earth = dict(change=dict(kind="grade", samples=[dict(id="P", new_z_m=2.)]),
                     group=dict(area="terrain"), survey=[dict(id="P", xyz=[0., 0., 2.])])
        remote = dict(change=dict(field=dict(centers=[[12., 12.]], weights=[[0, 0, .12]], radius=7)))
        verify_batch(Surface(), [earth, remote])
        remote["change"]["field"]["centers"] = [[.1, .1]]
        with self.assertRaisesRegex(ValueError, "后续坡路"):
            verify_batch(Surface(), [earth, remote])
        earth["change"]["samples"][0]["new_z_m"] = 2.02
        with self.assertRaisesRegex(ValueError, "合并后"):
            verify_batch(Surface(), [earth])

    def test_qa_rejects_unresolved_issues(self):
        with self.assertRaises(ValueError):
            _proof(None, dict(review=dict(verdict="accept", issues=["存在遮挡"], confidence=.99)))
