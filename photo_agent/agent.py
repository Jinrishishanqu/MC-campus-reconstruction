"""Finite, evidence-driven plan → tool → construct → inspect loop for one submitted batch."""
from __future__ import annotations

from collections import Counter
import io
import json
from pathlib import Path
import uuid

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import shapely as sh

from . import building, land, versions
from .api import Client, Budget, APIError, obj, enum, array, INT, STR, NUM, BOOL, validate
from .catalog import Index
from .intake import groups, assign, checked_jpeg
from .review import compare, project, screen
from .store import digest, dump, now, json_file, write
from .tools import chunks, run_tool, LIMITS, describe

VERSION = 11
IDENTIFY = obj(label=STR, campus=enum("XX", "YL", "LN", "unknown"),
               area=enum("exterior", "interior", "road", "terrain", "unknown"),
               readable=STR, confidence=NUM, reason=STR)
REVIEW = obj(verdict=enum("accept", "reject", "hold"), confidence=NUM, issues=array(STR),
             evidence=array(INT), reason=STR)
ACTIONS = {
    "match": "特征重叠和匹配覆盖率",
    "depth": "预测相对深度和内参，不给米制尺度",
    "sfm": "CPU 稀疏三维配准，不能直接落到校园",
    "hybrid": "相对深度内参约束的稀疏重建",
    "plane": "利用已知立面控制点恢复米制平面及边缘位置"
}


def schema(group):
    if group["area"] in ("road", "terrain"):
        return land.operation_schema(group["area"] == "road")
    return building.operation_schema(group["area"] == "interior")


def _evidence(decision, total, minimum=2):
    ids = decision["evidence"]
    if len(ids) < minimum or len(ids) != len(set(ids)) or any(not 0 <= i < total for i in ids):
        raise ValueError("回答未引用足够且有效的独立证据编号")
    if not 0 <= decision["confidence"] <= 1 or not decision["reason"].strip():
        raise ValueError("缺少可信度或依据")
    return ids


def pictures(store, rows, api):
    out = []
    for i, r in enumerate(rows):
        current = store.photo(r["hash"])
        if (current["state"] not in ("ready", "unassigned") or
                (api.external and not current["consent"]) or current["target"] != r["target"]):
            raise ValueError("照片状态、归属或授权已变化")
        out.append((f"实拍 {i}", checked_jpeg(store, current)))
    return out


def identify(store, api, row, index, matches=()):
    hints = json.loads(row["hints"])[:10]
    suggestions = [dict(name=a["name"], campus=a["campus"], inliers=a["inliers"],
                        coverage=a["spread"]) for a in matches]
    prompt = ("只识别地点。列出画面实际可读的楼名文字 readable 及不带校区前缀的建筑名称 label。"
              "不可读时 readable 留空，只有至少两个参考图的几何匹配能支持相同楼，才可根据几何提示填写 label。"
              "校区 XX 潇湘、YL 岳麓山、LN 麓南。不确定选 unknown。"
              "不要把站位当对象。confidence 在 0 到 1。附近对象 " +
              dump([{"name": h["name"], "campus": h["campus"]} for h in hints]) +
              " 已核对参考照片的几何匹配 " + dump(suggestions))
    a = api.ask("identify", IDENTIFY, prompt, pictures(store, [row], api), tokens=420)
    campus = a["campus"] if a["campus"] != "unknown" else ""
    keys = index.match(a["label"], campus) if len(a["label"]) >= 3 else []
    # Never place a road or terrain patch from a visual guess. For buildings, require
    # location corroboration or a matching second, labeled reference image.
    decision = dict(photo=row["hash"], suggestion=a, assigned=False, matches=matches)
    if (len(keys) == 1 and .91 <= a["confidence"] <= 1 and a["area"] in ("exterior", "interior")
            and index.by_id[keys[0]]["kind"] == "building"):
        key = keys[0]
        strong = [r for r in matches if not r["same"] and r["inliers"] >= 35 and r["spread"] >= .05]
        if any(m["target"] != key for m in strong):
            return decision
        text = a["label"] in a["readable"]
        nearby = any(h["id"] == key for h in hints)
        if not text and len(strong) < 2:
            return decision
        if hints and not nearby:
            return decision
        located = nearby or bool(strong)
        refs = store.db.execute("""SELECT * FROM photos WHERE target=? AND state='ready' AND source IN
            ('manual','manifest','filename') AND area=? ORDER BY rowid DESC LIMIT 5""", (key, a["area"])).fetchall()
        if not located and refs and describe()["python"]:
            job = run_tool(store, "match", [row, *refs])
            decision["job"] = job["id"]
            located = any(0 in p["pair"] and p["overlap"] and p["inliers"] >= 35 for p in job["data"]["pairs"])
        if located:
            assign(store, row["hash"], key, a["area"], row["section"], source="vision")
            decision.update(assigned=True, target=key)
    return decision


