# -*- coding: utf-8 -*-
"""End-to-end read-only pipeline: screenshots -> ReferenceRows -> Track scan -> matches."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional, Sequence

from .library import scan_library
from .matching import MatchingResult, assign_matches
from .models import ReferenceRow, Track
from .normalize import artist_similarity, title_similarity
from .ocr import OCR_LANGUAGES, TILE_ROWS, recognize_rows
from .vision import LayoutResult, analyze_layout

ProgressFn = Optional[Callable[[str, int], None]]


class AnalysisError(RuntimeError):
    pass


@dataclass
class AnalysisResult:
    images: list[Path]
    source_folder: Path
    rows: list[ReferenceRow]
    tracks: list[Track]
    matching: MatchingResult
    layouts: list[LayoutResult] = field(default_factory=list)
    notices: list[str] = field(default_factory=list)
    engines: tuple[str, ...] = OCR_LANGUAGES


def _refine_display(rows: Sequence[ReferenceRow], tracks: Sequence[Track], matching: MatchingResult) -> None:
    """After matching, show on screen the OCR variant that best agrees with the chosen file."""
    for m in matching.matches:
        if m.track_index is None:
            continue
        row = rows[m.row_index]
        tr = tracks[m.track_index]
        if row.title_variants:
            wanted = [row.title, *row.title_variants]
            best_t = max(wanted, key=lambda v: title_similarity(v, tr.title) if v else -1)
            if best_t:
                row.title = best_t
        if row.artist_variants:
            wanted = [row.artist, *row.artist_variants]
            best_a = max(wanted, key=lambda v: artist_similarity(v, tr.artist) if v else -1)
            if best_a:
                row.artist = best_a


def analyze_screenshots(
    images: Sequence[Path | str],
    music_folder: Path | str,
    *,
    engines: Sequence[str] = OCR_LANGUAGES,
    progress: ProgressFn = None,
) -> AnalysisResult:
    """Read-only analysis. Never modifies the music folder."""
    def emit(msg: str, pct: int) -> None:
        if progress:
            progress(msg, max(0, min(100, int(pct))))

    image_paths = [Path(p) for p in images]
    if not image_paths:
        raise AnalysisError("请先添加至少一张参考截图。")
    for p in image_paths:
        if not p.is_file():
            raise AnalysisError("参考截图不存在: %s" % p)
    folder = Path(music_folder)
    if not folder.is_dir():
        raise AnalysisError("音乐目录不存在: %s" % folder)

    emit("正在扫描音乐目录...", 1)
    tracks = scan_library(folder)
    if not tracks:
        raise AnalysisError("所选目录中没有找到受支持的音乐文件: %s" % folder)

    emit("正在分析截图版面...", 4)
    layouts: list[LayoutResult] = []
    notices: list[str] = []
    for i, img in enumerate(image_paths):
        try:
            layout = analyze_layout(img)
        except Exception as exc:
            raise AnalysisError("无法读取截图 %s: %s" % (img.name, exc)) from exc
        layouts.append(layout)
        for msg in layout.notices:
            notices.append("图片%d：%s" % (i + 1, msg))
        if not layout.anchors:
            raise AnalysisError(
                "未能在图片 %s 中定位到歌曲行。请确认截图只包含裁切后的歌曲列表，"
                "且标题清晰可见。" % img.name
            )

    total_tiles = sum(math.ceil(len(l.anchors) / TILE_ROWS) * len(engines) for l in layouts)
    done_before = 0
    all_rows: list[ReferenceRow] = []
    for i, (img, layout) in enumerate(zip(image_paths, layouts)):
        emit("正在识别图片 %d/%d（%s，%d 行）..." % (i + 1, len(image_paths), layout.mode, len(layout.anchors)), 6)

        def row_progress(done: int, total: int, message: str, done_before=done_before, i=i) -> None:
            overall_done = done_before + done
            pct = 8 + int(84 * overall_done / max(1, total_tiles))
            emit("图片 %d/%d · %s" % (i + 1, len(image_paths), message), pct)

        rows_img = recognize_rows(
            img, layout, image_index=i, start_index=len(all_rows),
            engines=engines, progress=row_progress,
        )
        all_rows.extend(rows_img)
        done_before += math.ceil(len(layout.anchors) / TILE_ROWS) * len(engines)

    emit("正在匹配本地歌曲...", 94)
    matching = assign_matches(all_rows, tracks)
    _refine_display(all_rows, tracks, matching)
    emit("分析完成。", 100)
    return AnalysisResult(images=image_paths, source_folder=folder, rows=all_rows, tracks=tracks,
                          matching=matching, layouts=layouts, notices=notices,
                          engines=tuple(engines))
