# -*- coding: utf-8 -*-
"""Numbering policy, preflight checks, duplicate-content warnings and execution."""
from __future__ import annotations

import os
import shutil
import uuid
from collections import Counter
from pathlib import Path
from typing import Callable, Optional, Sequence

from .models import (
    ExecutionReport,
    NumberingMode,
    OutputMode,
    PlanCheckResult,
    PlanItem,
    ReferenceRow,
    RowMatch,
    Track,
)

ProgressFn = Optional[Callable[[int, int, str], None]]


class PlanError(ValueError):
    """Invalid plan / numbering request."""


def resolve_start_number(
    numbering: NumberingMode | str,
    directory: Path | str | None,
    reorder_start: int = 1,
    digits: int = 4,
) -> int:
    """Resolve the first number for the numbering strategy.

    * REORDER: ignore old numbers completely; start from ``reorder_start`` (0001 by default)
      and follow the uploaded screenshot order.
    * CONTINUE: keep the current numbering scheme and continue after the largest existing
      3-digit prefix found in ``directory`` (max + 1).
    """
    from .library import max_existing_number

    if digits < 1:
        raise PlanError("编号位数必须大于 0")
    num = NumberingMode(numbering)
    if num == NumberingMode.CONTINUE:
        if directory is None:
            raise PlanError("续接现有编号需要先确认目录")
        start = max_existing_number(directory) + 1
        if start > 10 ** digits - 1:
            raise PlanError("目录中现有最大 %d 位编号已是 %d，无法继续使用四位编号。" % (digits, start - 1))
        return start
    try:
        start = int(reorder_start)
    except Exception as exc:
        raise PlanError("起始编号必须是整数") from exc
    if start < 0:
        raise PlanError("起始编号不能为负数")
    return start


def _norm(path: Path | str) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def build_plan(
    rows: Sequence[ReferenceRow],
    tracks: Sequence[Track],
    matches: Sequence[RowMatch],
    mode: OutputMode | str,
    start_number: int,
    target_dir: Path | str | None = None,
    digits: int = 4,
) -> list[PlanItem]:
    """Create the ordered rename/copy plan.

    Rows with no track (image has song, local missing, or user skipped) are
    skipped without consuming a number, so existing files stay contiguous.
    """
    mode = OutputMode(mode)
    if digits < 1:
        raise PlanError("编号位数必须大于 0")
    try:
        start_number = int(start_number)
    except Exception as exc:
        raise PlanError("起始编号必须是整数") from exc
    if start_number < 0:
        raise PlanError("起始编号不能为负数")
    if mode == OutputMode.COPY and target_dir is None:
        raise PlanError("复制模式需要指定目标目录")
    target = Path(target_dir) if target_dir is not None else None

    by_row = {m.row_index: m for m in matches}
    used: set[int] = set()
    plan: list[PlanItem] = []
    number = start_number
    for row in sorted(rows, key=lambda r: r.index):
        m = by_row.get(row.index)
        if m is None or m.track_index is None:
            continue
        j = m.track_index
        if j < 0 or j >= len(tracks):
            raise PlanError("匹配结果引用了不存在的文件: %s" % j)
        if j in used:
            raise PlanError("同一个音乐文件被分配给多行: %s" % tracks[j].filename)
        used.add(j)
        track = tracks[j]
        if number > (10 ** digits - 1):
            raise PlanError("%d 位编号已用尽（当前编号 %d）" % (digits, number))
        new_name = f"{number:0{digits}d} {track.base_name}"
        old_path = Path(track.path)
        if mode == OutputMode.INPLACE:
            dest_dir = old_path.parent
            action = "rename"
            noop = old_path.name == new_name
        else:
            assert target is not None
            dest_dir = target
            action = "copy"
            noop = False
        new_path = dest_dir / new_name
        plan.append(
            PlanItem(
                row_index=row.index,
                track_index=j,
                number=number,
                image_index=row.image_index,
                row_in_image=row.row_in_image,
                title=row.title,
                artist=row.artist,
                matched_filename=track.filename,
                old_path=old_path,
                new_name=new_name,
                new_path=new_path,
                action=action,
                noop=noop,
            )
        )
        number += 1
    return plan


