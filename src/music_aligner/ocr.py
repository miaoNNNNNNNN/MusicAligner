# -*- coding: utf-8 -*-
"""Local, offline OCR for Chinese / Japanese / English song-list rows.

Uses three ONNX recognition models (zh, ja, en) with a shared detector and
direction classifier. Each row keeps OCR candidates from every language model;
matching scores all candidates, so a mis-read Chinese gloss from the wrong model
cannot hide a correct Japanese/English reading (and vice versa).
"""
from __future__ import annotations

import math
import threading
from pathlib import Path
from typing import Callable, Iterable, Optional, Sequence

import numpy as np
from PIL import Image

from .models import ReferenceRow
from .paths import MODEL_FILES, models_dir
from .vision import LayoutResult

ProgressFn = Optional[Callable[[int, int, str], None]]

OCR_LANGUAGES = ("zh", "ja", "en")
TILE_ROWS = 8


class LocalOCREngine:
    """Thin wrapper around RapidOCR configured with our bundled ONNX models."""

    def __init__(self, lang: str):
        if lang not in ("zh", "ja", "en"):
            raise ValueError("unsupported OCR language: %r" % lang)
        from rapidocr_onnxruntime import RapidOCR

        root = models_dir()
        det_rel, _ = MODEL_FILES["det"]
        cls_rel, _ = MODEL_FILES["cls"]
        rec_rel, keys_rel = MODEL_FILES[lang]
        det = root / det_rel
        cls = root / cls_rel
        rec = root / rec_rel
        keys = root / keys_rel if keys_rel else None
        for p in (det, cls, rec) + ((keys,) if keys else ()):
            if not p.is_file():
                raise FileNotFoundError("OCR model resource missing: %s" % p)
        kwargs = dict(det_model_path=str(det), cls_model_path=str(cls), rec_model_path=str(rec))
        if keys:
            kwargs["rec_keys_path"] = str(keys)
        self.lang = lang
        self._ocr = RapidOCR(**kwargs)

    def recognize(self, rgb_array: np.ndarray):
        result, _ = self._ocr(rgb_array)
        return result or []


_ENGINE_CACHE: dict[str, LocalOCREngine] = {}
_CACHE_LOCK = threading.Lock()


def get_engine(lang: str) -> LocalOCREngine:
    with _CACHE_LOCK:
        eng = _ENGINE_CACHE.get(lang)
        if eng is None:
            eng = LocalOCREngine(lang)
            _ENGINE_CACHE[lang] = eng
        return eng


def clear_engine_cache() -> None:
    with _CACHE_LOCK:
        _ENGINE_CACHE.clear()


def _boxes_to_text(items: list[tuple[float, str, float]]) -> tuple[str, float]:
    if not items:
        return "", 0.0
    items = sorted(items, key=lambda it: it[0])
    text = " ".join(t.strip() for _, t, _ in items if t and t.strip()).strip()
    scores = [s for _, t, s in items if t and t.strip()]
    conf = float(sum(scores) / len(scores)) if scores else 0.0
    return text, conf


def _display_order(lang: str) -> int:
    # language order is only used as a deterministic tie breaker
    return {"zh": 0, "ja": 1, "en": 2}.get(lang, 9)


def recognize_rows(
    image_path: Path | str,
    layout: LayoutResult,
    *,
    image_index: int = 0,
    start_index: int = 0,
    engines: Sequence[str] = OCR_LANGUAGES,
    progress: ProgressFn = None,
) -> list[ReferenceRow]:
    """OCR every detected row of one screenshot using the local language models."""
    image_path = Path(image_path)
    anchors = layout.anchors
    n = len(anchors)
    if n == 0:
        return []
    with Image.open(image_path) as im:
        rgb = im.convert("RGB")
        W, H = rgb.size
    pitch = float(layout.pitch) if layout.pitch > 0 else W * 0.161
    pad = max(8, int(round(pitch * 0.15)))
    bottom_pad = max(20, int(round(pitch * 0.78)))
    offset = pitch * 0.14
    title_cut = max(18.0, pitch * 0.27)
    artist_cut = pitch * 0.68
    min_text_x = W * 0.17
    tile_count = math.ceil(n / TILE_ROWS) * len(engines)
    done = 0

    # per-row per-language boxes: (x0, text, score)
    titles: list[dict[str, list[tuple[float, str, float]]]] = [dict() for _ in range(n)]
    artists: list[dict[str, list[tuple[float, str, float]]]] = [dict() for _ in range(n)]

    for lang in engines:
        engine = get_engine(lang)
        for first in range(0, n, TILE_ROWS):
            last = min(n, first + TILE_ROWS)
            start = max(0, int(round(anchors[first] - pad)))
            if last < n:
                end = int(round(anchors[last] - pad))
            else:
                end = min(H, int(round(anchors[-1] + bottom_pad)))
            if end > start:
                crop = np.array(rgb.crop((0, start, W, end)))
                raw = engine.recognize(crop)
                for box, text, score in raw:
                    xs = [float(p[0]) for p in box]
                    ys = [float(p[1]) for p in box]
                    x0, x1 = min(xs), max(xs)
                    if x0 < min_text_x or (x1 - x0) < 4:
                        continue
                    gy = start + (min(ys) + max(ys)) / 2.0
                    idx = min(range(first, last), key=lambda r: abs((anchors[r] + offset) - gy))
                    rel = gy - anchors[idx]
                    try:
                        sc = float(score)
                    except Exception:
                        sc = 0.0
                    if rel < title_cut:
                        titles[idx].setdefault(lang, []).append((x0, str(text), sc))
                    elif rel <= artist_cut:
                        artists[idx].setdefault(lang, []).append((x0, str(text), sc))
            done += 1
            if progress:
                progress(done, tile_count, "OCR %s: rows %d-%d" % (lang, first + 1, last))

    rows: list[ReferenceRow] = []
    for i, anchor in enumerate(anchors):
        cands: list[tuple[float, int, str, str, str]] = []  # (score, order, lang, title, artist)
        title_variants: list[str] = []
        artist_variants: list[str] = []
        for lang in engines:
            t, tc = _boxes_to_text(titles[i].get(lang, []))
            a, ac = _boxes_to_text(artists[i].get(lang, []))
            if t:
                title_variants.append(t)
            if a:
                artist_variants.append(a)
            if t or a:
                score = (tc + ac) / 2.0 if (tc and ac) else (tc or ac)
                cands.append((score, _display_order(lang), lang, t, a))
        if cands:
            with_title = [c for c in cands if c[3]]
            prim = max(with_title or cands, key=lambda c: (c[0], -c[1]))
            title, artist, conf = prim[3], prim[4], prim[0]
        else:
            title = artist = ""
            conf = 0.0
        # unique variants, preserve order, also include primary
        tv = list(dict.fromkeys([title, *title_variants])) if title else list(dict.fromkeys(title_variants))
        av = list(dict.fromkeys([artist, *artist_variants])) if artist else list(dict.fromkeys(artist_variants))
        top = max(0, int(round(anchor - pad)))
        bottom = int(round(anchors[i + 1] - pad)) - 1 if i + 1 < n else min(H, int(round(anchor + bottom_pad)))
        rows.append(
            ReferenceRow(
                index=start_index + i,
                image_index=image_index,
                image_path=str(image_path),
                row_in_image=i + 1,
                anchor_y=int(anchor),
                row_top=top,
                row_bottom=bottom,
                title=title,
                artist=artist,
                confidence=round(float(conf), 3),
                title_variants=tv,
                artist_variants=av,
                layout_mode=layout.mode,
            )
        )
    return rows
