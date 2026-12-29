import unittest
import numpy as np
from photo_agent.control3d import metric_box, register


def cameras():
    # Three cameras in an arbitrary local frame. Unit depth 1.6 m, looking north.
    output = []
    for i, x in enumerate((-2, 0., 2)):
        p = [[.8, 0, .5, -.8*x], [0, .8, .5, 0], [0, 0, 1., 0]]
        output.append(dict(index=i, size=[1600, 1600], center=[x, 0., 0.], projection=p))
    return output


def world(pt):
    x, y, z = pt
    return [100+x*1.6, -20+z*1.6, 7-y*1.6]


def xy(pt, view):
    u, v, d = np.array(view["projection"]) @ np.r_[pt, 1.]
    return [u/d, v/d]


def points(cams):
    loc = [[-2, 2, 10], [-2, -2, 10], [2, -2, 10], [2, 2, 10], [1, 1, 11]]
    return [[dict(id=str(i), xyz=world(pt), uv=xy(pt, cam), check=i == 4) for i, pt in enumerate(loc)] for cam in cams]


class Alignment(unittest.TestCase):
    def test_held_out_registration_and_measurement(self):
        cams = cameras()
        fit = register(cams, points(cams))
        self.assertLess(fit["check_max_m"], .001)
        box = [[-.5, -1, 10], [.5, -1, 10], [.5, 1, 10], [-.5, 1, 10]]
        obs = [dict(index=c["index"], corners=[xy(p, c) for p in box]) for c in cams]
        np.testing.assert_allclose(metric_box(fit, obs), [100, -4, 7, 1.6, 3.2])
        obs[0]["corners"][1][0] += .1
        with self.assertRaises(ValueError):
            metric_box(fit, obs)

    def test_calibration_controls_output_fields(self):
        from photo_agent.agent import proposal_spec
        ext = dict(area="exterior")
        indoor = dict(area="interior")
        fit = register(cameras(), points(cameras()))
        for group, frames, enabled in [(ext, [], False), (ext, [{"valid": True}, {"valid": False}], False),
                                       (ext, [{"valid": True}]*2, True), (ext, fit, True), (indoor, fit, False)]:
            spec, _ = proposal_spec(group, frames)
            self.assertEqual(("measurements" in spec["properties"]), enabled)
            self.assertEqual(("measurements" in spec["required"]), enabled)

    def test_no_extrapolation_or_unknown_camera(self):
        cams = cameras()
        fit = register(cams, points(cams))
        box = [[.2, -1.8, 10], [1.8, -1.8, 10], [1.8, -.2, 10], [.2, -.2, 10]]
        obs = [dict(index=c["index"], corners=[xy(p, c) for p in box]) for c in cams]
        with self.assertRaisesRegex(ValueError, "未配准"):
            metric_box(fit, [*obs, dict(obs[0], index=9)])
        fit["support"].pop(2)
        with self.assertRaisesRegex(ValueError, "凸包"):
            metric_box(fit, obs)

    def test_inconsistent_and_held_out_controls(self):
        cams = cameras()
        annotations = points(cams)
        annotations[0][4]["xyz"][2] += .3
        with self.assertRaisesRegex(ValueError, "不一致"):
            register(cams, annotations)
        for a in annotations[1:]:
            a[4]["xyz"][2] += .3
        with self.assertRaisesRegex(ValueError, "独立检查"):
            register(cams, annotations)

    def test_low_parallax(self):
        cams = cameras()
        for c in cams:
            c["center"][0] *= .01
            c["projection"][0][-1] *= .01
        with self.assertRaisesRegex(ValueError, "视差不足"):
            register(cams, points(cams))
