"""CPU-only local retrieval. Coarse RootSIFT residuals → verified SIFT homographies."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageOps

cv.setNumThreads(4)
cv.setRNGSeed(1931)
SIFT = cv.SIFT_create(nfeatures=2900, contrastThreshold=.025)
BF = cv.BFMatcher()


def feature(file, expected):
    b = Path(file).read_bytes()
    if hashlib.sha256(b).hexdigest() != expected:
        raise ValueError("reference checksum changed")
    with Image.open(io.BytesIO(b)) as raw:
        im = ImageOps.exif_transpose(raw).convert("L")
        im.thumbnail((1500, 1500), Image.Resampling.LANCZOS)
    keys, desc = SIFT.detectAndCompute(np.asarray(im), None)
    if desc is None or len(keys) < 12:
        return np.empty((0, 2), np.float32), np.empty((0, 128), np.uint8)
    return (np.float32([k.pt for k in keys]) / np.float32(im.size), desc.astype(np.uint8))


def roots(desc):
    return np.sqrt(desc.astype("f") / np.maximum(desc.sum(1, keepdims=True).astype("f"), 1.))


def encode(raw, centers):
    if not len(raw):
        return np.zeros(centers.size, np.float32)
    d = roots(raw)
    idx = np.argmax(2*d @ centers.T - np.square(centers).sum(1), axis=1)
    sums = np.zeros_like(centers)
    np.add.at(sums, idx, d-centers[idx])
    sums /= np.maximum(np.linalg.norm(sums, axis=1, keepdims=True), 1.e-6)
    return sums.ravel() / max(1.e-6, np.linalg.norm(sums))


def make(entries, root):
    pool = []
    rng = np.random.default_rng(1974)
    for i, row in enumerate(entries):
        xy, desc = feature(row["file"], row["sha"])
        np.savez(root / f"{i}.npz", xy=xy, desc=desc)
        if len(desc):
            pool.append(roots(desc[rng.choice(len(desc), min(90, len(desc)), replace=False)]))
    if not pool:
        raise ValueError("没有可用特征")
    examples = np.concatenate(pool)
    _, _, centers = cv.kmeans(examples, min(32, len(examples)//2), None,
                              (cv.TERM_CRITERIA_EPS | cv.TERM_CRITERIA_COUNT, 18, .0001),
                              1, cv.KMEANS_PP_CENTERS)
    index = []
    for i in range(len(entries)):
        with np.load(root / f"{i}.npz") as f:
            index.append(encode(f["desc"], centers))
    np.savez(root / "index.npz", centers=centers, index=np.asarray(index))
    return dict(size=len(index), words=len(centers), version=cv.__version__)


def query(rows, bank):
    with np.load(bank / "index.npz") as f:
        centers, vecs = f["centers"], f["index"]
    hits = []
    for row in rows:
        x, d = feature(row["file"], row["sha"])
        hits.append([])
        if not len(x):
            continue
        ranked = np.argsort(-(vecs @ encode(d, centers)))
        first = roots(d)
        for i in ranked[:20]:
            with np.load(bank / f"{i}.npz") as f:
                y, b = f["xy"], f["desc"]
            if len(b) < 12:
                continue
            pairs = [(a.queryIdx, a.trainIdx) for a, c in BF.knnMatch(first, roots(b), k=2)
                     if a.distance < .76*c.distance]
            if len(pairs) < 18:
                continue
            ia, ib = np.asarray(pairs).T
            u, v = x[ia], y[ib]
            matrix, mask = cv.findHomography(u, v, cv.RANSAC, .004, maxIters=1300)
            if matrix is None or mask is None:
                continue
            good = mask.ravel().astype(bool)
            n = int(good.sum())
            if n < 18:
                continue
            spread = min(cv.contourArea(cv.convexHull(q[good])) for q in (u, v))
            if spread >= .025 and n/len(pairs) >= .28:
                hits[-1].append(dict(i=int(i), inliers=n, spread=round(spread, 4),
                                     ratio=round(n/len(pairs), 3)))
    return hits


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("build", "match"))
    p.add_argument("request", type=Path)
    p.add_argument("bank", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    rows = json.loads(a.request.read_bytes())
    result = make(rows, a.bank) if a.action == "build" else query(rows, a.bank)
    a.out.write_text(json.dumps(result), encoding="utf-8")
