"""三校区照片入库、增量建模与版本管理。运行一次即退出。"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .catalog import Index, initialize, show, stats
from .intake import assign, groups, ingest
from .store import Store, DEFAULT_HOME


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--home", type=Path, default=DEFAULT_HOME, help="本地档案目录")
    commands = p.add_subparsers(dest="cmd", required=True)
    commands.add_parser("init", help="从发布版建立基线与对象档案")
    commands.add_parser("status", help="列出建模与收图统计")
    commands.add_parser("inbox", help="处理一次本机收件箱，打印进度和补拍建议，不自动采纳")
    a = commands.add_parser("audit", help="核验工作库、版本链、照片和证据")
    a.add_argument("--full", action="store_true", help="逐个从快照重建 GLB 核查模型摘要")
    a = commands.add_parser("backup", help="创建可独立打开的本机工作库副本")
    a.add_argument("--out", type=Path, help="新目录，默认在本机工作库旁")
    a = commands.add_parser("find", help="按关键字、校区或米制东、北坐标查对象")
    a.add_argument("text", nargs="?", default="")
    a.add_argument("--kind", choices=("building", "terrain", "road", "route"))
    a.add_argument("--campus", choices=("YL", "XX", "LN", "LINK"))
    a.add_argument("--near", nargs=2, type=float)
    a.add_argument("--limit", type=int, default=25)
    a = commands.add_parser("show", help="查看单栋档案、路线或地块")
    a.add_argument("target")
    a = commands.add_parser("photos", help="按状态查看归档与定位提示")
    a.add_argument("--state")
    a.add_argument("--limit", type=int, default=30)
    a = commands.add_parser("ingest", help="摄入照片目录或单个文件")
    a.add_argument("folder", type=Path)
    for name in ("target", "area", "section", "series"):
        a.add_argument("--" + name)
    a.add_argument("--cleared", action="store_true", help="确认本批照片已脱敏且获准发送给选用的模型服务")
    a = commands.add_parser("assign", help="人工纠正对象归属或变更 API 授权")
    a.add_argument("photo")
    a.add_argument("target")
    a.add_argument("area", choices=("exterior", "interior", "road", "terrain"))
    a.add_argument("--section", default="")
    a.add_argument("--series")
    a.add_argument("--cleared", action=argparse.BooleanOptionalAction, default=None)
    a = commands.add_parser("annotate", help="应用本地工作台导出的照片标注，清除这些照片的外发许可")
    a.add_argument("file", type=Path)
    a.add_argument("--dry-run", action="store_true", help="只检查，不写入")
    a = commands.add_parser("undo-notes", help="撤销一批未被后续改写的照片标注")
    a.add_argument("batch")
    a = commands.add_parser("queue", help="查看跨批次累积和待补证据")
    a.add_argument("--target")
    a.add_argument("--share", action="store_true", help="仅统计经确认可发给模型的照片")
    commands.add_parser("doctor", help="检查本机环境，不显示密钥")
    a = commands.add_parser("tool", help="单独检查一组照片的计算机视觉结果")
    a.add_argument("tool", choices=("match", "sfm", "depth", "hybrid", "plane"))
    a.add_argument("target")
    a.add_argument("--section")
    a.add_argument("--series")
    a.add_argument("--refresh", action="store_true")
    a = commands.add_parser("run", help="本轮识别、工具调度、构建和独立审查")
    a.add_argument("folder", nargs="?", type=Path, help="可同时摄入一批新照片")
    a.add_argument("--provider", choices=("local", "responses", "chat"), default="local")
    a.add_argument("--share", action="store_true", help="向配置的模型 API 发送已获准的工作副本")
    a.add_argument("--calls", type=int, default=12)
    a.add_argument("--limit", type=int, default=6)
    a.add_argument("--target")
    a.add_argument("--identify-limit", type=int, default=4)
    a.add_argument("--advance", action="store_true", help="仅在严格门槛下自动前移本机工作版本")
    a.add_argument("--refresh", action="store_true")
    a.add_argument("--no-depth", action="store_true", help="禁用本机深度工具")
    commands.add_parser("references", help="为本地已核对照片与明确人工标注建立检索索引")
    commands.add_parser("report", help="生成离线本机工作台")
    a = commands.add_parser("decline", help="退回待采纳的候选")
    a.add_argument("revision")
    a.add_argument("reason")
    commands.add_parser("history", help="列出版本与父版本")
    for name, label in (("promote", "明确采纳已通过审查的本机候选"), ("inspect", "核验并查看版本清单")):
        a = commands.add_parser(name, help=label)
        a.add_argument("revision")
    a = commands.add_parser("switch", help="切换到已验收版本，省略编号回退一级")
    a.add_argument("revision", nargs="?")
    a = commands.add_parser("export", help="从指定快照还原可独立使用的 GLB")
    a.add_argument("revision", nargs="?")
    a.add_argument("--out", type=Path)
    a.add_argument("--html", action="store_true", help="同时生成离线三维漫游页")
    a.add_argument("--blend", action="store_true", help="在原生工程副本上生成可编辑 Blender 模型")
    a.add_argument("--blend-source", type=Path, help="原生工程和 verification.json 所在目录")
    return p


def execute(s, a):
    if a.cmd == "init":
        return initialize(s)
    if a.cmd == "status":
        return stats(s)
    if a.cmd == "inbox":
        from .inbox import process
        return process(s)
    if a.cmd in ("audit", "backup"):
        from . import maintenance
        return maintenance.audit(s, a.full) if a.cmd == "audit" else maintenance.backup(s, a.out)
    if a.cmd == "find":
        if a.near:
            rows = Index(s).nearby(*a.near, limit=200, kind=a.kind)
        else:
            rows = [dict(r) for r in s.db.execute("SELECT id,kind,campus,name FROM targets ORDER BY name")]
        return [r for r in rows if (not a.campus or a.campus == r["campus"])
                and (not a.kind or a.kind == r["kind"])
                and a.text.casefold() in (r["id"] + " " + r["name"]).casefold()][:a.limit]
    if a.cmd == "show":
        return show(s, a.target)
    if a.cmd == "photos":
        return [dict(id=r["hash"][:16], batch=r["batch"], target=r["target"], state=r["state"], source=r["source"],
                     area=r["area"], section=r["section"], consent=bool(r["consent"]),
                     issues=json.loads(r["quality"])["warnings"], hints=json.loads(r["hints"])[:4])
                for r in s.db.execute("SELECT * FROM photos WHERE (? IS NULL OR state=?) ORDER BY rowid DESC LIMIT ?",
                                      (a.state, a.state, a.limit))]
    if a.cmd == "ingest":
        return ingest(s, a.folder, cleared=a.cleared, target=a.target, area=a.area, section=a.section, series=a.series)
    if a.cmd == "assign":
        return assign(s, a.photo, a.target, a.area, a.section, a.series, consent=a.cleared)
    if a.cmd == "annotate":
        from .annotations import apply
        return apply(s, a.file, dry_run=a.dry_run)
    if a.cmd == "undo-notes":
        from .annotations import undo
        return undo(s, a.batch)
    if a.cmd == "queue":
        return [g for g, _ in groups(s, a.target, a.share)]
    if a.cmd == "doctor":
        from .tools import describe
        return describe()
    if a.cmd == "tool":
        from .tools import examine
        return examine(s, a.tool, a.target, a.section, a.series, a.refresh)
    from . import versions
    if a.cmd == "run":
        from .agent import run
        intake = ingest(s, a.folder) if a.folder else None
        return run(s, provider=a.provider, share=a.share, calls=a.calls, limit=a.limit, target=a.target,
                   identify_limit=a.identify_limit, refresh=a.refresh, allow_gpu=not a.no_depth, advance=a.advance,
                   intake=intake)
    if a.cmd == "references":
        from .retrieval import build
        return build(s)
    if a.cmd == "report":
        return {}
    if a.cmd == "decline":
        return versions.decline(s, a.revision, a.reason)
    if a.cmd == "history":
        return versions.history(s)
    if a.cmd == "inspect":
        return versions.manifest(s, a.revision)
    if a.cmd == "promote":
        return versions.promote(s, a.revision)
    if a.cmd == "switch":
        return versions.switch(s, a.revision)
    if a.cmd == "export":
        return versions.export(s, a.revision, a.out, a.html, a.blend, a.blend_source)
    raise ValueError(a.cmd)


def main():
    args = parser().parse_args()
    try:
        with Store(args.home, args.cmd in ("init", "inbox")) as s:
            result = execute(s, args)
            if (args.cmd in ("init", "inbox", "report", "references", "ingest", "assign", "run", "promote", "decline",
                             "switch", "annotate", "undo-notes") and not getattr(args, "dry_run", False)):
                from .report import generate
                result["dashboard"] = str(generate(s))
        if args.cmd == "inbox":
            from .inbox import message
            message("离线工作台　" + result["dashboard"])
            message("本轮已结束，可以关闭此窗口。")
            if (result.get("unavailable") or result.get("stage_error") or
                    result.get("counts", {}).get("error")):
                return 1
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, sqlite3.Error, RuntimeError) as exc:
        print(f"处理未完成  {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