# Limit the model-facing portion of third-party field sheets to spatial observations.
# Free text still requires review before a user enables any remote model.
FIELD_KEYS = set("""表 建筑类型 分翼号 地上层数 地下层数 正面朝向 屋顶形式 地坪相对高差 标准层范围 立面方向
适用楼层 从外面看起端 窗洞组数 可重复节奏 出入口在第几跨 柱廊雨棚 主墙材料与颜色 窗框或玻璃 特征与例外 参照长度及单位
楼层 房间用途 从楼梯出来的左右与门序 相邻空间 门的朝向 窗的方向 代表性陈设与行列数 与标准层或模板的差异
连接方式 方向及转折 路宽或台阶数 相对高差 是否上下分层 覆盖楼层 沿途地标""".split())


def evidence_context(rows):
    out = []
    for i, r in enumerate(rows):
        m = json.loads(r["meta"])
        # Do not transmit file names, GPS, authors or raw EXIF.
        observations = [{k: v for k, v in row.items() if k in FIELD_KEYS} for row in m.get("observations", [])
                        if isinstance(row, dict)]
        out.append(dict(index=i, source=r["source"], note=m.get("note", "")[:350],
                        observations=dump(observations)[:450],
                        anchors=len(m.get("anchors", [])), survey=len(m.get("survey", []))))
    return out


def tool_summary(result):
    data = result["data"]
    name = result["tool"]
    if name == "plane":
        return [{k: v for k, v in frame.items() if k not in ("homography", "support")} for frame in data["frames"]]
    if name == "match":
        return dict(result["qc"], pairs=data["pairs"][:14])
    if name == "depth":
        return dict(result["qc"], depth=data["relative_depth_p10_50_90"], focal=data["scenes"][0]["focal_ratios"])
    return dict(result["qc"], models=[{k: v for k, v in model.items() if k not in ("views", "cameras")}
                                      for model in data["models"]])


def plan(store, api, group, rows, images, context, allow_gpu, initial=None):
    tools = dict(initial or {})
    terminal = ["hold", "unchanged", "model"]
    guide = ""
    if context.get("survey_summary"):
        guide = ("地形或道路已提供局部米制测点，并有单独保留的检查点。照片用于识别地表和连接关系。"
                 "若测点与目标明确对应且有差异，选择 model 核实当前网格和改动范围，不要从像素推测高差。")
    if context.get("openings"):
        terminal.append("inspect_opening")
        guide = ("openings 是标定图中疑似变化的既有窗洞，可能误测窗框或阴影。"
                 "选择 inspect_opening 进一步对照同尺度局部图。其他构件使用 model。")
    possible = []
    env = describe()
    for name, (lo, hi, _) in LIMITS.items():
        if not lo <= len(rows) <= hi:
            continue
        if name == "plane":
            if sum(len(json.loads(r["meta"]).get("anchors", [])) >= 5 for r in rows) >= 2:
                possible.append(name)
        elif env["python"] and (name not in ("hybrid", "depth") or env["depth"] and allow_gpu):
            possible.append(name)
    for _ in range(3):
        available = [n for n in possible if n not in tools] if len(tools) < 2 else []
        rule = obj(action=enum(*terminal, *available), reason=STR, needed=STR)
        prompt = ("你负责实拍批次的工具调度。选择一个 action，理由简洁。"
                  "hold 表示定位不明、遮挡、重复、年代冲突或资料不足，needed 写补拍建议。"
                  "unchanged 仅用于同一信息的重复记录。此阶段未展示模型，禁止断言模型已经准确。"
                  "model 表示下一步对照当前模型，核实能否提出局部几何候选，不代表允许修改。"
                  "若有明确立面控制点优先 plane。能多视配准时选合适的工具，不能用相对深度做绝对尺寸。"
                  "未开放的工具不得请求。工具可重建失败，禁止用失败结果推断纵深。" + guide +
                  "\n可用工具 " + dump({a: ACTIONS[a] for a in available}) +
                  "\n场景与实拍 " + dump(context) + "\n已有工具结果 " + dump({k: tool_summary(v) for k, v in tools.items()}))
        action = api.ask("plan", rule, prompt, images, tokens=660)
        if action["action"] in terminal:
            return action, tools
        name = action["action"]
        api.notify("  运行工具 " + name + "　" + ACTIONS[name])
        tools[name] = run_tool(store, name, rows, refresh=api.refresh)
    raise ValueError("工具次数超限")


