# -*- coding: utf-8 -*-
from pathlib import Path

import pytest

from music_aligner.library import scan_library
from music_aligner.models import ReferenceRow, RowMatch, NumberingMode, OutputMode
from music_aligner.planning import (
    PlanError, build_plan, check_plan, execute_plan,
    find_existing_content_duplicates, resolve_start_number, sha256_file,
)


def _row(i, title="Song", artist="Artist"):
    return ReferenceRow(index=i, image_index=0, image_path="x.png", row_in_image=i + 1,
                        anchor_y=0, row_top=0, row_bottom=0, title=title, artist=artist)


def _write(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def test_build_plan_skips_missing_rows_and_outputs_four_digits(tmp_path):
    _write(tmp_path / "Alpha - One.mp3", b"A1")
    _write(tmp_path / "Beta - Two.mp3", b"B2")
    _write(tmp_path / "Gamma - Three.mp3", b"C3")
    tracks = scan_library(tmp_path, read_metadata=False)
    rows = [_row(0), _row(1), _row(2), _row(3)]
    matches = [RowMatch(0, 0, status="auto"), RowMatch(1, None, status="missing"),
               RowMatch(2, 1, status="auto"), RowMatch(3, 2, status="review")]
    plan = build_plan(rows, tracks, matches, OutputMode.INPLACE, 5, target_dir=None)
    assert [p.number for p in plan] == [5, 6, 7]
    assert [p.old_path.name for p in plan] == [tracks[i].filename for i in (0, 1, 2)]
    assert [p.new_name for p in plan] == [
        "0005 Alpha - One.mp3", "0006 Beta - Two.mp3", "0007 Gamma - Three.mp3"]
    assert all(p.action == "rename" and p.new_path.parent == tmp_path for p in plan)


def test_resolve_start_number_reorder_vs_continue(tmp_path):
    d = tmp_path / "library"; d.mkdir()
    _write(d / "0001 New - One.mp3", b"1")
    _write(d / "0295 New - Other.mp3", b"2")
    _write(d / "001 Old - LegacyThreeDigit.mp3", b"legacy")
    _write(d / "unnumbered.mp3", b"3")
    # Continue existing numbering: largest existing prefix + 1 (four-digit and legacy three-digit are both read).
    assert resolve_start_number(NumberingMode.CONTINUE, d) == 296
    assert resolve_start_number("continue", d) == 296
    # Ignore old numbers completely: restart from 0001 (or explicit reorder start).
    assert resolve_start_number(NumberingMode.REORDER, d) == 1
    assert resolve_start_number("reorder", d, reorder_start=12) == 12
    empty = tmp_path / "empty"; empty.mkdir()
    assert resolve_start_number("continue", empty) == 1
    full = tmp_path / "full"; full.mkdir()
    _write(full / "9999 Max - Track.mp3", b"x")
    with pytest.raises(PlanError):
        resolve_start_number("continue", full)


def test_continue_also_reads_legacy_three_digit_library(tmp_path):
    d = tmp_path / "legacy"; d.mkdir()
    _write(d / "001 Old - One.mp3", b"1")
    _write(d / "295 Old - Other.mp3", b"2")
    assert resolve_start_number("continue", d) == 296
    # new output names are always zero-padded to four digits
    tracks = scan_library(d, read_metadata=False)
    plan = build_plan([_row(0)], tracks, [RowMatch(0, tracks[1].index)],
                      OutputMode.INPLACE, resolve_start_number("continue", d))
    assert [p.new_name for p in plan] == ["0296 Old - Other.mp3"]


def test_reorder_ignores_existing_prefixes_and_follows_reference_order(tmp_path):
    _write(tmp_path / "005 Alpha - One.mp3", b"A")
    _write(tmp_path / "009 Beta - Two.mp3", b"B")
    tracks = scan_library(tmp_path, read_metadata=False)  # Alpha idx0, Beta idx1
    rows = [_row(0), _row(1)]
    # reference image order: Beta first, then Alpha -> ignore 005/009 and number from 0001
    start = resolve_start_number("reorder", tmp_path)
    plan = build_plan(rows, tracks, [RowMatch(0, 1), RowMatch(1, 0)], OutputMode.INPLACE, start)
    assert [p.number for p in plan] == [1, 2]
    assert [p.new_name for p in plan] == ["0001 Beta - Two.mp3", "0002 Alpha - One.mp3"]
    assert check_plan(plan, OutputMode.INPLACE).needs_staging is False
    rep = execute_plan(plan, OutputMode.INPLACE)
    assert rep.failed == [] and rep.verified == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "0001 Beta - Two.mp3", "0002 Alpha - One.mp3"]