def check_plan(plan: Sequence[PlanItem], mode: OutputMode | str) -> PlanCheckResult:
    """Preflight: missing sources, target collisions, duplicate destinations."""
    mode = OutputMode(mode)
    res = PlanCheckResult()
    if not plan:
        res.errors.append("没有可执行的匹配项：请先完成匹配或人工选择至少一行。")
        return res

    # duplicate destination names (Windows paths are case-insensitive)
    name_counts: Counter[str] = Counter()
    for it in plan:
        key = _norm(it.new_path)
        name_counts[key] += 1
    for it in plan:
        if name_counts[_norm(it.new_path)] > 1:
            msg = "多个来源会生成相同的目标文件名: %s" % it.new_name
            if msg not in res.errors:
                res.errors.append(msg)

    old_keys = {_norm(it.old_path): it for it in plan if it.action == "rename"}
    for it in plan:
        old, new = it.old_path, it.new_path
        if not old.is_file():
            res.errors.append("源文件不存在或不是文件: %s" % old)
            continue
        if mode == OutputMode.COPY:
            if new.exists() or new.is_symlink():
                res.errors.append("目标位置已存在，复制模式不会覆盖: %s" % new)
            parent = new.parent
            if parent.exists() and not parent.is_dir():
                res.errors.append("目标路径不是目录: %s" % parent)
            elif not parent.exists():
                res.warnings.append("目标目录尚不存在，执行时将创建: %s" % parent)
        else:
            if it.noop:
                continue
            if new.exists() or new.is_symlink():
                nk = _norm(new)
                if nk in old_keys and _norm(old_keys[nk].old_path) != _norm(old):
                    # Another planned file currently has this name: temp-name staging solves it.
                    res.needs_staging = True
                elif nk == _norm(old):
                    continue
                else:
                    res.errors.append("目标名称已被不在计划中的文件占用: %s" % new)
    return res


def sha256_file(path: Path | str, chunk_size: int = 1 << 20) -> str:
    import hashlib

    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def find_existing_content_duplicates(plan: Sequence[PlanItem]) -> list[dict]:
    """For a copy plan, find planned copies whose content equals an existing file in the target dir.

    Only files whose size matches one of the planned sources are hashed, which keeps
    the preflight fast for large music libraries.
    """
    items = [it for it in plan if it.action == "copy"]
    if not items:
        return []
    src_info: dict[str, tuple[Path, str]] = {}
    size_set: set[int] = set()
    for it in items:
        try:
            size_set.add(it.old_path.stat().st_size)
        except OSError:
            continue
    target_dir = items[0].new_path.parent
    existing: dict[str, tuple[str, str]] = {}  # hash -> (existing_name, size)
    try:
        candidates = [p for p in target_dir.iterdir() if p.is_file()]
    except OSError:
        candidates = []
    planned_destinations = {_norm(it.new_path) for it in items}
    for p in candidates:
        try:
            st = p.stat()
        except OSError:
            continue
        if st.st_size not in size_set:
            continue
        if _norm(p) in planned_destinations:
            continue
        try:
            h = sha256_file(p)
        except OSError:
            continue
        existing.setdefault(h, (p.name, st.st_size))

    duplicates: list[dict] = []
    for it in items:
        try:
            st = it.old_path.stat()
            if st.st_size not in size_set:
                continue
            h = sha256_file(it.old_path)
        except OSError:
            continue
        hit = existing.get(h)
        if hit is not None and hit[1] == st.st_size:
            duplicates.append({
                "new_name": it.new_name,
                "source_name": it.old_path.name,
                "existing_name": hit[0],
            })
    return duplicates


def _move_to_temp(path: Path) -> Path:
    for _ in range(100):
        tmp = path.with_name(".%s.aligner-tmp-%s" % (path.name, uuid.uuid4().hex[:10]))
        if not tmp.exists():
            path.rename(tmp)
            return tmp
    raise FileExistsError("无法为临时文件名找到可用名称")


