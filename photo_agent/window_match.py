"""Measure a known rectangular opening on calibrated elevations, without predicting pixel corners by text."""
import io
import json

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates

from .openings import available, FRAME, TOP, SILL, TYPES
from .plane import measure, transform, consensus
from .reprojection import project, rectangle
from .scene import UP, normalized
from model import enu

# Normalized by existing opening size; nominal jambs are at +/- 0.5.
GRID = np.linspace(-.68, .68, 205)


def _side(image, sign):
    """Find a dominant, coherent contrast step, not a repeated stripe."""
    core = abs(GRID) < .33
    grad = np.gradient(image[core], axis=1)
    score = abs(np.median(grad, axis=0))
    select = np.flatnonzero((sign*GRID > .395) & (sign*GRID < .61))
    i = select[np.argmax(score[select])]
    peak = score[i]
    if peak < 5 or np.mean(abs(grad[:, i]) > 4) < .62:
        raise ValueError("缺少连续的窗边")
    others = select[abs(select-i) > 5]
    if score[others].max() > .85*peak:
        raise ValueError("附近存在同样强的复线")
    # Refine the detected boundary in the rectified coordinate system.
    weights = score[i-2:i+3]
    return float(np.average(GRID[i-2:i+3], weights=weights))


def _lattice(frame, center, axis, width, height):
    # Use the same wall area for the measurement and the model's contact sheet.
    ux = np.asarray(frame["axis"])
    base = (center[:2]-frame["origin"]) @ ux
    x, y = np.meshgrid(base+GRID*width*(axis[:2] @ ux), center[2]-GRID*height)
    uv = transform(np.linalg.inv(frame["homography"]), np.column_stack((x.ravel(), y.ravel())))
    if not np.isfinite(uv).all() or ((uv < 0) | (uv > 1)).any():
        raise ValueError("窗边证据超出照片")
    return uv


def _sample(channel, uv):
    size = np.asarray(channel.shape[::-1])
    return map_coordinates(channel, (uv*(size-1)).T[::-1], order=1,
                           output=np.float32).reshape(len(GRID), len(GRID))


def _stripe(image, at, tolerance, max_width):
    """A crossbar must have two opposite edges at the expected spacing."""
    profile = np.median(np.gradient(image[abs(GRID) < .32], axis=1), axis=0)
    candidates = np.flatnonzero(abs(GRID-at) < tolerance)
    a = candidates[np.argmin(profile[candidates])]
    b = candidates[np.argmax(profile[candidates])]
    if (profile[a] < -4 and profile[b] > 4 and
            .012 <= abs(GRID[a]-GRID[b]) <= max_width):
        return (GRID[a]+GRID[b])*.5


def _boundary(smooth, left, right, top, bay):
    # In the linked prototypes the top crossbar is at a known distance from the
    # lintel. Use it only with a corroborating mullion, never fit arbitrary trim.
    if not bay:
        return "wall"
    center = (left+right)*.5
    step = (right-left)/6
    bars = [center] if bay == "plain" else [center-step, center+step]
    mullions = [_stripe(smooth, p, .036, .034) for p in bars]
    gap = .4715/(TOP-SILL)
    rail = _stripe(smooth.T, top+gap-FRAME/(TOP-SILL)/2, .06, .05)
    if rail is None and all(v is None for v in mullions):
        return "wall"
    if rail is not None and all(v is not None for v in mullions):
        if abs((rail-top)-gap) < .014:
            return "wall"
        if abs((rail-top)-gap+FRAME/(TOP-SILL)) < .014:
            return "glass"
    raise ValueError("窗格线与现有窗框不符，无法分辨玻璃净开口和墙体洞口")


