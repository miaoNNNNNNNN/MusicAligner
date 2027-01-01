# -*- coding: utf-8 -*-
"""Multilingual (zh / ja / en) text normalization and fuzzy similarity helpers.

Normalization is only used for matching. Original filenames are never altered by it.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Iterable, Sequence

from rapidfuzz import fuzz

# Bracketed parts are often translation glosses, e.g. "炉心融解 (炉心融解)" or
# "彷徨い酔い温度 (彷徨迷醉温度)". They can also hold version markers; version
# markers are handled separately from the raw title before brackets are stripped.
_BRACKET_GROUP = re.compile(r"\s*[\(（\[【][^()（）\[\]【】]*[\)）\]】]\s*")


def normalize_text(text: str) -> str:
    """Case-fold, NFKC-normalize and remove punctuation/symbols/whitespace."""
    if not text:
        return ""
    s = unicodedata.normalize("NFKC", text).casefold()
    out: list[str] = []
    for ch in s:
        if ch.isspace():
            continue
        cat = unicodedata.category(ch)
        if cat[0] in ("P", "S", "Z", "C"):
            continue
        out.append(ch)
    return "".join(out)


def strip_brackets(text: str) -> str:
    """Repeatedly remove balanced bracketed groups, keeping the main title."""
    if not text:
        return ""
    s = text
    for _ in range(6):
        new = _BRACKET_GROUP.sub(" ", s).strip()
        if new == s:
            break
        s = new
    return s


VERSION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("remix", re.compile(r"\bremix\b|リミックス|混音|重混", re.I)),
    ("live", re.compile(r"\blive\b|ライブ|\b现场\b|現場", re.I)),
    ("instrumental", re.compile(r"\binstrumental\b|\binst\.?\b|インスト|伴奏", re.I)),
    ("off_vocal", re.compile(r"off[\s-]*vocal", re.I)),
    ("english", re.compile(r"english\s*(?:ver|version)|英语版|英語版", re.I)),
    ("movie", re.compile(r"movie\s*(?:ver|version)|电影版|映画版", re.I)),
    ("tv", re.compile(r"\btv\b.{0,12}(?:size|ver)|tv\s*size", re.I)),
    ("acoustic", re.compile(r"\bacoustic\b", re.I)),
    ("remaster", re.compile(r"remaster(?:ed)?|リマスタ", re.I)),
    ("cover", re.compile(r"\bcover\b|カバー|翻唱", re.I)),
    ("nightcore", re.compile(r"\bnightcore\b", re.I)),
    ("spedup", re.compile(r"sped[\s-]*up|speed[\s-]*up", re.I)),
    ("slowed", re.compile(r"slowed", re.I)),
]


def version_tokens(title: str) -> set[str]:
    """Extract strong version/edition markers from a raw title."""
    s = unicodedata.normalize("NFKC", title or "")
    return {name for name, rx in VERSION_PATTERNS if rx.search(s)}


def _title_forms(text: str) -> list[str]:
    """Normalized variants of one raw title: full text, main title without brackets."""
    forms: list[str] = []
    for raw in (text, strip_brackets(text)):
        n = normalize_text(raw)
        if n and n not in forms:
            forms.append(n)
    return forms


def raw_title_variants(text: str) -> list[str]:
    out: list[str] = []
    for raw in (text, strip_brackets(text)):
        r = raw.strip()
        if r and r not in out:
            out.append(r)
    return out


def _base_score(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    ratio = fuzz.ratio(a, b) / 100.0
    partial = fuzz.partial_ratio(a, b) / 100.0
    return max(ratio, partial * 0.96)


def title_similarity(row_title: str, track_title: str) -> float:
    """Fuzzy similarity of two raw titles.

    Handles OCR truncation through partial ratio, translation-gloss brackets
    through an alternate main-title form, and down-weights Remix/Live/etc.
    mismatches so that different editions are not confused.
    """
    row_forms = _title_forms(row_title)
    track_forms = _title_forms(track_title)
    if not row_forms or not track_forms:
        return 0.0
    r_tokens = version_tokens(row_title)
    t_tokens = version_tokens(track_title)
    mismatch = len(r_tokens ^ t_tokens)
    penalty = 0.20 * min(mismatch, 2)
    best = 0.0
    for a in row_forms:
        for b in track_forms:
            best = max(best, _base_score(a, b) - penalty)
    return max(0.0, min(1.0, best))


def artist_similarity(row_artist: str, track_artist: str) -> float:
    """Fuzzy similarity of artist strings (tolerates appended badges/truncation)."""
    a = normalize_text(row_artist)
    b = normalize_text(track_artist)
    if not a or not b:
        return 0.0
    ratio = fuzz.ratio(a, b) / 100.0
    partial = fuzz.partial_ratio(a, b) / 100.0
    return max(ratio, partial * 0.95, 0.0)


def best_title_similarity(row_titles: Sequence[str], track_titles: Sequence[str]) -> tuple[float, str, str]:
    """Return (best score, best row title text, best track title text)."""
    best = 0.0
    best_r = ""
    best_t = ""
    for rt in row_titles:
        if not rt:
            continue
        for tt in track_titles:
            if not tt:
                continue
            s = title_similarity(rt, tt)
            if s > best:
                best, best_r, best_t = s, rt, tt
    return best, best_r, best_t


def best_artist_similarity(row_artists: Iterable[str], track_artist: str) -> float:
    best = 0.0
    for ra in row_artists:
        if ra:
            best = max(best, artist_similarity(ra, track_artist))
    return best