def test_build_plan_copy_mode_requires_target():
    with pytest.raises(PlanError):
        build_plan([], [], [], OutputMode.COPY, 1, None)


def test_copy_mode_creates_four_digit_numbered_copies_and_leaves_originals(tmp_path):
    src = tmp_path / "src"; out = tmp_path / "out"
    src.mkdir()
    originals = {
        "Eagles - Hotel California.kgg.m4a": b"hotel-bytes",
        "iroha - 炉心融解.mp3": b"heart-bytes",
        "Green Day - American Idiot.kgg.m4a": b"idiot-bytes",
    }
    for n, b in originals.items():
        _write(src / n, b)
    tracks = scan_library(src, read_metadata=False)
    rows = [_row(i) for i in range(3)]
    # desired order: Green Day, iroha, Eagles
    by_title = {t.title: t.index for t in tracks}
    matches = [RowMatch(0, by_title["American Idiot"], status="auto"),
               RowMatch(1, by_title["炉心融解"], status="auto"),
               RowMatch(2, by_title["Hotel California"], status="auto")]
    plan = build_plan(rows, tracks, matches, OutputMode.COPY, 1, out)
    assert [p.new_name for p in plan] == [
        "0001 Green Day - American Idiot.kgg.m4a",
        "0002 iroha - 炉心融解.mp3",
        "0003 Eagles - Hotel California.kgg.m4a",
    ]
    check = check_plan(plan, OutputMode.COPY)
    assert check.ok
    report = execute_plan(plan, OutputMode.COPY)
    assert report.failed == [] and report.verified == 3 and len(report.succeeded) == 3
    # originals untouched
    assert sorted(p.name for p in src.iterdir()) == sorted(originals)
    for n, b in originals.items():
        assert (src / n).read_bytes() == b
    assert sorted(p.name for p in out.iterdir()) == sorted(p.new_name for p in plan)
    for p in plan:
        assert p.old_path.read_bytes() == p.new_path.read_bytes()


def test_inplace_cycle_uses_staging_and_replaces_old_names(tmp_path):
    # Two duplicate copies of the same song with old prefixes 0001/0002. A row order that wants to
    # swap their number prefixes creates a destination cycle that needs temporary names.
    _write(tmp_path / "0001 A - One.mp3", b"content-old-0001")
    _write(tmp_path / "0002 A - One.mp3", b"content-old-0002")
    tracks = scan_library(tmp_path, read_metadata=False)  # old0001 idx0, old0002 idx1
    rows = [_row(0), _row(1)]
    matches = [RowMatch(0, 1, status="auto"), RowMatch(1, 0, status="auto")]
    plan = build_plan(rows, tracks, matches, OutputMode.INPLACE, 1)
    assert [p.new_name for p in plan] == ["0001 A - One.mp3", "0002 A - One.mp3"]
    assert all(not p.noop for p in plan)
    check = check_plan(plan, OutputMode.INPLACE)
    assert check.ok and check.needs_staging
    report = execute_plan(plan, OutputMode.INPLACE)
    assert report.failed == [] and report.verified == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == ["0001 A - One.mp3", "0002 A - One.mp3"]
    assert (tmp_path / "0001 A - One.mp3").read_bytes() == b"content-old-0002"
    assert (tmp_path / "0002 A - One.mp3").read_bytes() == b"content-old-0001"
    assert not any("aligner-tmp" in p.name for p in tmp_path.iterdir())