def model_context(scene, target, group, controls):
    area, section = group["area"], group["section"]
    if area in ("terrain", "road"):
        if not controls:
            raise ValueError("缺实测点")
        geom = sh.from_wkb(target["shape"])
        xyz = np.asarray([a["xyz"] for a in controls])
        center = xyz.mean(0)
        span = max(28., float(np.ptp(xyz, axis=0).max())*2)
        view = [0., 0., 1.]
        data = dict(controls=controls, footprint=list(geom.bounds), datum=35)
    else:
        data = building.summary(target, scene, section, area)
        xy = sh.from_wkb(target["shape"]).bounds
        center = np.array([.5*(xy[0]+xy[2]), .5*(xy[1]+xy[3]), data.get("floor_z", data["base"]+.45*data["height"])])
        span = max(12, 1.45*np.hypot(xy[2]-xy[0], xy[3]-xy[1]))
        view = [.001, -.001, 1.] if area == "interior" else [*data["faces"][0]["outward"], .44]
    a = project(scene, group, center, span, view, span, 800, 550)
    img = Image.fromarray(a)
    if area in ("road", "terrain"):
        # Use the identical orthographic transform as review.project. Only the
        # fit marks are shown, even if check points were provided on every view.
        uv = screen(xyz, center, view, span, 800, 550)
        pen = ImageDraw.Draw(img)
        for i, (p, (u, v)) in enumerate(zip(controls, uv)):
            pen.ellipse((u-6, v-6, u+6, v+6), fill="#ffb131", outline="white", width=2)
            label = p["id"] if p["id"].isascii() and len(p["id"]) <= 8 else str(i+1)
            pen.text((u+9, v-11), label, font=ImageFont.load_default(size=19), fill="white",
                     stroke_width=2, stroke_fill="#1b2b3a")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return data, ("当前模型正交示意图，非实拍", buf.getvalue())


BUILD = """立面按 faces 的 face 编号选定，start 到 end 为沿墙正向。坐标为东、北、相对高度，单位米。
along 为首个构件中心离 start 的米数，inset 外墙为 0，室内为向楼内的距离。up 是下沿相对楼层地面或 base 的高度，室内只放落地构件，up 为 0。
width 沿墙，depth 垂直墙。height 仅填构件自身的竖直尺寸，up 单独填下沿距地高度。对于雨棚，height 专指含支撑的总厚度，范围 0.05 至 1.2 米。copies 为重复数，pitch 为中心距，单个填 0。材料只能用给定名称。
window 是有窗框与横档的窗格，awning 为带支撑的雨棚，rail 栏杆，column 柱，panel 面板。desk 桌，bench 长凳，shelf 架子，partition 隔墙。
resize 仅调整 windows 列表中的单个既有窗洞，face 改填 node，up 必须从该节点列出的窗台高度中选一个，width 和 height 分别为宽高倍率 0.82 至 1.18，其余尺寸与 pitch 为 0，copies 为 1。已存在窗洞禁止用 window 叠加。"""
MEASURE = """
位置量测 measurements 仅允许用于单个 window、resize 原窗洞或 panel。其他情况必须填空数组。按实拍 index 给出左上、右上、右下、左下四角的 [u,v] 数组，左上为原点，范围 0 到 1。至少两张已标定的不同实拍，且四角清晰可见。可用图号 """
LAND = """controls 是拟合点。xyz 为实测东、北、高，model_z_m 是当前网格高程，delta_z_m 为实测高程减模型高程，单位米。
独立检查点只在生成几何后验收。高差以水准点为依据，照片核实同一地表与路口连接。null 表示该位置没有对应地表。
grade 只校正高程，align 仅在另有明确的实测中心线平移依据时使用。二者 radius 是 6 到 24 米影响半径，width 为 0，points 为空数组。
walkway 仅用于已有路径附近确有新连接的步道，points 是按行走顺序排列的所有非检查点 ID，不得填写 check=true 的点。width 为有证据的路宽，radius 为 0。
不得从照片或相机高度编造控制点，不能把路面采样点偏离中心线解释为道路位移。"""


def proposal_spec(group, frames):
    operation = schema(group)
    if group["area"] in ("road", "terrain"):
        return operation, LAND
    meanings = {"along": "首个构件中心到所选立面起点的水平距离，米",
                "depth": "垂直于墙的进深，米", "up": "构件下沿离地高度，米，落地构件填 0",
                "height": "构件自身的竖向尺寸，雨棚填含支撑的厚度，米，resize 时才是倍率"}
    for k, meaning in meanings.items():
        operation["properties"][k] = dict(NUM, description=meaning)
    calibrated = ([c["index"] for c in frames["cameras"]] if isinstance(frames, dict) else
                  [i for i, f in enumerate(frames) if f.get("valid")])
    if group["area"] == "exterior" and len(calibrated) >= 2:
        return operation, BUILD + MEASURE + dump(calibrated)
    # Do not ask a small VLM to emit corner data for uncalibrated images.
    operation["properties"].pop("measurements")
    operation["required"].remove("measurements")
    return operation, BUILD