def detect(gray, frame, center, axis, width, height, bay=None):
    if not frame.get("valid") or abs(frame["axis"] @ axis[:2]) < .99:
        raise ValueError("立面方向不一致")
    box = rectangle(center, axis, width, height)
    predicted = project(frame, box)
    size = np.array(gray.shape[::-1])
    if np.min(np.linalg.norm((predicted-np.roll(predicted, 1, axis=0))*size, axis=1)) < 48:
        raise ValueError("可见像素不足")
    uv = _lattice(frame, center, axis, width, height)
    smooth = gaussian_filter(_sample(gray, uv), sigma=1.15)
    left, right = (_side(smooth, sign) for sign in (-1, 1))
    top, bottom = (_side(smooth.T, sign) for sign in (-1, 1))
    if abs(left+right) > .055 or abs(top+bottom) > .055:
        raise ValueError("照片中的窗洞中心与原型不吻合")
    if not .82 <= right-left <= 1.18 or not .82 <= bottom-top <= 1.18:
        raise ValueError("疑似楼层或构件不匹配")
    points = np.array([center+axis*u*width-[0, 0, v*height] for u, v in
                       ((left, top), (right, top), (right, bottom), (left, bottom))])
    corners = project(frame, points)
    dims = measure(frame, corners)
    return corners.round(7).tolist(), dims, _boundary(smooth, left, right, top, bay)


def candidates(scene, target, frames, images):
    """Only propose drift supported by two separately surveyed views of the same bay."""
    indices = [i for i, f in enumerate(frames) if f.get("valid")]
    if len(indices) < 2:
        return []
    base = json.loads(target["details"])["parts"][0]["base_m"]
    grays, results = {}, []
    for i in scene.main:
        e = scene.model.nodes[i]["extras"]
        if e.get("parent_osm") != target["id"] or e.get("bay_type") not in TYPES:
            continue
        bay = available(scene, i, base)
        if not bay:
            continue
        axis = normalized(enu(scene.model.linear[i][:, 0]))
        w, h = bay["width"], bay["height"]
        trim = 2*FRAME*np.asarray(scene.model.nodes[i]["scale"][:2])
        for up in bay["up"]:
            center = np.array([*enu(scene.model.offset[i])[:2], base+up+h*.5])
            obs, sizes, boundaries = [], [], set()
            for k in indices:
                f = frames[k]
                lo, hi = f["span"]
                if not (lo[1] <= center[2] <= hi[1]):
                    continue
                dist = center[:2]-f["origin"]
                if not lo[0] <= dist @ f["axis"] <= hi[0]:
                    continue
                if k not in grays:
                    with Image.open(io.BytesIO(images[k][1])) as source:
                        grays[k] = np.asarray(source.convert("L"), dtype=np.uint8)
                try:
                    corners, dims, boundary = detect(grays[k], f, center, axis, w, h, e["bay_type"])
                except (ValueError, np.linalg.LinAlgError):
                    continue
                sizes.append(dims[-2:])
                boundaries.add(boundary)
                obs.append(dict(index=k, corners=corners))
            if len(obs) < 2 or len(boundaries) != 1 or np.max(np.ptp(sizes, axis=0)) > .065:
                continue
            try:
                combined = consensus(frames, obs)
            except ValueError:
                continue
            boundary = boundaries.pop()
            measured, nominal = np.array(combined[3:]), np.array([w, h])
            # If the unchanged inner frame explains the measurement, don't shrink
            # the masonry. A bare bright border alone cannot identify the glass.
            if np.max(abs(measured-(nominal-trim))/nominal) < .04:
                continue
            offset = trim if boundary == "glass" else np.zeros(2)
            factors = (measured+offset)/nominal
            if (max(abs(factors-1)) < .055 or min(factors) < .82 or max(factors) > 1.18 or
                    np.linalg.norm(center-combined[:3]) > .12):
                continue
            proposal = dict(kind="resize", face=int(i), up=up, along=0., inset=0., width=round(float(factors[0]), 5),
                            height=round(float(factors[1]), 5), depth=0., copies=1, pitch=0., material="metal",
                            measurements=obs)
            result = dict(node=int(i), up=up, original_m=[w, h], observed_m=combined[3:],
                          glass_m=(nominal-trim).round(3).tolist(),
                          boundary=boundary, frame_allowance_m=offset.round(5).tolist(),
                          views=[o["index"] for o in obs], spread_m=round(float(np.max(np.ptp(sizes, axis=0))), 4))
            results.append((result, proposal))
    return sorted(results, key=lambda r: (-len(r[0]["views"]), r[0]["spread_m"]))[:4]


