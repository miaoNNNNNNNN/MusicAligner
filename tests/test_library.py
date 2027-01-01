# -*- coding: utf-8 -*-
from pathlib import Path

from music_aligner.library import (
    is_audio_filename, max_existing_number, parse_number_prefix,
    scan_library, split_artist_title,
)


def _write(p: Path, data: bytes = b"not real audio, just test bytes"):
    p.write_bytes(data)
    return p


def test_parse_prefix_and_audio_extensions():
    assert parse_number_prefix("0001 Ado - うっせぇわ (烦死了啊).kgg.m4a") == (
        1, "Ado - うっせぇわ (烦死了啊).kgg.m4a")
    assert parse_number_prefix("0296 Green Day - American Idiot (Explicit).kgg.m4a") == (
        296, "Green Day - American Idiot (Explicit).kgg.m4a")
    # legacy three-digit prefixes from earlier versions are still recognized on input
    assert parse_number_prefix("001 Ado - うっせぇわ (烦死了啊).kgg.m4a") == (
        1, "Ado - うっせぇわ (烦死了啊).kgg.m4a")
    assert parse_number_prefix("001 unnumbered song.mp3") == (1, "unnumbered song.mp3")
    assert parse_number_prefix("24 something.mp3") == (None, "24 something.mp3")
    assert parse_number_prefix("12345 something.mp3") == (None, "12345 something.mp3")
    assert parse_number_prefix("椎名林檎 - 丸ノ内サディスティック (2019 Mix).mp3")[0] is None
    assert is_audio_filename("x.kgg.m4a") and is_audio_filename("x.kgm.mp3")
    assert is_audio_filename("x.MP3") and not is_audio_filename("x.txt")


def test_split_artist_title_keeps_hyphens_in_title():
    artist, title = split_artist_title("HoneyWorks、雨宮天 - 金曜日のおはよう -another story- (星期五的早安)")
    assert artist == "HoneyWorks、雨宮天"
    assert title == "金曜日のおはよう -another story- (星期五的早安)"
    assert split_artist_title("no separator") == ("", "no separator")


def test_scan_library_sorted_direct_files_only(tmp_path):
    _write(tmp_path / "001 Ado - うっせぇわ (烦死了啊).kgg.m4a")
    _write(tmp_path / "002 回春丹乐队 - 乐色车.mp3")
    _write(tmp_path / "椎名林檎 - 丸ノ内サディスティック (丸之内虐待狂)(2019 Mix).mp3")
    _write(tmp_path / "Megadeth - Tornado Of Souls.kgg.m4a")
    _write(tmp_path / "readme.txt")
    sub = tmp_path / "混乱"
    sub.mkdir()
    _write(sub / "999 ignored.mp3")

    tracks = scan_library(tmp_path)
    assert [t.filename for t in tracks] == [
        "001 Ado - うっせぇわ (烦死了啊).kgg.m4a",
        "002 回春丹乐队 - 乐色车.mp3",
        "Megadeth - Tornado Of Souls.kgg.m4a",
        "椎名林檎 - 丸ノ内サディスティック (丸之内虐待狂)(2019 Mix).mp3",
    ]
    assert tracks[0].original_number == 1
    assert tracks[0].extension == ".kgg.m4a"
    assert tracks[0].base_name == "Ado - うっせぇわ (烦死了啊).kgg.m4a"
    assert tracks[0].artist == "Ado" and tracks[0].title == "うっせぇわ (烦死了啊)"
    assert tracks[1].original_number == 2
    assert tracks[1].artist == "回春丹乐队" and tracks[1].title == "乐色车"
    assert tracks[2].original_number is None
    assert tracks[2].extension == ".kgg.m4a"
    assert tracks[2].title == "Tornado Of Souls"
    assert tracks[3].original_number is None
    assert tracks[3].extension == ".mp3"
    assert tracks[3].artist == "椎名林檎"
    assert tracks[3].title.startswith("丸ノ内サディスティック")
    assert max_existing_number(tmp_path) == 2  # file inside 混乱 is not considered


def test_scan_library_rejects_non_directory(tmp_path):
    import pytest
    with pytest.raises(NotADirectoryError):
        scan_library(tmp_path / "missing")


def test_scan_and_max_number_support_four_digits(tmp_path):
    _write(tmp_path / "0001 Alpha - One.mp3")
    _write(tmp_path / "0296 Beta - Two.mp3")
    _write(tmp_path / "legacy 0010 Gamma - Three.mp3")  # not a prefix (text before digits)
    tracks = scan_library(tmp_path, read_metadata=False)
    assert tracks[0].filename == "0001 Alpha - One.mp3"
    assert tracks[0].original_number == 1
    assert tracks[1].filename == "0296 Beta - Two.mp3"
    assert tracks[1].original_number == 296
    assert tracks[2].original_number is None
    assert max_existing_number(tmp_path) == 296