def propose(api, group, context, view, data, tools, images, frames, feedback=""):
    operation, guide = proposal_spec(group, frames)
    rule = obj(action=enum("hold", "unchanged", "propose"), evidence=array(INT),
               confidence=NUM, reason=STR, operations=array(operation))
    prompt = ("你负责增量建模。比较现有模型和实拍，在给定对象内提出最有依据的一项几何操作。"
              "不可宣称实测没有标定的厚度、坡度或不可见区域。没有明确缺失、不能定位或原模型已有时，"
              "选 hold 或 unchanged 并返回空 operations。propose 只能给一项，evidence 至少两个图号，从 0 起。"
              "confidence 在 0 到 1。证据必须指向同一构件，不得为通过检查任意移动对象。"
              "\n" + guide +
              "\n对象与证据 " + dump(context) + "\n现有几何 " + dump(data) +
              "\n工具结果 " + dump({k: tool_summary(v) for k, v in tools.items()}) +
              ("\n上次候选未通过，仅在照片能明确修正时重试。反馈 " + feedback if feedback else ""))
    return api.ask("propose", rule, prompt, [*images, view], tokens=1750)


def assess_grade(api, context, hint, view, data, images):
    """Verify semantic correspondence before applying a purely vertical candidate."""
    rule = obj(action=enum("grade", "model", "hold", "reject"), reason=STR, needed=STR,
               evidence=array(INT), confidence=NUM)
    prompt = ("核查照片与最后一张原模型俯视图中橙色测点所在的路面或地表是否一致。"
              "程序已从测点算出非零高程差，先逐个留出拟合点交叉验证，另保留独立检查点用于试建复核。"
              "高程依据水准点，不能通过肉眼比较照片判断厘米级高差。"
              "\n若至少两张图可确认同一地表、方向与邻接关系，且无需水平移位，选 grade 进入仅调高程的试建。"
              "如发现明确的新路径或道路中心线平移选 model 另行对照。疑似不同标高层、立交、水岸、遮挡选 hold。"
              "照片与目标冲突选 reject。evidence 至少两个照片编号，从 0 开始。confidence 为 0 到 1。"
              "\n照片 " + dump(context) + "\n现有模型和拟合点 " + dump(data) +
              "\n拟合点交叉验证，米 " + dump(hint))
    return api.ask("plan", rule, prompt, [*images, view], tokens=680)


def inspect_opening(api, context, options, frames, images, sheets):
    """Image interpretation and numeric tolerances are separate checks."""
    from . import window_match
    rule = obj(verdict=enum("confirm", "hold", "reject"), selected=INT, evidence=array(INT),
               boundary=enum("wall", "glass", "unknown"), confidence=NUM, reason=STR)
    # Send only the actual marked crops for this task. The original images go
    # to the planner and the separate reviewer. Avoid showing each view twice.
    described = [dict(o, views=o["views"][:3]) for o in context["openings"]]
    prompt = ("你仅负责核实同一扇窗在多张照片中是否清晰可见，程序将独立计算尺寸差。"
              "对照图左上 MODEL 是原模型，IMG 是按同一墙面同一尺度校正的照片局部，青色直角标记落在量测的四角，沿标记间的未遮盖边线检查。"
              "\n看线落在哪里。指向玻璃与窗框内侧的交界且横档、竖框清晰相符，填 glass。指向外框与墙体"
              "的交界，填 wall。区分不了，或可能是阴影、遮挡、装饰线、反光，填 unknown 并 hold。"
              "\n至少两张可以识别同一处构件、四周边界和朝向，且线与实际边界吻合才 confirm。不同构件或"
              "量测线明显偏离则 reject。理由描述可见依据。不能靠多张图互相一致断言原模型正确。"
              "\nselected 是候选 index，未选择填 -1。evidence 只列亲自核对的图号，必须来自候选 views。"
              "confidence 为 0 至 1。\n候选 " + dump(described))
    answer = api.ask("propose", rule, prompt, sheets, tokens=680)
    answer["operations"] = []
    answer["action"] = answer["verdict"]
    if answer["verdict"] == "confirm":
        try:
            ids = _evidence(answer, len(images))
            operation = window_match.selected(options, frames, answer["selected"], ids, answer["boundary"])
            answer.update(action="propose", operations=[operation])
        except ValueError as exc:
            answer.update(action="hold", conflict=str(exc))
    return answer


