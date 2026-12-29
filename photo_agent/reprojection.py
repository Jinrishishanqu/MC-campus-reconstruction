"""Project the built rectangular aperture back to calibrated, EXIF-corrected evidence."""
import io
import json
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

from .plane import fit, measure, transform
from .scene import UP


def rectangle(center, axis, width, height):
    """Corners in ENU, on the actual reveal or wall plane in the output model."""
    return np.asarray([center+axis*x*width*.5+UP*y*height*.5
                       for x, y in ((-1, 1), (1, 1), (1, -1), (-1, -1))]).tolist()


def project(frame, xyz):
    xyz = np.asarray(xyz, float)
    if "projection" in frame:
        p = np.column_stack((xyz, np.ones(4))) @ np.asarray(frame["projection"]).T
        if np.any(p[:, 2] <= 0):
            raise ValueError("构件落在相机后方")
        uv = p[:, :2]/p[:, 2:]
    else:
        if not frame.get("valid"):
            raise ValueError("立面检查视图未标定")
        tangent = np.asarray(frame["axis"])
        xy = xyz[:, :2]-frame["origin"]
        if np.max(abs(xy @ [-tangent[1], tangent[0]])) > .25:
            raise ValueError("窗洞或面板不在量测立面上")
        uv = transform(np.linalg.inv(frame["homography"]), np.column_stack((xy @ tangent, xyz[:, 2])))
    if not (np.isfinite(uv).all() and (uv >= 0).all() and (uv <= 1).all()):
        raise ValueError("构件超出照片范围")
    if (uv[0, 0]+uv[3, 0]) > (uv[1, 0]+uv[2, 0]):
        uv = uv[[1, 0, 3, 2]]
    return uv


def _edges(gray, xy):
    """Score gradients normal to each side, discounting texture outside the border."""
    dy, dx = np.gradient(gaussian_filter(gray, .9))
    end = np.roll(xy, -1, axis=0)
    length = np.linalg.norm(end-xy, axis=1)
    if length.min() < 22:
        raise ValueError("投影在照片中过小，需近景")
    normal = (end-xy)[:, [1, 0]]*[-1, 1]/length[:, None]
    samples = xy[:, None, :]+(end-xy)[:, None, :]*np.linspace(.08, .92, 44)[None, :, None]
    tolerance = float(np.clip(length.min()*.027, 2, 8))
    offsets = np.linspace(-2.5*tolerance, 2.5*tolerance, 41)
    pts = samples[:, :, None, :]+normal[:, None, None, :]*offsets[None, None, :, None]
    coords = pts.transpose(3, 0, 1, 2)[::-1]
    gradients = np.stack([map_coordinates(channel, coords, order=1, mode="nearest")
                          for channel in (dx, dy)], axis=-1)
    contrast = np.abs(np.einsum("ijkl,il->ijk", gradients, normal))
    # A single strong horizontal edge cannot validate a box of arbitrary width.
    peak = contrast[:, :, np.abs(offsets) <= tolerance].max(2)
    background = np.median(contrast[:, :, np.abs(offsets) > tolerance*1.4], axis=2)
    edge_fraction = (peak > np.maximum(6., 2.6*background+2)).mean(1)
    continuous = (contrast[:, :, np.abs(offsets) <= tolerance] >
                  np.maximum(6., 2.6*background+2)[:, :, None]).mean(1).max(1)
    return np.minimum(edge_fraction, continuous+.12), length.min()


def inspect_view(quad, frame, data, observed=None):
    predicted = project(frame, quad)
    if "homography" in frame:
        measure(frame, predicted)
    with Image.open(io.BytesIO(data)) as image:
        gray = image.convert("L")
        gray.thumbnail((1440, 1440), Image.Resampling.LANCZOS)
        dims = np.array(gray.size)
        raster = np.asarray(gray, np.float32)
    border, minimum = _edges(raster, predicted*dims)
    result = dict(uv=predicted.round(6).tolist(), resolution=dims.tolist(),
                  sides=border.round(3).tolist(), short_px=round(float(minimum), 2),
                  strong=bool(np.sum(border >= .55) >= 3 and np.mean(border) >= .6))
    if observed is not None:
        delta = np.linalg.norm((np.asarray(observed)-predicted)*dims, axis=1)
        if not np.isfinite(delta).all() or max(delta) > max(4., .07*minimum):
            raise ValueError("构件投回照片后与标注四角不一致")
        result.update(max_px=round(float(max(delta)), 3), observed=observed)
    return result


def verify(quad, frames, observations, images, held=None):
    """A holdout may corroborate a fit, but its pixels and labels never enter proposal generation."""
    lookup = ({c["index"]: c for c in frames["cameras"]} if isinstance(frames, dict) else
              dict(enumerate(frames)))
    checked = []
    for obs in observations:
        i = obs["index"]
        if i not in lookup or not 0 <= i < len(images):
            raise ValueError("投影缺相机或图像")
        score = inspect_view(quad, lookup[i], images[i][1], obs["corners"])
        checked.append(dict(index=i, holdout=False, **score))
    if len({s["index"] for s in checked if sum(v >= .42 for v in s["sides"]) >= 3}) < 2:
        raise ValueError("照片边缘不足以核实构件的实际位置和宽高")
    strong = all(s["strong"] for s in checked)
    extra = None
    reason = ""
    if held is not None:
        row, jpeg = held
        control = fit(json.loads(row["meta"]).get("anchors", []))
        if control["valid"]:
            try:
                extra = inspect_view(quad, control, jpeg)
            except (ValueError, np.linalg.LinAlgError) as exc:
                reason = str(exc)
            if extra is not None:
                checked.append(dict(index=len(images), holdout=True, **extra))
                if sum(v >= .42 for v in extra["sides"]) < 2:
                    raise ValueError("留出图的投影缺少对应边缘，请核对是否有遮挡或年代冲突")
        else:
            reason = "留出图无可独立校核的同平面控制点"
    ready = bool(extra and extra["strong"] and strong)
    return dict(views=checked, independent=ready, note=reason)
