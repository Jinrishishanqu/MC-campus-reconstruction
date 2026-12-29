"""Bounded photo tools. Each request has a private working directory and a finite lifetime."""
from pathlib import Path
import json
import os
import subprocess
import tempfile
import shutil

from .intake import checked_jpeg
from .store import ROOT, digest, now, sha, json_file

VISION = ROOT / "local/tri/vision" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
WORKER = Path(__file__).with_name("worker.py")
LIMITS = {"match": (2, 12, 120), "sfm": (3, 12, 270), "depth": (1, 8, 200),
          "hybrid": (3, 8, 380), "plane": (1, 12, 0)}


def describe():
    import importlib.util
    root = ROOT / "local/tri"
    vlm = root / "qwen3-vl-4b"
    sizes = {"model-00001-of-00002.safetensors": 4967229296, "model-00002-of-00002.safetensors": 3908490048}
    weights = all((vlm/f).is_file() and (vlm/f).stat().st_size == size for f, size in sizes.items())
    config = all((vlm/f).is_file() for f in ("tokenizer.json", "model.safetensors.index.json",
                                            "config.json", "preprocessor_config.json", "chat_template.json"))
    return dict(python=VISION.exists(), depth=VISION.exists() and (root / "da3-small/model.safetensors").exists(),
                local_vlm=bool(weights and config and VISION.exists() and (root/"vlm-packages/transformers").is_dir()),
                heic=bool(importlib.util.find_spec("pillow_heif")),
                service_configured=bool(os.getenv("CAMPUS_MODEL")))


def chunks(rows, size, overlap=2):
    """Keep two common views, without a tiny duplicate tail."""
    if size <= overlap or overlap < 0:
        raise ValueError("invalid overlap")
    for start in range(0, len(rows), size - overlap):
        yield rows[start:start+size]
        if start + size >= len(rows):
            break


def grade(tool, data):
    if tool == "match":
        hits = [p for p in data["pairs"] if p["overlap"]]
        return dict(overlapping_pairs=len(hits), linked_frames=len({k for p in hits for k in p["pair"]}),
                    usable=bool(hits), metric=False)
    if tool == "depth":
        return dict(usable=True, metric=False, reason="单独深度只可作为相对深度与内参提示")
    if tool == "plane":
        return dict(usable=any(p["valid"] for p in data["frames"]), metric=any(p["valid"] for p in data["frames"]))
    reliable = []
    for i, r in enumerate(data["models"]):
        angles = r["triangulation_angle_percentiles"]
        if (r["registered"] >= max(3, r["total"]*.6) and r["three_or_more"] >= 30 and
                angles and angles[1] >= 6 and r["mean_reprojection_px"] <= 2 and
                all(.35 <= a["f_ratio"] <= 2.8 for a in r["views"])):
            reliable.append(i)
    return dict(usable=bool(reliable), stable=reliable, metric=False,
                reason="稀疏点仍在相机局部坐标，须另作尺度校准" if reliable else "配准、视差、焦距或长轨迹不足")


def clean_env():
    # The tool needs the CUDA loader, not the orchestrator's API credentials.
    env = {k: v for k, v in os.environ.items()
           if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "USERPROFILE", "HOME",
                            "APPDATA", "LOCALAPPDATA", "PROGRAMFILES", "PROGRAMDATA", "SYSTEMDRIVE",
                            "CUDA_VISIBLE_DEVICES", "CUDA_PATH", "LD_LIBRARY_PATH", "LANG"}}
    return dict(env, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                TOKENIZERS_PARALLELISM="false", OMP_NUM_THREADS="4", OPENBLAS_NUM_THREADS="2")


def checked_result(store, identifier, photos, tool=None):
    """Validate tool evidence before use, including cached calibration matrices."""
    import re
    if not re.fullmatch(r"[0-9a-f]{64}(?:-job-[a-zA-Z0-9_-]{1,48})?", identifier):
        raise ValueError("无效工具任务号")
    path = store.home / "tools" / identifier / "tool.json"
    row = store.db.execute("SELECT info FROM events WHERE kind='tool' AND subject=? ORDER BY n DESC LIMIT 1",
                           (identifier,)).fetchone()
    if not row or not path.is_file() or sha(path) != json.loads(row["info"]).get("sha256"):
        raise ValueError("工具记录缺失或有变动，请重新运行该工具")
    data = json.loads(path.read_bytes())
    if (data["id"] != identifier or data["photos"] != photos or
            (tool is not None and data["tool"] != tool)):
        raise ValueError("工具任务与照片或方法不一致")
    return data


