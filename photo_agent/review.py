"""Same-camera evidence for geometry QA. Simple opaque material shading, no generative views."""
import io
import math

import numpy as np
from PIL import Image, ImageDraw

from .scene import UP, normalized
from .store import write

try:
    from numba import njit
except ImportError:
    njit = None


def raster(points, colors, image):
    """Barycentric orthographic depth buffer."""
    height, width = image.shape[:2]
    depth = np.full((height, width), -1.e15)
    for i in range(len(points)):
        a, b, c = points[i]
        x0 = max(0, math.floor(min(a[0], b[0], c[0])))
        x1 = min(width-1, math.ceil(max(a[0], b[0], c[0])))
        y0 = max(0, math.floor(min(a[1], b[1], c[1])))
        y1 = min(height-1, math.ceil(max(a[1], b[1], c[1])))
        u, v = b-a, c-a
        d = u[0]*v[1]-u[1]*v[0]
        if abs(d) < .001:
            continue
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                s = ((x-a[0])*v[1]-(y-a[1])*v[0])/d
                t = ((y-a[1])*u[0]-(x-a[0])*u[1])/d
                if s >= -1.e-6 and t >= -1.e-6 and s+t <= 1.000001:
                    z = a[2] + u[2]*s + v[2]*t
                    if z > depth[y, x]:
                        depth[y, x] = z
                        image[y, x] = colors[i]


fast_raster = njit(cache=True)(raster) if njit else None


def camera_axes(direction):
    forward = normalized(np.asarray(direction))
    horizontal = np.cross(UP, forward)
    right = normalized(horizontal) if np.linalg.norm(horizontal) > 1.e-9 else np.array([1., 0., 0.])
    return np.stack([right, -np.cross(forward, right), forward]).T


def screen(xyz, center, direction, span, width, height):
    return (xyz-center) @ camera_axes(direction)[:, :2]*(width/span)+[width/2, height/2]


def horizontal_plane(uv, center, direction, span, width, height):
    # Invert exactly the same view at the plane passing through center.
    return center[:2]+((uv-[width/2, height/2])*(span/width)) @ np.linalg.inv(camera_axes(direction)[:2, :2])


def project(scene, group, center, radius, direction, span, width=640, height=440):
    axes = camera_axes(direction)
    rect = np.stack((center[:2]-radius, center[:2]+radius))
    triangles, colors = [], []
    ground = group["area"] in ("terrain", "road")
    indoor = group["area"] == "interior"
    roles = {"land", "ground", "building", "pitch", "underpass", "detail"} if ground else (
        {"inside"} if indoor else {"building", "inside", "fenestration", "fitting", "attachment"})
    for e, name, t in scene.crop(rect, roles):
        if not ground and e.get("parent_osm", e.get("osm")) != group["target"]:
            continue
        if indoor and str(e.get("storey")) != group["section"]:
            continue
        if indoor:
            t = t[t[:, :, 2].min(axis=1) <= center[2]+1.1]
        if not len(t):
            continue
        p = (t-center) @ axes
        # Slice off walls in front of an interior detail and high scenery beyond a patch.
        limit = span*.37 if indoor else 1.2*span
        p = p[p[:, :, 2].mean(axis=1) < limit]
        if not len(p):
            continue
        a, b, c = np.moveaxis(p, 1, 0)
        n = np.cross(b-a, c-a)
        n /= np.maximum(1.e-8, np.linalg.norm(n, axis=1, keepdims=True))
        shade = .58+.39*abs(n @ np.array([.38, .78, -.49]))
        mat = scene.model.materials[scene.mats[name]]
        factors = mat.get("pbrMetallicRoughness", {})
        albedo = np.asarray(factors.get("baseColorFactor", [.65]*3)[:3])
        if "baseColorTexture" in factors:
            fallback = {"road": [.21, .22, .23], "lawn": [.28, .42, .15], "path": [.48, .44, .38],
                        "paver": [.43, .42, .37], "water": [.16, .31, .37]}
            albedo = albedo * fallback.get(name, [.75, .72, .67])
        rgb = np.clip(np.maximum(albedo, .01)**.4545 * 255, 12, 249)
        colors.append(shade[:, None]*rgb)
        p[:, :, :2] = p[:, :, :2]*(width/span) + [width/2, height/2]
        triangles.append(p)
    out = np.full((height, width, 3), [216, 224, 227], dtype=np.uint8)
    if triangles:
        t, c = np.concatenate(triangles), np.concatenate(colors).astype(np.uint8)
        if fast_raster:
            fast_raster(t, c, out)
        else:
            # Lower-precision fallback on a minimal installation.
            img = Image.fromarray(out)
            draw = ImageDraw.Draw(img)
            for i in np.argsort(t[:, :, 2].mean(axis=1)):
                draw.polygon([tuple(p) for p in t[i, :, :2]], fill=tuple(c[i]))
            out = np.asarray(img)
    return out


