"""Conforming local edge splits, including both triangles at every marked edge."""
import numpy as np
from .scene import normalized


def split(v, ids, normals, uv, rect, spacing=2.4):
    original = len(v)
    ids = ids.astype(np.int64)
    for _ in range(9):
        tri = v[ids, :2]
        ends = np.roll(tri, -1, axis=1)
        overlap = (np.minimum(tri, ends) <= rect[1]).all(2) & (np.maximum(tri, ends) >= rect[0]).all(2)
        flags = overlap & ((np.square(ends-tri).sum(axis=2)) > spacing**2)
        if not flags.any():
            break
        pairs = np.stack([ids[flags], np.roll(ids, -1, axis=1)[flags]], axis=1)
        unique, reverse = np.unique(np.sort(pairs, axis=1), axis=0, return_inverse=True)
        addition = len(v) + len(unique) - original
        if addition > 25000:
            raise ValueError("局部网格过大，缩小地形控制范围")
        mids = np.full_like(ids, -1)
        mids[flags] = np.ravel(reverse)+len(v)
        v = np.concatenate((v, v[unique].mean(axis=1)))
        if uv is not None:
            uv = np.concatenate((uv, uv[unique].mean(axis=1)))
        avg = normals[unique].sum(axis=1)
        bad = np.linalg.norm(avg, axis=1) < 1.e-6
        avg[bad] = normals[unique[bad, 0]]
        normals = np.concatenate((normals, normalized(avg)))
        result = [ids[~flags.any(axis=1)]]
        for t, m in zip(ids[flags.any(1)], mids[flags.any(1)]):
            count = np.count_nonzero(m >= 0)
            if count == 1:
                order = -int(np.argmax(m >= 0))
                a, b, c = np.roll(t, order)
                ab = m[-order]
                result.append([(a, ab, c), (ab, b, c)])
            elif count == 2:
                order = -int((np.argmin(m)+1) % 3)
                a, b, c = np.roll(t, order)
                ab, bc, _ = np.roll(m, order)
                result.append([(a, ab, c), (ab, bc, c), (ab, b, bc)])
            else:
                a, b, c = t
                ab, bc, ca = m
                result.append([(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)])
        ids = np.concatenate(result)
    return v, (ids, normals, uv)
