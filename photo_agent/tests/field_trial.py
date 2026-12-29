"""Optional real, local API trial on synthetic survey marks. Never opens the production store."""
import argparse
from pathlib import Path
import re
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from photo_agent.agent import run
from photo_agent.catalog import baseline, initialize
from photo_agent.intake import ingest, groups
from photo_agent.land import apply_land
from photo_agent.maintenance import audit
from photo_agent.review import project
from photo_agent.scene import Scene, UP, normalized
from photo_agent.store import ROOT, Store, json_file
from .campus_flow import ROAD, CONTROLS, grade, survey_for, publish_demo


def rendered_grade(path, store, model):
    """Generate four synthetic views of the same piece of road. Never display the check mark."""
    scene = Scene(model)
    survey = survey_for(ROAD)
    group = dict(target=ROAD, area="road", section="求知路交叉口")
    apply_land(scene, store, store.target(ROAD), grade(), survey)
    xyz = np.array(CONTROLS[ROAD])
    center = xyz[:3].mean(0)
    width, height = 1024, 726
    meta = []
    views = (([.01, -.01, 1.], 28), ([.65, -.85, .56], 24), ([-.7, .52, .61], 21), ([.83, .47, .52], 26))
    for k, (view, span) in enumerate(views):
        img = Image.fromarray(project(scene, group, center, 30, view, span, width, height))
        direction = normalized(np.asarray(view))
        x = normalized(np.cross(UP, direction))
        y = np.cross(direction, x)
        xy = (xyz-center) @ np.stack((x, -y)).T*(width/span)+[width/2, height/2]
        draw = ImageDraw.Draw(img)
        for pt, (u, v) in zip(survey, xy):
            if pt["check"]:
                continue
            draw.ellipse((u-10, v-10, u+10, v+10), fill="#51dcfb", outline="white", width=3)
            draw.text((u+15, v-18), pt["id"], fill="white", font=ImageFont.load_default(size=25),
                      stroke_width=2, stroke_fill="#171b31")
        img.save(path/f"{k}.jpg", quality=95)
        meta.append(dict(file=f"{k}.jpg", note="校内道路交叉口，蓝点标明同一组路面高程点。"
                         "平面位置与铺装无变化，局部高程按水准点记录，单位米。"))
    json_file(path/"manifest.json", dict(defaults=dict(group, survey=survey), photos=meta))


def trial(name):
    build = ROOT/"build"
    build.mkdir(exist_ok=True)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{2,48}", name) or (build/name).exists():
        raise ValueError("请指定一个 build 内未占用的目录名")
    with tempfile.TemporaryDirectory(dir=build) as tmp, Store(Path(tmp)/"state", init=True) as store:
        initialize(store)
        source = Path(tmp)/"input"
        source.mkdir()
        rendered_grade(source, store, baseline(store))
        ingest(store, source)
        (group, rows), = groups(store)
        assert group["ready"] and len(rows) == 4
        result = run(store, provider="local", calls=6, allow_gpu=False, progress=lambda line: print(line, flush=True))
        verification = audit(store, full=True)
        assert store.get("head") == "base" and verification["ok"]
        out = publish_demo(store, name, "隔离试验　·　使用四张模型渲染图、模拟高程点和本机视觉模型。"
                           "高度差是为测试设置的，不能当作校园实测值。")
        json_file(out/"trial.json", dict(report=result, verification=verification, synthetic=True))
        print(out/"index.html", result["counts"], "candidate", result.get("candidate"), flush=True)
        if result.get("stage_error") or result["counts"].get("error"):
            raise RuntimeError("模型或验收环节未完成，请查看 trial.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("name", help="build 下新建的演示目录名")
    trial(parser.parse_args().name)
