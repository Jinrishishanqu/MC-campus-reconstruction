import unittest
from photo_agent.plane import fit, consensus
from photo_agent.tools import grade, chunks


def grid(flip=False):
    pts = []
    for i, (u, v) in enumerate([(.1, .1), (.9, .1), (.9, .9), (.1, .9), (.5, .6)]):
        pts.append(dict(id=str(i), uv=[u, v], xyz=[10*u, 20, 10-10*v], check=i == 4))
    if flip:
        pts[-1]["xyz"][2] += .27
    return pts


def corners(i, delta=0):
    return dict(index=i, corners=[[.25+delta, .5], [.45+delta, .5], [.45+delta, .8], [.25+delta, .8]])


class Tools(unittest.TestCase):
    def test_plane_crosscheck(self):
        f = fit(grid())
        self.assertTrue(f["valid"])
        self.assertEqual(consensus([f, f], [corners(0), corners(1)]), [3.5, 20, 3.5, 2, 3])
        for cases in ([corners(0)], [corners(0), corners(0)], [corners(0), corners(1, .04)],
                      [corners(0, -.2), corners(1, -.2)]):
            with self.assertRaises(ValueError):
                consensus([f, f], cases)

    def test_degenerate(self):
        self.assertFalse(fit(grid(True))["valid"])
        self.assertFalse(fit(grid()[:4])["valid"])
        pts = grid()
        for p in pts:
            p["xyz"][2] = 3
        self.assertFalse(fit(pts)["valid"])

    def test_sfm_is_not_metric(self):
        solution = dict(total=5, registered=4, three_or_more=102,
                        triangulation_angle_percentiles=[3.46, 5.76, 8.09],
                        mean_reprojection_px=.851, views=[dict(f_ratio=.9)]*4)
        data = dict(models=[solution])
        self.assertFalse(grade("hybrid", data)["usable"])
        solution["triangulation_angle_percentiles"][1] = 9.4
        self.assertTrue(grade("sfm", data)["usable"])
        self.assertFalse(grade("sfm", data)["metric"])
        solution["views"][1]["f_ratio"] = 73
        self.assertFalse(grade("sfm", data)["usable"])

    def test_large(self):
        for n in [0, 1, 8, 9, 17, 3981]:
            all_images = list(range(n))
            batches = list(chunks(all_images, 8))
            self.assertEqual(sorted({i for b in batches for i in b}), all_images)
            for a, b in zip(batches, batches[1:]):
                self.assertEqual(a[-2:], b[:2])
                self.assertTrue(3 <= len(b) <= 8)