def run_tool(store, tool, rows, *, refresh=False):
    if tool not in LIMITS:
        raise ValueError("未知工具")
    lo, hi, timeout = LIMITS[tool]
    if not lo <= len(rows) <= hi or len(set(r["hash"] for r in rows)) != len(rows):
        raise ValueError(f"{tool} 需 {lo} 到 {hi} 张独立照片")
    if any(r["state"] not in ("ready", "unassigned") for r in rows):
        raise ValueError("存在冲突、待授权或低质量照片")
    images = [checked_jpeg(store, r) for r in rows]
    keys = [r["hash"] for r in rows]
    sources = [Path(__file__), WORKER, ROOT/"campus/research/sparse.py", ROOT/"campus/research/multiview.py"]
    if tool == "plane":
        sources.append(Path(__file__).with_name("plane.py"))
    if tool in ("sfm", "hybrid"):
        sources.append(Path(__file__).with_name("control3d.py"))
    sig = digest([tool, keys, [sha(p) for p in sources], [r["quality"] for r in rows],
                  [r["meta"] for r in rows] if tool in ("plane", "sfm", "hybrid") else []])
    root = store.home / "tools"
    root.mkdir(parents=True, exist_ok=True)
    out = root / sig
    if not refresh and (out / "tool.json").exists():
        return checked_result(store, sig, keys, tool)
    if tool != "plane" and not VISION.is_file():
        raise RuntimeError("缺本机视觉环境，参见 campus/research/README.md")
    tmp = Path(tempfile.mkdtemp(prefix="job-", dir=root))
    try:
        if tool == "plane":
            from .plane import fit
            data = {"frames": [fit(json.loads(r["meta"]).get("anchors", []), image)
                               for r, image in zip(rows, images)]}
        else:
            try:
                (tmp / "images").mkdir()
                for i, data in enumerate(images):
                    (tmp / "images" / f"{i:03}.jpg").write_bytes(data)
                with (tmp / "worker.log").open("wb") as log:
                    subprocess.run([str(VISION), "-I", "-B", "-X", "utf8", str(WORKER), str(tmp), tool],
                                   cwd=tmp, env=clean_env(), stdout=log, stderr=subprocess.STDOUT, timeout=timeout,
                                   check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                data = json.loads((tmp / "result.json").read_bytes())
            except (subprocess.SubprocessError, OSError, ValueError) as exc:
                if (tmp / "worker.log").exists():
                    shutil.copyfile(tmp / "worker.log", root / (sig + ".log"))
                raise RuntimeError(f"{tool} 未完成，进程已退出，见 tools/{sig}.log") from exc
            finally:
                shutil.rmtree(tmp / "images", ignore_errors=True)
        qc = grade(tool, data)
        if tool in ("sfm", "hybrid") and qc["usable"]:
            from .control3d import register
            import numpy as np
            frames = [json.loads(r["meta"]).get("anchors", []) for r in rows]
            for i in qc["stable"]:
                try:
                    fit = register(data["models"][i]["cameras"], frames)
                except (ValueError, np.linalg.LinAlgError) as exc:
                    qc["control_failure"] = str(exc)
                    continue
                t = np.array(fit["matrix"])
                xyz = np.load(tmp / f"cloud-{i}.npy", allow_pickle=False)
                enu = xyz @ t[:3, :3].T + t[:3, 3]
                np.save(tmp / "cloud-enu.npy", enu)
                data["registration"] = fit
                qc.pop("control_failure", None)
                qc.update(metric=True, model_index=i, points_enu=len(enu), reason="通过实测控制点和独立检查点",
                          fit_max_m=fit["fit_max_m"], check_max_m=fit["check_max_m"])
                break
        result = dict(id=sig, tool=tool, created=now(), photos=keys, data=data, qc=qc)
        json_file(tmp / "tool.json", result)
        if out.exists():
            # Never replace evidence which may be referenced by an existing version.
            if refresh:
                out = root / (sig + "-" + tmp.name)
                result["id"] = out.name
                json_file(tmp / "tool.json", result)
            else:
                return checked_result(store, sig, keys, tool)
        tmp.rename(out)
        with store.transaction():
            store.log("tool", out.name, dict(tool=tool, photos=keys, qc=result["qc"], sha256=sha(out/"tool.json")))
        return result
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)


def examine(store, tool, target, section=None, series=None, refresh=False):
    from .intake import groups
    results = []
    for group, rows in groups(store, target):
        if section is not None and group["section"] != section or series is not None and group["series"] != series:
            continue
        lo, hi, _ = LIMITS[tool]
        for chunk in chunks(rows, hi):
            if len(chunk) >= lo:
                result = run_tool(store, tool, chunk, refresh=refresh)
                results.append(dict(group=group, job=result["id"], qc=result["qc"]))
    if not results:
        raise ValueError("该分组没有足够的独立照片")
    return results
