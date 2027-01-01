# -*- coding: utf-8 -*-
from music_aligner.normalize import (
    artist_similarity, normalize_text, strip_brackets, title_similarity,
    version_tokens,
)


def test_normalize_width_case_punctuation():
    assert normalize_text("Don't say#lazy#") == "dontsaylazy"
    assert normalize_text("Ｄ＃Ｎ＃Ａ") == "dna"
    assert normalize_text("ガーデン・ドア") == "ガーデンドア"
    assert normalize_text("   ") == ""


def test_strip_brackets_translation_gloss():
    assert strip_brackets("神のまにまに (神的随波逐流)") == "神のまにまに"
    assert strip_brackets("炉心融解（炉心融解）").strip() == "炉心融解"


def test_title_similarity_multilingual_exact():
    assert title_similarity("American Idiot", "American Idiot") > 0.99
    assert title_similarity("炉心融解", "炉心融解") > 0.99
    assert title_similarity("彷徨い酔い温度", "彷徨い酔い温度") > 0.99


def test_title_similarity_truncated_ocr_and_brackets():
    s = title_similarity(
        "人生は最高の暇つぶし（生活是消磨肘..",
        "人生は最高の暇つぶし (生活是消磨时间的最好方法)(feat. Hanon)",
    )
    assert s >= 0.85, s
    s2 = title_similarity("丸ノ内サディスティック（丸之内虐..", "丸ノ内サディスティック (丸之内虐待狂)(2019 Mix)")
    assert s2 >= 0.85, s2


def test_version_tokens_and_remix_disambiguation():
    assert "remix" in version_tokens("モニタリング (Monitoring)(Best Friend Remix)")
    assert "remix" not in version_tokens("モニタリング (Monitoring)")
    plain = title_similarity("モニタリング(Monitoring)", "モニタリング(Monitoring)")
    wrong_edition = title_similarity("モニタリング(Monitoring)(Best Friend Remix)", "モニタリング(Monitoring)")
    right_edition = title_similarity("モニタリング(Monitoring)(Best Friend Remix)",
                                      "モニタリング(Monitoring)(Best Friend Remix)")
    assert plain > 0.99 and right_edition > 0.99
    assert wrong_edition < plain - 0.1
    assert wrong_edition < right_edition - 0.1


def test_artist_similarity_truncated_and_badges():
    assert artist_similarity("ずっと真夜中でい..", "ずっと真夜中でいいのに。") > 0.85
    assert artist_similarity("HoneyWorks、Hanon 蛭蛇母帯 MV", "HoneyWorks、Hanon") > 0.85
    assert artist_similarity("Eagles", "Eagles") > 0.99
    assert artist_similarity("Eagles", "Megadeth") < 0.6