def test_inplace_direct_rename_without_conflict_and_noop(tmp_path):
    _write(tmp_path / "0001 Alpha - One.mp3", b"A")
    _write(tmp_path / "0002 Beta - Two.mp3", b"B")
    tracks = scan_library(tmp_path, read_metadata=False)
    rows = [_row(0), _row(1)]
    # both already have the final four-digit names -> both noop
    plan_noop = build_plan(rows, tracks, [RowMatch(0, 0), RowMatch(1, 1)], OutputMode.INPLACE, 1)
    chk = check_plan(plan_noop, OutputMode.INPLACE)
    assert chk.ok and not chk.needs_staging and all(p.noop for p in plan_noop)
    rep = execute_plan(plan_noop, OutputMode.INPLACE)
    assert rep.succeeded == [] and len(rep.skipped) == 2
    plan_direct = build_plan(rows, tracks, [RowMatch(0, 0), RowMatch(1, 1)], OutputMode.INPLACE, 5)
    chk = check_plan(plan_direct, OutputMode.INPLACE)
    assert chk.ok and not chk.needs_staging
    rep = execute_plan(plan_direct, OutputMode.INPLACE)
    assert rep.failed == [] and rep.verified == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == ["0005 Alpha - One.mp3", "0006 Beta - Two.mp3"]


def test_collision_preflight(tmp_path):
    src = tmp_path / "src"; out = tmp_path / "out"; out.mkdir()
    _write(src / "A - One.mp3", b"A")
    tracks = scan_library(src, read_metadata=False)
    _write(out / "0001 A - One.mp3", b"existing unrelated")
    plan = build_plan([_row(0)], tracks, [RowMatch(0, 0)], OutputMode.COPY, 1, out)
    chk = check_plan(plan, OutputMode.COPY)
    assert not chk.ok and any("已存在" in e for e in chk.errors)
    with pytest.raises(PlanError):
        execute_plan(plan, OutputMode.COPY)
    assert (out / "0001 A - One.mp3").read_bytes() == b"existing unrelated"
    # In-place: unrelated file occupying target name is an error, never overwritten silently.
    src2 = tmp_path / "src2"
    _write(src2 / "0001 A - One.mp3", b"unrelated existing file with target name")
    _write(src2 / "A - One.mp3", b"A")
    tracks2 = scan_library(src2, read_metadata=False)
    one_idx = next(t.index for t in tracks2 if t.filename == "A - One.mp3")
    plan2 = build_plan([_row(0)], tracks2, [RowMatch(0, one_idx)], OutputMode.INPLACE, 1)
    chk2 = check_plan(plan2, OutputMode.INPLACE)
    assert not chk2.ok
    assert (src2 / "0001 A - One.mp3").read_bytes() == b"unrelated existing file with target name"


def test_duplicate_content_warning_against_target(tmp_path):
    src = tmp_path / "src"; out = tmp_path / "out"
    _write(src / "A - One.mp3", b"same-content")
    _write(src / "B - Two.mp3", b"other-content")
    _write(out / "existing.mp3", b"same-content")
    tracks = scan_library(src, read_metadata=False)
    plan = build_plan([_row(0), _row(1)], tracks, [RowMatch(0, 0), RowMatch(1, 1)], OutputMode.COPY, 1, out)
    dups = find_existing_content_duplicates(plan)
    assert len(dups) == 1
    assert dups[0]["new_name"] == "0001 A - One.mp3"
    assert dups[0]["existing_name"] == "existing.mp3"
    assert check_plan(plan, OutputMode.COPY).ok  # warning only; name does not collide


def test_digit_overflow_with_real_tracks(tmp_path):
    _write(tmp_path / "A - One.mp3", b"A")
    _write(tmp_path / "B - Two.mp3", b"B")
    tracks = scan_library(tmp_path, read_metadata=False)
    with pytest.raises(PlanError):
        build_plan([_row(0), _row(1)], tracks, [RowMatch(0, 0), RowMatch(1, 1)], OutputMode.INPLACE, 9999)