def review(api, context, images, change, folder, holdout, op):
    facts = {k: v for k, v in change.items()
             if k not in ("field", "bounds", "center", "axis", "profile", "aperture", "visible")}
    prompt = ("你负责独立复核局部改动。先从实拍判断实际位置、可见几何、数量、比例，再比较同机位改前和改后。"
              "核查照片是否支持新增构件和朝向，室内穿墙、悬空、遮挡、道路错层、坡度和水岸有无问题。"
              "比较图是简化材质正交投影，不能作颜色验收。橙色是变化像素，地形俯视图橙蓝分别表示抬升和降低，黄线为平移。"
              "至少引用两张独立实拍编号 evidence。未验证位置或过度推断应 hold，实拍与候选矛盾应 reject。"
              "只有能清楚证实改善才 accept，且 issues 须为空。confidence 为 0 至 1，reason 写可复核的观察。"
              "\n对象 " + dump(context) + "\n拟议操作 " + dump(op) + "\n程序检查 " + dump(facts))
    if "reprojection" in change:
        prompt += ("\nreprojection 是构件实际投回画面的检查。uv 为投影的四角，observed 来自提案，"
                   "sides 是上右下左四边的边缘支持比例。重复线条可能误导，须另核照片。")
    if "samples" in change:
        prompt += ("\n坡路的 samples 为局部米制测点，check=true 未参与拟合。比较实测 measured_z_m 与"
                   "网格前后 old_z_m、new_z_m，error_m 包括平面与高程误差。照片用于检查目标地表、平面"
                   "走向与连接是否吻合，厘米级高度变化看测点，不能从俯视图量得。")
    if holdout:
        prompt += f"\n最后一张实拍 {len(images)-1} 为未供建模者使用的留出图，必须引用并核查。"
    extra = [(label, (folder/(name+".png")).read_bytes())
             for label, name in (("改前", "before"), ("改后", "after"), ("变化区域", "delta"))]
    if change.get("survey_view"):
        extra.append(("测点复核，蓝色拟合点与橙色独立检查点，纵向高差单位厘米", (folder/"survey.png").read_bytes()))
    answer = api.ask("review", REVIEW, prompt, [*images, *extra], tokens=1150)
    ids = _evidence(answer, len(images))
    if holdout and len(images)-1 not in ids:
        raise ValueError("复核未检查留出图")
    return answer


def reserve(rows):
    """Hold out a view, favouring training sets with independent, consistent controls."""
    if len(rows) < 4:
        return rows, False
    metas = [json.loads(r["meta"]) for r in rows]

    def loss(k):
        kept = [m for j, m in enumerate(metas) if j != k]
        control = Counter(p["id"] for m in kept for p in m.get("anchors", []))
        survey = {(p["id"], bool(p.get("check"))) for m in kept for p in m.get("survey", [])}
        ground_ok = sum(1 for _, check in survey if not check) >= 3 and any(check for _, check in survey)
        planes = sum(sum(not p.get("check") for p in m.get("anchors", [])) >= 4 and
                     any(p.get("check") for p in m.get("anchors", [])) for m in kept)
        paired = sum(count >= 2 for count in control.values())
        # Preserve the first and newest views when a batch grows.
        return (not ground_ok, -min(2, planes), -paired, -len(survey),
                len(metas[k].get("anchors", [])), abs(k-(len(rows)-1)/2))
    pos = min(range(len(rows)), key=loss)
    return [*rows[:pos], *rows[pos+1:], rows[pos]], True


def evidence_state(rows):
    return digest([(r["hash"], r["meta"], r["quality"], r["source"]) for r in rows])


