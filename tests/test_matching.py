# -*- coding: utf-8 -*-
from pathlib import Path

from music_aligner.library import scan_library
from music_aligner.matching import assign_matches, manual_match_for_row
from music_aligner.models import ReferenceRow


def _track(tmp_path: Path, name: str):
    (tmp_path / name).write_bytes(b"dummy audio bytes")
    return next(t for t in scan_library(tmp_path, read_metadata=False) if t.filename == name)


def _row(i: int, title: str, artist: str, more_titles=(), more_artists=()):
    tv = list(dict.fromkeys([title, *more_titles])) if title else list(more_titles)
    av = list(dict.fromkeys([artist, *more_artists])) if artist else list(more_artists)
    return ReferenceRow(index=i, image_index=0, image_path="x.png", row_in_image=i + 1,
                        anchor_y=0, row_top=0, row_bottom=0, title=title, artist=artist,
                        confidence=0.99, title_variants=tv, artist_variants=av)


def test_exact_multilingual_matching(tmp_path):
    names = [
        "Green Day - American Idiot (Explicit).kgg.m4a",
        "iroha - 炉心融解.mp3",
        "ずっと真夜中でいいのに。 - 彷徨い酔い温度 (彷徨迷醉温度).kgg.m4a",
        "Eagles - Hotel California.kgg.m4a",
    ]
    tracks = [ _track(tmp_path, n) for n in names ]
    rows = [
        _row(0, "American Idiot", "Green Day"),
        _row(1, "炉心融解", "iroha"),
        _row(2, "彷徨い酔い温度 (彷徨迷醉温度)", "ずっと真夜中でいいのに。"),
        _row(3, "Hotel California", "Eagles"),
    ]
    mr = assign_matches(rows, tracks)
    assert [m.track_index for m in mr.matches] == [0, 1, 2, 3]
    assert all(m.status == "auto" for m in mr.matches)
    assert mr.extras == []


def test_variants_used_when_primary_ocr_is_wrong_language(tmp_path):
    # The Chinese OCR model can produce garbage for a kana title; the Japanese candidate must be scored too.
    _track(tmp_path, "ずっと真夜中でいいのに。 - 彷徨い酔い温度 (彷徨迷醉温度).kgg.m4a")
    r = _row(0, "yPc$#4", "g#TllOlE.", more_titles=["彷徨い酔い温度"], more_artists=["ずっと真夜中でいいのに。"])
    mr = assign_matches([r], scan_library(tmp_path, read_metadata=False))
    assert mr.matches[0].track_index == 0
    assert mr.matches[0].status == "auto"


def test_remix_and_plain_versions_are_not_swapped(tmp_path):
    _track(tmp_path, "DECO#27 - モニタリング (Monitoring).mp3")
    _track(tmp_path, "DECO#27 - モニタリング (Monitoring)(Best Friend Remix).mp3")
    rows = [
        _row(0, "モニタリング (Monitoring)(Best Friend Remix)", "DECO*27"),
        _row(1, "モニタリング (Monitoring)", "DECO*27"),
    ]
    mr = assign_matches(rows, scan_library(tmp_path, read_metadata=False))
    # "(" sorts before ".", so the Best Friend Remix file is track 0 and the plain one track 1.
    assert [m.track_index for m in mr.matches] == [0, 1]
    assert all(m.status == "auto" for m in mr.matches)


def test_same_title_different_artist_uses_artist(tmp_path):
    _track(tmp_path, "三无Marblue - 神のまにまに (神的随波逐流).mp3")
    _track(tmp_path, "初音ミク、天馬司、鳳えむ、草薙寧々、神代類 - 神のまにまに (神的随波逐流).mp3")
    rows = [
        _row(0, "神のまにまに (神的随波逐流)", "初音ミク、天馬司、鳳えむ、草薙寧々、神代類"),
        _row(1, "神のまにまに (神的随波逐流)", "三无Marblue"),
    ]
    mr = assign_matches(rows, scan_library(tmp_path, read_metadata=False))
    assert [m.track_index for m in mr.matches] == [1, 0]
    assert all(m.status == "auto" for m in mr.matches)


def test_missing_row_and_extra_track(tmp_path):
    _track(tmp_path, "Green Day - American Idiot (Explicit).kgg.m4a")
    _track(tmp_path, "Eagles - Hotel California.kgg.m4a")
    rows = [
        _row(0, "American Idiot", "Green Day"),
        _row(1, "zzqx不存在的神秘歌曲", "NobodyAtAllXYZ"),
        _row(2, "Hotel California", "Eagles"),
    ]
    mr = assign_matches(rows, scan_library(tmp_path, read_metadata=False))
    # Files sort by name: Eagles (Hotel California) is track 0, Green Day is track 1.
    assert mr.matches[0].track_index == 1 and mr.matches[0].status == "auto"
    assert mr.matches[1].track_index is None and mr.matches[1].status == "missing"
    assert mr.matches[2].track_index == 0 and mr.matches[2].status == "auto"
    assert mr.extras == []


def test_low_confidence_goes_to_review_not_dropped(tmp_path):
    _track(tmp_path, "ilem - 告死鸟.mp3")
    # OCR garble: still close enough to be the best candidate but not auto-accepted.
    rows = [_row(0, "告死弓", "ilem")]
    mr = assign_matches(rows, scan_library(tmp_path, read_metadata=False))
    m = mr.matches[0]
    assert m.track_index == 0
    assert m.status == "review"
    assert 0 < m.title_sim < 0.88


def test_manual_match_for_row(tmp_path):
    track = _track(tmp_path, "ilem - 告死鸟.mp3")
    row = _row(0, "告死弓", "ilem")
    m = manual_match_for_row(row, track)
    assert m.status == "manual" and m.track_index == 0 and m.row_index == 0
