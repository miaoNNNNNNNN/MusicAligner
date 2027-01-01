# -*- coding: utf-8 -*-
"""Command line entry point for music-aligner.

    music-aligner gui
    music-aligner analyze IMAGE [IMAGE ...] --folder MUSIC_DIR
    music-aligner run IMAGE [...] --folder MUSIC_DIR --mode copy --target OUT_DIR --start 296 --yes
    music-aligner diagnose --out RESULT.txt
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from dataclasses import asdict
from pathlib import Path

from . import __version__
from .models import STATUS_LABELS, NumberingMode, OutputMode
from .pipeline import AnalysisError, analyze_screenshots


def _utf8_console() -> None:
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _progress_printer():
    state = {"last": -1}

    def show(msg: str, pct: int) -> None:
        if pct >= state["last"] + 5 or pct >= 100:
            state["last"] = pct
            print("[%3d%%] %s" % (pct, msg), flush=True)
    return show


def _print_rows(result) -> None:
    print("\n识别与匹配结果：")
    print("-" * 100)
    for row, match in zip(result.rows, result.matching.matches):
        tn = result.tracks[match.track_index].filename if match.track_index is not None else "—"
        print("%04d [%s] %s — %s" % (
            row.index + 1,
            STATUS_LABELS.get(match.status, match.status),
            row.title or "?",
            row.artist or "?",
        ))
        print("      → %s   (score %.2f / title %.2f / artist %.2f / margin %.2f)" % (
            tn, match.score, match.title_sim, match.artist_sim, match.margin))
    print("-" * 100)
    m = result.matching
    print("共 %d 行；自动匹配 %d，需复核 %d，未匹配 %d；本地未被匹配文件 %d 个。" % (
        len(result.rows),
        sum(x.status == "auto" for x in m.matches),
        sum(x.status == "review" for x in m.matches),
        sum(x.track_index is None for x in m.matches),
        len(m.extras),
    ))
    for n in result.notices:
        print("提示:", n)


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_analyze(args) -> int:
    show = None if args.quiet else _progress_printer()
    result = analyze_screenshots(args.images, args.folder, progress=show)
    _print_rows(result)
    if args.json:
        _write_json(Path(args.json), {
            "images": [str(p) for p in result.images],
            "folder": str(result.source_folder),
            "rows": [r.to_dict() for r in result.rows],
            "tracks": [t.to_dict() for t in result.tracks],
            "matches": [m.to_dict() for m in result.matching.matches],
            "extras": result.matching.extras,
            "notices": result.notices,
        })
        print("已输出 JSON:", args.json)
    return 0


def cmd_run(args) -> int:
    from .planning import (PlanError, build_plan, check_plan,
                           execute_plan, find_existing_content_duplicates,
                           resolve_start_number)
    show = None if args.quiet else _progress_printer()
    result = analyze_screenshots(args.images, args.folder, progress=show)
    _print_rows(result)
    mode = OutputMode(args.mode)
    if mode == OutputMode.COPY and not args.target:
        print("错误: copy 模式需要 --target 输出目录", file=sys.stderr)
        return 2
    numbering = NumberingMode(args.numbering)
    try:
        if numbering == NumberingMode.CONTINUE:
            cont_dir = Path(args.target) if mode == OutputMode.COPY else Path(args.folder)
            start = resolve_start_number(NumberingMode.CONTINUE, cont_dir)
        else:
            start = resolve_start_number(NumberingMode.REORDER, None, reorder_start=args.start)
        plan = build_plan(result.rows, result.tracks, result.matching.matches,
                          mode, start, args.target)
    except PlanError as exc:
        print("错误:", exc, file=sys.stderr)
        return 2
    if not plan:
        print("没有可执行项。", file=sys.stderr)
        return 2
    check = check_plan(plan, mode)
    numbering_text = "续接现有编号" if numbering == NumberingMode.CONTINUE else "忽略原编号，按图片顺序重新编号"
    print("\n执行计划（%s；%s；起始编号 %04d；共 %d 项）：" % (mode.value, numbering_text, start, len(plan)))
    for it in plan[:20]:
        print("  %04d  %s  →  %s" % (it.number, it.old_path.name, it.new_name))
    if len(plan) > 20:
        print("  ... 其余 %d 项省略" % (len(plan) - 20))
    if mode == OutputMode.COPY:
        target = Path(args.target)
        print("目标目录:", target)
        dups = find_existing_content_duplicates(plan)
        for d in dups:
            print("  重复内容提示: %s 与目标目录已有 %s 内容完全相同" % (d["new_name"], d["existing_name"]))
    for w in check.warnings[:5]:
        print("  警告:", w)
    if not check.ok:
        for e in check.errors:
            print("  预检错误:", e, file=sys.stderr)
        return 2
    if not args.yes:
        ans = input("确认执行以上计划？输入 y 确认: ").strip().lower()
        if ans not in ("y", "yes"):
            print("已取消，未修改任何文件。")
            return 1
    try:
        report = execute_plan(plan, mode, progress=None)
    except PlanError as exc:
        print("执行失败:", exc, file=sys.stderr)
        return 2
    print("\n执行完成：成功 %d，校验通过 %d，失败 %d。" % (
        len(report.succeeded), report.verified, len(report.failed)))
    for f in report.failed:
        print("  失败:", f)
    if args.json:
        _write_json(Path(args.json), {"report": report.to_dict(), "plan": [p.to_dict() for p in plan]})
    return 0 if not report.failed else 1


def cmd_diagnose(args) -> int:
    """Self-check useful for verifying a packaged executable in an offline VM."""
    lines = []
    try:
        import onnxruntime
        import PySide6
        from .paths import MODEL_FILES, models_dir
        lines.append("version=%s" % __version__)
        lines.append("python=%s" % sys.version.replace("\n", " "))
        lines.append("frozen=%s" % bool(getattr(sys, "frozen", False)))
        lines.append("onnxruntime=%s" % onnxruntime.__version__)
        lines.append("PySide6=%s" % PySide6.__version__)
        lines.append("models_dir=%s" % models_dir())
        missing = []
        for lang, (rec, keys) in MODEL_FILES.items():
            for rel in [rec] + ([keys] if keys else []):
                if not (models_dir() / rel).is_file():
                    missing.append(rel)
        lines.append("missing_models=%s" % (missing or "none"))
        if not args.no_ocr:
            from PIL import Image, ImageDraw, ImageFont
            import numpy as np
            from .ocr import LocalOCREngine
            img = Image.new("RGB", (900, 120), "white")
            d = ImageDraw.Draw(img)
            font_path = Path(r"C:\Windows\Fonts\arial.ttf")
            font = ImageFont.truetype(str(font_path), 52) if font_path.exists() else ImageFont.load_default()
            d.text((25, 25), "American Idiot", fill="black", font=font)
            eng = LocalOCREngine("en")
            res = eng.recognize(np.array(img))
            txt = " ".join(str(x[1]).strip() for x in res) if res else ""
            lines.append("ocr_probe=%r" % txt)
        if args.gui:
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            from PySide6.QtWidgets import QApplication
            from .gui.main import MainWindow
            app = QApplication.instance() or QApplication([sys.argv[0]])
            w = MainWindow()
            w.show()
            app.processEvents()
            lines.append("gui_window_created=%s" % (w.windowTitle() != ""))
            lines.append("gui_window_title=%s" % w.windowTitle())
            lines.append("gui_window_icon_loaded=%s" % (not w.windowIcon().isNull()))
            w.close()
            app.processEvents()
        lines.append("DIAGNOSE_OK")
    except Exception as exc:
        lines.append("DIAGNOSE_FAILED: %r" % exc)
        lines.append(traceback.format_exc())
    text = "\n".join(lines) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
    print(text)
    return 0 if "DIAGNOSE_OK" in lines else 1


def cmd_gui(args) -> int:
    from .gui.main import main as gui_main
    return gui_main(images=args.images, folder=args.folder)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="music-aligner", description="歌单截图识别与音乐文件编号工具（本地离线）")
    p.add_argument("--version", action="version", version="music-aligner " + __version__)
    sub = p.add_subparsers(dest="command")

    g = sub.add_parser("gui", help="启动图形界面")
    g.add_argument("--images", nargs="*", default=[])
    g.add_argument("--folder", default=None)
    g.set_defaults(func=cmd_gui)

    a = sub.add_parser("analyze", help="只识别和匹配，不修改文件")
    a.add_argument("images", nargs="+")
    a.add_argument("--folder", required=True)
    a.add_argument("--json", default=None)
    a.add_argument("--quiet", action="store_true")
    a.set_defaults(func=cmd_analyze)

    r = sub.add_parser("run", help="识别、匹配、生成编号并执行复制或原位改名")
    r.add_argument("images", nargs="+")
    r.add_argument("--folder", required=True, help="本地音乐源目录")
    r.add_argument("--mode", choices=["copy", "inplace"], required=True)
    r.add_argument("--target", default=None, help="复制模式的目标目录")
    r.add_argument("--numbering", choices=["reorder", "continue"], default="reorder",
                   help="reorder=忽略旧编号按图片顺序从 --start 重新编号；continue=续接目标目录/源目录现有最大编号+1（四位编号）")
    r.add_argument("--start", type=int, default=1, help="reorder 模式下的起始编号，默认 1（输出为四位编号）")
    r.add_argument("--yes", action="store_true", help="跳过交互确认")
    r.add_argument("--json", default=None)
    r.add_argument("--quiet", action="store_true")
    r.set_defaults(func=cmd_run)

    d = sub.add_parser("diagnose", help="诊断本地依赖与模型（打包后可离线自检）")
    d.add_argument("--out", default=None)
    d.add_argument("--no-ocr", action="store_true")
    d.add_argument("--gui", action="store_true", help="also construct the Qt window offscreen")
    d.set_defaults(func=cmd_diagnose)
    return p


def main(argv: list[str] | None = None) -> int:
    _utf8_console()
    argv = list(sys.argv[1:] if argv is None else argv)
    # When frozen as a windowed executable without arguments: open the GUI directly.
    if not argv and getattr(sys, "frozen", False):
        argv = ["gui"]
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    try:
        return int(args.func(args) or 0)
    except AnalysisError as exc:
        print("错误:", exc, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("已取消。", file=sys.stderr)
        return 130
    except Exception:
        print("未处理的错误:\n" + traceback.format_exc(), file=sys.stderr)
        return 1