def evaluate(store, api, group, rows, get_scene, folder, allow_gpu):
    target = store.target(group["target"])
    if target["kind"] in ("road", "route") and store.get("head") != "base":
        updated, _ = versions.network_shapes(store, store.get("head"))
        if target["id"] in updated:
            target = dict(target)
            target["shape"] = updated[target["id"]].wkb
    rows, holdout = reserve(rows)
    train = rows[:-1] if holdout else rows
    is_land = group["area"] in ("terrain", "road")
    points = land.survey(train) if is_land else []
    if is_land and (sum(not p["check"] for p in points) < 3 or not any(p["check"] for p in points)):
        return dict(status="accumulate", reason="保留复核图后缺独立测点，请补拍或补标"), None
    imgs = pictures(store, train, api)
    ctx = dict(name=target["name"], campus=target["campus"], area=group["area"],
               section=group["section"], photos=evidence_context(train))
    controls = []
    if is_land:
        controls = land.training(get_scene(), points, group["area"] == "road")
        ctx["survey_summary"] = dict(fit=len(controls), checks=len(points)-len(controls),
                                     delta_z_m=[c["delta_z_m"] for c in controls])
    initial, options, sheets = {}, [], []
    if group["area"] == "exterior" and sum(p["anchors"] >= 5 for p in ctx["photos"]) >= 2:
        from . import window_match
        api.notify("  检查立面控制点与既有窗洞")
        initial["plane"] = run_tool(store, "plane", train, refresh=api.refresh)
        planes = initial["plane"]["data"]["frames"]
        if sum(f.get("valid", False) for f in planes) >= 2:
            options = window_match.candidates(get_scene(), target, planes, imgs)
            if options:
                # The model must identify which edge is visible without being told
                # the program's classification or inferred frame thickness.
                ctx["openings"] = [dict({k: info[k] for k in ("node", "up", "original_m", "glass_m", "observed_m",
                                                              "views", "spread_m")}, index=i)
                                   for i, (info, _) in enumerate(options)]
                for i, option in enumerate(options):
                    sheet = window_match.contact(get_scene(), group, target, planes, imgs, option)
                    write(folder/f"opening-{i}.png", sheet)
                    sheets.append((f"窗洞候选 {i}，左上为模型", sheet))
    hint = land.suggest_grade(controls) if is_land else None
    if hint:
        data, view = model_context(get_scene(), target, group, controls)
        action, tools = assess_grade(api, ctx, hint, view, data, imgs), {}
    else:
        action, tools = plan(store, api, group, train, imgs, ctx, allow_gpu, initial)
    summary = dict(plan=action, jobs=[r["id"] for r in tools.values()])
    if hint:
        summary["grade_check"] = hint
    if options:
        summary["window_candidates"] = ctx["openings"]
    inspect = action["action"] == "inspect_opening"
    vertical = action["action"] == "grade"
    if not inspect and not vertical and action["action"] != "model":
        if options and action["action"] == "unchanged":
            return dict(summary, status="hold", reason="工具发现尺寸差异，视觉判断无变化，需核对窗框和基准"), None
        return dict(summary, status=action["action"]), None
    scene = get_scene()
    frames = tools.get("plane", {}).get("data", {}).get("frames", [])
    if inspect:
        data = dict(windows=ctx["openings"])
    elif not hint:
        data, view = model_context(scene, target, group, controls)
        for job in tools.values():
            if "registration" in job["data"]:
                frames = job["data"]["registration"]
                break
    feedback = ""
    measuring = False
    for attempt in range(2):
        if vertical:
            op = dict(kind="grade", radius=hint["radius_m"], points=[], width=0.)
            choice = dict(action, action="propose", operations=[op])
        elif inspect:
            choice = inspect_opening(api, ctx, options, frames, imgs, sheets)
        else:
            choice = propose(api, group, ctx, view, data, tools, imgs, frames, feedback)
        summary["proposal"] = choice
        if choice.get("conflict"):
            return dict(summary, status="hold", reason=choice["conflict"]), None
        if hint and choice["action"] == "unchanged":
            return dict(summary, status="hold", reason="测点与视觉判断有分歧，需核实高程基准。" + choice["reason"]), None
        if options and choice["action"] == "unchanged":
            return dict(summary, status="hold", reason="量测与模型判断不一致，需核实边界。" + choice["reason"]), None
        if choice["action"] != "propose":
            return dict(summary, status=choice["action"]), None
        indices = _evidence(choice, len(train))
        if choice["confidence"] < .75 or len(choice["operations"]) != 1:
            return dict(summary, status="hold", reason="置信度不足或操作数不符"), None
        op = choice["operations"][0]
        if not is_land:
            op.setdefault("measurements", [])
        validate(schema(group), op)
        prospective = scene.fork()
        try:
            if is_land:
                change = land.apply_land(prospective, store, target, op, points)
                summary["samples"] = change["samples"]
            else:
                if op["kind"] == "resize" and op["face"] not in [v["node"] for v in data["windows"]]:
                    raise ValueError("只能调整已列明的标准窗洞")
                measuring = bool(op["measurements"])
                if any(m["index"] not in indices for m in op["measurements"]):
                    raise ValueError("量测必须引用本组实拍")
                change = building.build(prospective, target, group["area"], group["section"], op, frames,
                                        boundary=choice["boundary"] if inspect else "wall")
                if options and not inspect and op["kind"] == "resize":
                    window_match.check_alternate(options, op, change)
            comparison = compare(scene, prospective, group, change, folder)
            if is_land:
                from .survey_view import diagnostic
                diagnostic(prospective, group, change, points, folder)
                summary["survey_view"] = change["survey_view"] = True
            if measuring:
                from .reprojection import verify
                held = (rows[-1], checked_jpeg(store, rows[-1])) if holdout else None
                quad = change.get("visible", change["aperture"])
                change["reprojection"] = verify(quad, frames, op["measurements"], imgs, held)
                summary["reprojection"] = change["reprojection"]
        except ValueError as exc:
            feedback = dump(dict(error=str(exc), operation=op))
            summary.setdefault("rejected_geometry", []).append(str(exc))
            # Don't optimize another radius against a failed independent check.
            if attempt == 0 and not measuring and not is_land:
                continue
            return dict(summary, status="reject", reason=str(exc)), None
        # The reviewer sees the evidence and the two actual renders, never the planner's justification.
        checked = review(api, {k: ctx[k] for k in ("name", "campus", "area", "section")},
                         pictures(store, rows, api), change, folder, holdout, op)
        summary["review"] = checked
        if checked["verdict"] != "accept" or checked["issues"] or checked["confidence"] < .8:
            status = "reject" if checked["verdict"] == "reject" else "hold"
            flags = []
            if checked["confidence"] < .8:
                flags.append(f"复核置信度 {checked['confidence']:.2f} 低于 0.80")
            if checked["issues"]:
                flags.extend(checked["issues"][:3])
            reason = "。".join([*flags, checked["reason"]])
            return dict(summary, status=status, reason=reason), None
        auto = (change["calibrated"] and holdout and choice["confidence"] >= .94 and
                checked["confidence"] >= .94 and all(r["source"] in ("manifest", "manual") for r in rows)
                and change["kind"] in ("window", "panel", "grade") and
                (is_land or change.get("reprojection", {}).get("independent", False)) and
                max(change.get("before_m", [0])) <= .20)
        item = dict(summary, group=group, photos=[r["hash"] for r in rows], holdout=holdout, change=change,
                    comparison=comparison, auto=auto, survey=points,
                    evidence_state=evidence_state(rows))
        return dict(summary, status="qualified", auto=auto), (item, prospective)
    raise ValueError("候选生成失败")