def contact(scene, group, target, frames, images, option):
    """Original bay and up to three adjoining areas in the same metric frame."""
    from .review import project as render
    result, operation = option
    i = result["node"]
    w, h = result["original_m"]
    base = json.loads(target["details"])["parts"][0]["base_m"]
    center = np.array([*enu(scene.model.offset[i])[:2], base+result["up"]+h*.5])
    axis = normalized(enu(scene.model.linear[i][:, 0]))
    front = np.cross(axis, UP)
    width, height = np.rint(260*np.array([w, h])/max(w, h)).astype(int)
    block = (int(width), int(height))
    sheet = Image.new("RGB", (2*(width+4), 2*(height+24)), "#26303b")
    draw = ImageDraw.Draw(sheet)
    current = render(scene, group, center, max(w, h)*1.36, front, w*1.36, *block)
    sheet.paste(Image.fromarray(current), (2, 21))
    draw.text((6, 3), "MODEL", fill="white")
    for slot, observation in enumerate(operation["measurements"][:3], 1):
        k = observation["index"]
        uv = _lattice(frames[k], center, axis, w, h)
        with Image.open(io.BytesIO(images[k][1])) as source:
            channels = np.asarray(source.convert("RGB")).transpose(2, 0, 1)
        pixels = np.stack([_sample(c, uv) for c in channels], axis=2)
        patch = Image.fromarray(pixels.astype("u1")).resize(block, Image.Resampling.LANCZOS)
        x, y = (slot % 2)*(width+4), (slot // 2)*(height+24)
        sheet.paste(patch, (x+2, y+21))
        draw.text((x+6, y+3), f"IMG {k}", fill="white")
        # Short, double-stroked corners stay legible after VLM downsampling.
        # Preserve the middle of each edge and supply the unmarked originals too.
        frame = frames[k]
        q = transform(frame["homography"], observation["corners"])
        gx = (q[:, 0]-(center[:2]-frame["origin"]) @ frame["axis"])/(axis[:2] @ frame["axis"])
        gy = center[2]-q[:, 1]
        reach = max(10, round(.105*min(width, height)))
        for u, sx in ((gx.min(), 1), (gx.max(), -1)):
            for v, sy in ((gy.min(), 1), (gy.max(), -1)):
                px = x+2+round((.5+u/(1.36*w))*(width-1))
                py = y+21+round((.5+v/(1.36*h))*(height-1))
                bracket = [(px+sx*reach, py), (px, py), (px, py+sy*reach)]
                draw.line(bracket, fill="#163a46", width=7, joint="curve")
                draw.line(bracket, fill="#23ffff", width=4, joint="curve")
    out = io.BytesIO()
    sheet.save(out, "PNG")
    return out.getvalue()


def check_alternate(options, operation, change):
    """A freeform, calibrated proposal must not bypass a conflicting measurement."""
    for info, _ in options:
        if info["node"] != operation["face"] or abs(operation["up"]-info["up"]) > .12:
            continue
        if info["boundary"] != "wall" or not operation["measurements"]:
            raise ValueError("该窗有量测线索，需通过局部对照确认边界")
        if max(abs(np.asarray(change["size"])-info["observed_m"])) > .065:
            raise ValueError("角点量测与程序识别的窗洞尺寸冲突")


def selected(options, frames, index, evidence, boundary):
    """Bind the decision to the supplied IDs. No coordinates come from the VLM."""
    if type(index) is not int or not 0 <= index < len(options):
        raise ValueError("未列出的窗洞编号")
    info, op = options[index]
    if boundary != info["boundary"]:
        raise ValueError("未能独立确认玻璃净开口或墙体洞口")
    if not set(evidence).issubset(info["views"][:3]) or len(evidence) != len(set(evidence)):
        raise ValueError("引用了重复或未展示该窗洞的照片")
    obs = [m for m in op["measurements"] if m["index"] in evidence]
    # Re-estimate using just the confirmed views. Another view must not drive the edit.
    combined = consensus(frames, obs)
    factors = (np.asarray(combined[3:])+info["frame_allowance_m"])/info["original_m"]
    if max(abs(factors-1)) < .055 or min(factors) < .82 or max(factors) > 1.18:
        raise ValueError("所选照片不足以支持尺寸变化")
    return dict(op, measurements=obs, width=round(float(factors[0]), 5), height=round(float(factors[1]), 5))
