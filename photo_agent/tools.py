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
    return dict(python=VISION.exists(), depth=(ROOT / "local/tri/da3-small/model.safetensors").exists(),
                local_vlm=(ROOT / "local/tri/qwen3-vl-4b/model-00002-of-00002.safetensors").exists(),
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
    sig = digest([tool, keys, [sha(p) for p in sources], [r["quality"] for r in rows],
                  [r["meta"] for r in rows] if tool == "plane" else []])
    root = store.home / "tools"
    root.mkdir(parents=True, exist_ok=True)
    out = root / sig
    if not refresh and (out / "tool.json").exists():
        result = json.loads((out / "tool.json").read_bytes())
        if result["id"] == sig and result["photos"] == keys and result["tool"] == tool:
            return result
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
        result = dict(id=sig, tool=tool, created=now(), photos=keys, data=data, qc=grade(tool, data))
        json_file(tmp / "tool.json", result)
        if out.exists():
            # Never replace evidence which may be referenced by an existing version.
            if refresh:
                out = root / (sig + "-" + tmp.name)
                result["id"] = out.name
                json_file(tmp / "tool.json", result)
            else:
                return json.loads((out / "tool.json").read_bytes())
        tmp.rename(out)
        with store.transaction():
            store.log("tool", out.name, dict(tool=tool, photos=keys, qc=result["qc"]))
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