def execute_plan(
    plan: Sequence[PlanItem],
    mode: OutputMode | str,
    progress: ProgressFn = None,
    directory: str | None = None,
) -> ExecutionReport:
    """Execute a validated plan. No rollback / undo is implemented (per product decision).

    Copy mode: source files untouched, numbered copies are created and SHA-256 verified.
    In-place mode: original filenames are replaced by numbered names; audio bytes are not rewritten.
    On error processing stops and the report lists succeeded / failed items.
    """
    mode = OutputMode(mode)
    if not plan:
        raise PlanError("空计划")
    check = check_plan(plan, mode)
    if not check.ok:
        raise PlanError("预检未通过:\n" + "\n".join(check.errors))
    total = len(plan)
    report = ExecutionReport(mode=mode.value, directory=directory or str(plan[0].new_path.parent), total=total)

    def tick(done: int, msg: str) -> None:
        if progress:
            progress(done, total, msg)

    if mode == OutputMode.COPY:
        # Create target directories first (the target may be a brand new folder).
        for it in plan:
            try:
                it.new_path.parent.mkdir(parents=True, exist_ok=True)
            except Exception as exc:
                report.failed.append({"old": str(it.old_path), "new": str(it.new_path), "error": str(exc)})
                raise PlanError(str(exc)) from exc
        for i, it in enumerate(plan, 1):
            try:
                if it.new_path.exists():
                    raise FileExistsError(str(it.new_path))
                src_hash = sha256_file(it.old_path)
                shutil.copy2(it.old_path, it.new_path)
                dst_hash = sha256_file(it.new_path)
                if dst_hash != src_hash:
                    raise IOError("复制后 SHA-256 校验不一致: %s" % it.new_path)
                report.succeeded.append(it.new_name)
                report.verified += 1
                tick(i, "已复制 %d/%d: %s" % (i, total, it.new_name))
            except Exception as exc:
                report.failed.append({"old": str(it.old_path), "new": str(it.new_path), "error": str(exc)})
                break
        return report

    # ---------------- in-place rename ----------------
    changes = [it for it in plan if not it.noop]
    noops = [it for it in plan if it.noop]
    report.skipped = [it.new_name for it in noops]
    before: dict[int, tuple[str, int]] = {}
    for it in changes:
        st = it.old_path.stat()
        before[it.track_index] = (sha256_file(it.old_path), st.st_size)

    if check.needs_staging:
        # Resolve swaps/cycles by staging every changing file under a unique temporary name.
        temps: list[tuple[PlanItem, Path]] = []
        try:
            for it in changes:
                temps.append((it, _move_to_temp(it.old_path)))
        except Exception as exc:
            report.failed.append({"old": "", "new": "", "error": "临时改名阶段失败: %s" % exc})
            return report
        for i, (it, tmp) in enumerate(temps, 1):
            try:
                if it.new_path.exists():
                    raise FileExistsError(str(it.new_path))
                tmp.rename(it.new_path)
                digest = sha256_file(it.new_path)
                if digest != before[it.track_index][0]:
                    raise IOError("改名后 SHA-256 校验不一致: %s" % it.new_path)
                report.succeeded.append(it.new_name)
                report.verified += 1
                tick(i, "已改名 %d/%d: %s" % (i, total, it.new_name))
            except Exception as exc:
                report.failed.append({"old": str(tmp), "new": str(it.new_path), "error": str(exc)})
                break
        return report

    for i, it in enumerate(changes, 1):
        try:
            it.old_path.rename(it.new_path)
            digest = sha256_file(it.new_path)
            if digest != before[it.track_index][0]:
                raise IOError("改名后 SHA-256 校验不一致: %s" % it.new_path)
            report.succeeded.append(it.new_name)
            report.verified += 1
            tick(i, "已改名 %d/%d: %s" % (i, total, it.new_name))
        except Exception as exc:
            report.failed.append({"old": str(it.old_path), "new": str(it.new_path), "error": str(exc)})
            break
    return report
