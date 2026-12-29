"""North-up check map and signed height residuals at the measured positions."""
from functools import lru_cache
import io
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .review import project, screen
from .scene import UP
from .store import write


@lru_cache(maxsize=24)
def _font(size, bold=False):
    try:
        return ImageFont.truetype("msyhbd.ttc" if bold else "msyh.ttc", size)
    except OSError:
        return ImageFont.load_default(size=size)


def diagnostic(scene, group, change, points, folder):
    rows = change["samples"]
    by_id = {p["id"]: p for p in points}
    # Show up to eight, prioritizing checks, then the largest residuals.
    keep = sorted(range(len(rows)), key=lambda i: (not rows[i]["check"], -rows[i]["error_m"]))[:8]
    visible = [rows[i] for i in sorted(keep)]
    xyz = np.array([by_id[r["id"]]["xyz"] for r in visible])
    center = (xyz.max(0)+xyz.min(0))*.5
    span = max(9., np.ptp(xyz[:, :2], axis=0).max()*1.49)
    pix = project(scene, group, center, span, UP, span, 422, 422)
    uv = screen(xyz, center, UP, span, 422, 422)
    canvas = Image.new("RGB", (1024, 604), "#f6f8f6")
    pen = ImageDraw.Draw(canvas)
    cn = "YaHei" in getattr(_font(22), "getname", lambda: ("",))()[0]
    ink, sub, old, new, warm = "#18313a", "#526973", "#7c8195", "#00775f", "#a94f19"

    def label(x, y, value, size=20, color=ink, bold=False, anchor="lm"):
        pen.text((x, y), str(value), fill=color, font=_font(size, bold), anchor=anchor)

    label(26, 37, "测点复核" if cn else "Survey check", 30, bold=True)
    label(998, 38, f"{len(visible)} / {len(rows)}", 20, sub, anchor="rm")
    pen.line((26, 68, 998, 68), "#cddad5", 2)
    label(26, 100, "试建网格 · 北向上" if cn else "Candidate mesh / North up", 22, bold=True)
    label(484, 100, "网格高程减测点高程  ·  厘米" if cn else "Mesh minus measured height / cm", 22, bold=True)
    canvas.paste(Image.fromarray(pix), (26, 127))
    pen.rounded_rectangle((37, 138, 76, 197), radius=6, fill="#17323a")
    label(56, 153, "N", 17, "white", True, "mm")
    pen.polygon([(56, 165), (49, 185), (56, 181), (63, 185)], fill="white")
    step_m = max(1, int(round(span*.21)))
    length = round(422*step_m/span)
    pen.rectangle((39, 495, 60+length, 537), fill="#17323a")
    label(49, 510, f"{step_m} m", 15, "white", True)
    pen.line((49, 527, 49+length, 527), fill="white", width=3)

    offsets = np.array([[r[k]-r["measured_z_m"] for k in ("old_z_m", "new_z_m")] for r in visible])*100
    scale = max(1, int(np.ceil(abs(offsets).max())))
    mid, width = 705, 109
    for x, n in ((mid-width, -scale), (mid, 0), (mid+width, scale)):
        label(x, 149, f"{n:+d}" if n else "0", 18, sub, anchor="mm")
        pen.line((x, 175, x, 534), fill="#91aaa1" if n == 0 else "#dce4e0", width=2)
    label(908, 149, "改前" if cn else "Old", 18, old, True, "rm")
    label(998, 149, "试建" if cn else "New", 18, new, True, "rm")
    gap = 356/len(visible)
    for k, (row, (u, v), (a, b)) in enumerate(zip(visible, uv, offsets)):
        x, y = round(26+u), round(127+v)
        name = row["id"] if re.fullmatch(r"[A-Za-z0-9_-]{1,6}", row["id"]) else f"#{sorted(keep)[k]+1}"
        color = warm if row["check"] else "#096892"
        pen.ellipse((x-8, y-8, x+8, y+8), fill=color, outline="white", width=3)
        right = u < 285
        pen.text((x+(13 if right else -13), y), name, fill="white", font=_font(19, True),
                 stroke_width=3, stroke_fill="#1b3036", anchor="lm" if right else "rm")
        line_y = round(178+(k+.5)*gap)
        label(484, line_y, name, 19, color, True)
        left, end = round(mid+width*a/scale), round(mid+width*b/scale)
        pen.line((left, line_y, end, line_y), fill="#b0c1b9", width=4)
        pen.ellipse((left-6, line_y-6, left+6, line_y+6), fill=old)
        pen.ellipse((end-6, line_y-6, end+6, line_y+6), fill=new, outline="white", width=1)
        label(908, line_y, f"{a:+.2f}", 18, old, anchor="rm")
        label(998, line_y, f"{b:+.2f}", 18, new, True, "rm")
    label(26, 574, "蓝色为拟合点" if cn else "Blue / fit", 18, "#096892", True)
    label(214, 574, "橙色为独立检查点" if cn else "Orange / check", 18, warm, True)
    label(484, 574, "零线表示高度吻合，平面偏差请另查表" if cn else "Zero means a height match. Check XY separately.", 17, sub)
    out = io.BytesIO()
    canvas.save(out, "PNG")
    write(folder/"survey.png", out.getvalue())
