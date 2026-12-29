"""A local, one-shot intake for the Windows launcher, with no background service."""
from __future__ import annotations

from .agent import run
from .catalog import initialize
from .intake import SUFFIXES, ingest
from .tools import describe


def message(value):
    # An uploaded note or model response is plain text, never a terminal control sequence.
    print("".join(c if c.isprintable() or c == "　" else " " for c in str(value)), flush=True)


def process(store):
    message("中南大学三校区 · 本机实拍建模")
    message("本轮仅在本机处理。只生成待核候选，不自动采用。")
    if not store.get("base"):
        message("首次运行，正在从发布模型建立三校区对象档案")
    initialize(store)
    source = store.home / "inbox"
    message("读取收件箱　" + str(source))
    has_files = any(p.suffix.lower() in SUFFIXES and p.is_file() for p in source.rglob("*"))
    intake = ingest(store, source) if has_files else None
    if not intake and not store.db.execute("SELECT 1 FROM photos LIMIT 1").fetchone():
        message("收件箱为空。放入一批照片后再次运行即可。")
        return {}
    received = intake.get("previous", intake) if intake else dict(errors=[])
    if not intake or intake.get("repeated"):
        message("收件箱没有变化，继续处理队列中的照片")
    else:
        message(f"新增 {received['added']} 张，已见 {received['same']} 张，"
                f"待授权 {received['withheld']} 张，归属冲突 {received['conflicts']} 张")
    if received["errors"]:
        message(f"有 {len(received['errors'])} 项收图异常，可在工作台核查详细记录")
        for name, issue in received["errors"][:4]:
            message("  " + name + "　" + issue)
    if not describe()["local_vlm"]:
        message("本机模型尚未配置，图片已经入库。请参阅 photo_agent/README.md 的本机视觉 API 部分。")
        return dict(intake=intake, unavailable=True)
    result = run(store, intake=intake, progress=message)
    for decision in result["decisions"]:
        if decision["status"] == "accumulate":
            message("待积累　"+store.target(decision["group"]["target"])["name"]+"　"+decision["reason"])
    if result.get("stage_error"):
        message("整模验收停止　"+result["stage_error"])
    elif result["candidate"]:
        message("新候选版　"+result["candidate"]+"　请打开工作台检查前后图")
    else:
        message("本轮没有新候选。已入库照片可继续积累。")
    message(f"调用 {result['calls']} 次　复用 {result['cached']} 组　未开始 {result['queued']} 组")
    pending = store.db.execute("SELECT count(*) FROM photos WHERE state='unassigned'").fetchone()[0]
    if pending:
        message(f"尚有 {pending} 张未定位，可在工作台补充归属。")
    if result["queued"] or result["counts"].get("budget"):
        message("本轮达到组数或请求上限。再次运行会复用已完成的步骤。")
    return result
