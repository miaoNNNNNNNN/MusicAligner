# -*- coding: utf-8 -*-
from pathlib import Path

import pytest

from music_aligner.matching import assign_matches
from music_aligner.models import OutputMode
from music_aligner.pipeline import analyze_screenshots
from music_aligner.planning import build_plan, check_plan, execute_plan
from music_aligner.vision import analyze_layout

from synthetic import make_list_image

ROWS6 = [
    ("American Idiot", "Green Day"),
    ("炉心融解", "iroha"),
    ("彷徨い酔い温度", "ずっと真夜中でいいのに。"),
    ("Hotel California", "Eagles"),
    ("告死鸟", "ilem"),
    ("青い春と西の空", "結束バンド"),
]


def _dummy_audio(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def test_layout_always_uses_generic_model_without_template_notice(tmp_path):
    # Both a QQ-like pitch and a different pitch are handled by the same generic extractor.
    img_a = make_list_image(tmp_path / "a.png", ROWS6[:3], pitch=174)
    lay = analyze_layout(img_a)
    assert lay.mode == "generic"
    assert len(lay.anchors) == 3 and lay.notices == []
    assert not hasattr(lay, "template_name")

    img_b = make_list_image(tmp_path / "b.png", ROWS6[:2], pitch=146)
    lay2 = analyze_layout(img_b)
    assert lay2.mode == "generic"
    assert len(lay2.anchors) == 2
    assert lay2.notices == []


@pytest.mark.slow
def test_end_to_end_multilingual_ocr_matching_and_copy(tmp_path):
    img = make_list_image(tmp_path / "list.png", ROWS6)
    music = tmp_path / "music"
    originals = {
        "Green Day - American Idiot (Explicit).kgg.m4a": b"green-day-bytes",
        "iroha - 炉心融解.mp3": b"iroha-bytes",
        "ずっと真夜中でいいのに。 - 彷徨い酔い温度 (彷徨迷醉温度).kgg.m4a": b"zutomayo-bytes",
        "Eagles - Hotel California.kgg.m4a": b"hotel-bytes",
        "ilem - 告死鸟.mp3": b"ilem-bytes",
        "Eagles - Take It Easy.kgg.m4a": b"unused-extra-bytes",
    }
    for n, b in originals.items():
        _dummy_audio(music / n, b)

    progress_events: list[tuple[str, int]] = []
    result = analyze_screenshots([img], music, progress=lambda m, p: progress_events.append((m, p)))
    assert len(result.rows) == 6
    assert progress_events and progress_events[-1][1] == 100
    assert result.layouts[0].mode == "generic"
    assert result.notices == []

    titles = [t.title for t in result.tracks]
    idx = {title: i for i, title in enumerate(titles)}
    got = [m.track_index for m in result.matching.matches]
    assert got == [
        idx["American Idiot (Explicit)"],
        idx["炉心融解"],
        idx["彷徨い酔い温度 (彷徨迷醉温度)"],
        idx["Hotel California"],
        idx["告死鸟"],
        None,
    ]
    assert all(m.status == "auto" for m in result.matching.matches[:5])
    assert result.matching.matches[5].status == "missing"
    assert result.matching.extras == [idx["Take It Easy"]]
    # Display title is refined to the OCR candidate agreeing with the matched file.
    assert "American Idiot" in result.rows[0].title
    assert "炉心融解" in result.rows[1].title
    assert "彷徨い酔い温度" in result.rows[2].title

    out = tmp_path / "numbered_output"
    plan = build_plan(result.rows, result.tracks, result.matching.matches,
                      OutputMode.COPY, 296, out)
    assert [p.number for p in plan] == [296, 297, 298, 299, 300]
    assert [p.new_name for p in plan] == [
        "0296 Green Day - American Idiot (Explicit).kgg.m4a",
        "0297 iroha - 炉心融解.mp3",
        "0298 ずっと真夜中でいいのに。 - 彷徨い酔い温度 (彷徨迷醉温度).kgg.m4a",
        "0299 Eagles - Hotel California.kgg.m4a",
        "0300 ilem - 告死鸟.mp3",
    ]
    chk = check_plan(plan, OutputMode.COPY)
    assert chk.ok
    report = execute_plan(plan, OutputMode.COPY)
    assert report.failed == [] and report.verified == 5
    assert (out / "0296 Green Day - American Idiot (Explicit).kgg.m4a").read_bytes() == b"green-day-bytes"
    assert (out / "0298 ずっと真夜中でいいのに。 - 彷徨い酔い温度 (彷徨迷醉温度).kgg.m4a").read_bytes() == b"zutomayo-bytes"
    # Original files were only read, never renamed or changed by copy mode.
    assert sorted(p.name for p in music.iterdir()) == sorted(originals)
    for n, b in originals.items():
        assert (music / n).read_bytes() == b


@pytest.mark.slow
def test_end_to_end_inplace_renumber_reorders_existing_files(tmp_path):
    # Local files initially unordered and unnumbered; reference image supplies the desired order.
    img = make_list_image(tmp_path / "list.png", ROWS6[:4])
    music = tmp_path / "music"
    originals = {
        "Eagles - Hotel California.kgg.m4a": b"hotel",
        "iroha - 炉心融解.mp3": b"iroha",
        "Green Day - American Idiot (Explicit).kgg.m4a": b"greenday",
        "ずっと真夜中でいいのに。 - 彷徨い酔い温度 (彷徨迷醉温度).kgg.m4a": b"zutomayo",
    }
    for n, b in originals.items():
        _dummy_audio(music / n, b)

    result = analyze_screenshots([img], music)
    assert len(result.rows) == 4
    assert all(m.status == "auto" for m in result.matching.matches)
    plan = build_plan(result.rows, result.tracks, result.matching.matches, OutputMode.INPLACE, 1)
    assert [p.new_name for p in plan] == [
        "0001 Green Day - American Idiot (Explicit).kgg.m4a",
        "0002 iroha - 炉心融解.mp3",
        "0003 ずっと真夜中でいいのに。 - 彷徨い酔い温度 (彷徨迷醉温度).kgg.m4a",
        "0004 Eagles - Hotel California.kgg.m4a",
    ]
    chk = check_plan(plan, OutputMode.INPLACE)
    assert chk.ok
    report = execute_plan(plan, OutputMode.INPLACE)
    assert report.failed == [] and report.verified == 4
    assert sorted(p.name for p in music.iterdir()) == sorted(p.new_name for p in plan)
    assert (music / "0001 Green Day - American Idiot (Explicit).kgg.m4a").read_bytes() == b"greenday"
    assert (music / "0004 Eagles - Hotel California.kgg.m4a").read_bytes() == b"hotel"