def compare(before, after, group, change, folder):
    center, b = np.array(change["center"]), np.array(change["bounds"])
    extent = np.linalg.norm(b[1]-b[0])
    ground = group["area"] in ("terrain", "road")
    indoor = group["area"] == "interior"
    axis = np.array(change.get("axis", [1., 0., 0.]))
    front = np.cross(axis, UP)
    views = ([UP, np.array([.65, -1., .65])] if ground else
             [front+.45*axis+UP*.58, front*.08+UP] if indoor else
             [front+UP*.08, front+axis*.9+UP*.5])
    span = max(4., extent*1.65)
    if ground:
        span = max(8., np.ptp(b[:, :2], axis=0).max()*1.36)
    pair = []
    for key, scene in (("before", before), ("after", after)):
        panels = [project(scene, group, center, span*.88, view, span) for view in views]
        a = np.concatenate(panels, axis=0)
        pair.append(a)
        buf = io.BytesIO()
        Image.fromarray(a).save(buf, "PNG")
        write(folder / (key + ".png"), buf.getvalue())
    diff = np.abs(pair[1].astype(float)-pair[0]).max(2)
    mask = diff > 2
    if not ground and mask.sum() < 12:
        raise ValueError("两个检查视角都没有可辨认的几何变化")
    delta = np.repeat(pair[0].mean(2)[:, :, None], 3, axis=2)*.65
    delta[mask] = [228, 114, 51]
    if "field" in change:
        # Color and arrows show sub-pixel changes invisible in unlit material colors.
        from .land import field
        yy, xx = np.mgrid[0:440:4, 0:640:4]
        xy = horizontal_plane(np.stack((xx+1.5, yy+1.5), axis=-1), center, views[0], span, 640, 440)
        displacement = field(xy.reshape(-1, 2), change["field"]).reshape(*xx.shape, 3)
        dz = displacement[:, :, 2]
        strength = np.clip(abs(dz)/.20, 0, .9)
        hue = np.where((dz > 0)[:, :, None], [249, 136, 52], [47, 169, 241])
        over = delta[:440:4, ::4]*(1-strength[:, :, None]) + hue*strength[:, :, None]
        delta[:440] = np.repeat(np.repeat(over, 4, axis=0), 4, axis=1)
        img = Image.fromarray(delta.astype("u1"))
        draw = ImageDraw.Draw(img)
        for y, x in zip(*np.nonzero(np.linalg.norm(displacement[::5, ::5, :2], axis=2) > .02)):
            dx, dy = displacement[y*5, x*5, :2] @ camera_axes(views[0])[:2, :2]
            u, v = x*20+1.5, y*20+1.5
            draw.line((u, v, u+dx*30, v+dy*30), fill=(255, 218, 83), width=2)
        delta = np.asarray(img)
    buf = io.BytesIO()
    Image.fromarray(delta.astype("u1")).save(buf, "PNG")
    write(folder / "delta.png", buf.getvalue())
    return dict(changed_pixels=int(mask.sum()), width_m=round(float(span), 2),
                projection="orthographic", shading="简化材质，未模拟透明和光照")