def _remember(store, key, result, rev=None):
    with store.transaction():
        store.db.execute("INSERT OR REPLACE INTO decisions VALUES(?,?,?,?,?)",
                         (key, now(), result["status"], rev, dump(result)))
        store.log("decision", key, dict(status=result["status"], revision=rev))


def run(store, *, provider="local", share=False, calls=12, limit=6, target=None,
        refresh=False, advance=False, allow_gpu=True, identify_limit=4, client=None, intake=None, progress=None):
    if not 1 <= limit <= 300 or not 0 <= identify_limit <= 200:
        raise ValueError("批次或识别预算无效")
    if target:
        store.target(target)
    api = client or Client(store, provider, share=share, calls=calls, refresh=refresh, progress=progress)
    versions.setup(store)
    store.db.execute("""CREATE TABLE IF NOT EXISTS decisions(
        id TEXT PRIMARY KEY, time TEXT, status TEXT, revision TEXT, payload TEXT)""")
    head = store.get("head")
    run_id = uuid.uuid4().hex[:18]
    path = store.home / "runs" / run_id
    path.mkdir(parents=True)
    report = dict(id=run_id, parent=head, provider=api.provider, model=api.model, reviewer=api.reviewer,
                  created=now(), identified=[], decisions=[], candidate=None, advanced=False, cached=0)
    if intake is not None:
        report["intake"] = intake

    def record():
        report.update(calls=api.used, remaining=api.remaining)
        json_file(path / "report.json", report)

    def get_scene():
        nonlocal scene
        if scene is None:
            scene = versions.restore(store, head)
        return scene

    scene = None
    pending = []
    contexts = []
    done = set()
    for rev, manifest in versions.lineage(store, head):
        for item in manifest["changes"]:
            g = item["group"]
            done.add((g["target"], g["area"], g["section"], g["series"], item["evidence_state"]))
    if api.external:
        report["private_excluded"] = store.db.execute(
            "SELECT count(*) FROM photos WHERE state IN ('ready','unassigned') AND consent=0").fetchone()[0]
    record()
    # A target filter is also a privacy scope. Never classify unrelated pictures in that mode.
    if not target and identify_limit:
        unknown = store.db.execute("""SELECT * FROM photos WHERE state='unassigned' AND source='unknown'
                    AND (consent=1 OR ?=0) ORDER BY rowid""", (int(api.external),)).fetchall()
        index = Index(store) if unknown else None
        todo = []
        library = store.get("references", {}).get("id")
        known = store.db.execute("SELECT count(*) FROM photos WHERE state='ready'").fetchone()[0]
        for row in unknown:
            if len(todo) >= min(identify_limit, api.remaining):
                break
            key = digest(["identify", VERSION, row["hash"], row["hints"], api.provider, api.url, api.model,
                          library, known])
            if not refresh and store.db.execute("SELECT id FROM decisions WHERE id=?", (key,)).fetchone():
                continue
            todo.append((key, row))
        from .retrieval import retrieve
        if todo:
            api.notify(f"定位散图　待判断 {len(unknown)} 张，本轮至多 {len(todo)} 张")
        try:
            matched = retrieve(store, [r for _, r in todo])
        except (OSError, RuntimeError, ValueError) as exc:
            report["retrieval_issue"] = str(exc)
            matched = [[] for _ in todo]
        for (key, row), hits in zip(todo, matched):
            if api.remaining == 0:
                break
            try:
                result = identify(store, api, row, index, hits)
                _remember(store, key, dict(result, status="identified" if result["assigned"] else "unassigned"))
            except (ValueError, OSError, APIError, RuntimeError) as exc:
                result = dict(photo=row["hash"], error=str(exc))
            report["identified"].append(result)
            record()
    for group, rows in groups(store, target, api.external):
        if not group["ready"]:
            report["decisions"].append(dict(group=group, status="accumulate", reason=group["hold"]))
            continue
        for batch in chunks(rows, 8):
            accepted = (group["target"], group["area"], group["section"], group["series"],
                        evidence_state(reserve(batch)[0]))
            if not refresh and accepted in done:
                report["cached"] += 1
                continue
            keys = [p["hash"] for p in batch]
            # Only changes to this chunk can invalidate its decision. Adding one file
            # to a 1,000-image group must not requeue all 166 upstream chunks.
            scope = [group[k] for k in ("target", "area", "section", "series", "year")]
            key = digest([VERSION, head, api.provider, api.url, api.model, api.reviewer, scope,
                          keys, [(r["source"], r["meta"]) for r in batch], allow_gpu])
            previous = store.db.execute("SELECT * FROM decisions WHERE id=?", (key,)).fetchone()
            if not refresh and previous:
                report["cached"] += 1
                if previous["revision"]:
                    report.setdefault("existing", []).append(previous["revision"])
                continue
            contexts.append((key, group, batch))
    for index, (key, group, batch) in enumerate(contexts[:limit]):
        title = store.target(group["target"])["name"]
        api.notify(f"分组 {index+1} / {min(len(contexts), limit)}　{title}　{group['section']}　{len(batch)} 张")
        folder = path / f"group-{index+1}"
        item = None
        try:
            result, item = evaluate(store, api, group, batch, get_scene, folder, allow_gpu)
        except Budget as exc:
            result = dict(status="budget", reason=str(exc))
        except (APIError, OSError, RuntimeError) as exc:
            result = dict(status="error", reason=str(exc))
        except (ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
            result = dict(status="hold", reason=str(exc))
        # Keep displayed evidence numbers in the same order as proposal and review.
        ordered, held = reserve(batch)
        result.update(group=group, key=key, photos=[r["hash"] for r in ordered], holdout=held)
        if result.get("window_candidates") or all((folder / f"{name}.png").is_file()
                                                  for name in ("before", "after", "delta")):
            result["preview"] = folder.name
        report["decisions"].append(result)
        latest = result.get("review") or result.get("proposal") or result.get("plan") or {}
        advice = (result.get("plan") or {}).get("needed", "")
        stages = {"qualified": "已通过局部检查", "budget": "本轮预算用完", "hold": "暂缓", "reject": "退回",
                  "accumulate": "继续积累", "error": "执行异常", "unchanged": "无需修改"}
        api.notify("  " + stages.get(result["status"], result["status"]) + "　" +
                   (result.get("reason") or latest.get("reason", ""))[:160])
        if advice and advice != "无":
            api.notify("  补拍建议　" + advice[:160])
        if item is not None:
            entry, scene = item
            pending.append((entry, folder, key, result))
        elif result["status"] not in ("error", "budget"):
            _remember(store, key, result)
        record()
        if result["status"] == "budget":
            break
    report["queued"] = len(contexts) - sum("key" in x for x in report["decisions"])
    if pending:
        api.notify(f"合并 {len(pending)} 项，正在回读检查整校模型")
        try:
            rev = versions.stage(store, head, scene, [(entry, folder) for entry, folder, _, _ in pending],
                                 provider=api.provider, model=api.model, reviewer=api.reviewer)
            report["candidate"] = rev
            for _, _, key, result in pending:
                _remember(store, key, result, rev)
            if (advance and not report["queued"] and all(entry["auto"] for entry, *_ in pending)
                    and not any(r["status"] in ("budget", "error", "reject", "hold") for r in report["decisions"])):
                versions.promote(store, rev, automatic=True)
                report["advanced"] = True
        except (ValueError, OSError, RuntimeError, AssertionError) as exc:
            report["stage_error"] = str(exc) or "完整模型回读检查不通过"
    report["finished"] = now()
    report["counts"] = dict(Counter(r["status"] for r in report["decisions"]))
    record()
    return report
