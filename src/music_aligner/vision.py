# -*- coding: utf-8 -*-
"""Screenshot layout analysis: one generic, multilingual-friendly list extractor.

All supported screenshots go through the same generic title-projection / row-pitch
algorithm. No built-in streaming-player templates are required or attempted.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from typing import Optional

import numpy as np
from PIL import Image

@dataclass
class LayoutResult:
    anchors: list[int]                 # y of the top of each detected title line
    pitch: float
    image_width: int
    image_height: int
    mode: str = "generic"              # generic recognition is the only mode
    notices: list[str] = field(default_factory=list)
    background: str = "light"
def _detect_title_bands(gray: np.ndarray) -> tuple[list[tuple[int, int]], str]:
    """Find horizontal dark/bright text bands that look like bold title lines."""
    H, W = gray.shape
    sample = gray[:: max(1, H // 800), :: max(1, W // 800)]
    bg = float(np.median(sample))
    if bg >= 128:
        theme = "light"
        threshold = max(60.0, bg * 0.45)  # on white bg(255) -> pixels darker than ~115
        mask = gray < threshold
    else:
        theme = "dark"
        threshold = bg + 0.55 * (255.0 - bg)
        mask = gray > threshold

    x0 = int(round(W * 0.19))
    x1 = int(round(W * 0.90))
    if x1 <= x0 + 2:
        return [], theme
    counts = mask[:, x0:x1].sum(axis=1)
    on = counts > max(4.0, W * 0.005)

    runs: list[tuple[int, int]] = []
    s: Optional[int] = None
    for y, v in enumerate(on.tolist()):
        if v and s is None:
            s = y
        elif not v and s is not None:
            runs.append((s, y - 1))
            s = None
    if s is not None:
        runs.append((s, H - 1))
    # merge tiny vertical gaps
    merged: list[tuple[int, int]] = []
    for r in runs:
        if merged and r[0] - merged[-1][1] <= 4:
            merged[-1] = (merged[-1][0], r[1])
        else:
            merged.append(r)

    min_h = max(10, int(round(W * 0.018)))
    max_h = max(min_h + 8, int(round(W * 0.10)))
    bands: list[tuple[int, int]] = []
    for top, bot in merged:
        h = bot - top + 1
        if h < min_h or h > max_h:
            continue
        if top <= 1 or bot >= H - 2:  # clipped partial line
            continue
        bands.append((top, bot))
    return bands, theme


def _resolve_anchors(starts: list[int]) -> tuple[list[int], float]:
    """Turn title-band starts into evenly spaced row anchors, filling missing bands.

    Header/mini-player lines appear as gaps that are not integer multiples of the
    common row pitch; the longest regularly spaced sequence wins.
    """
    starts = sorted(starts)
    if not starts:
        return [], 0.0
    if len(starts) == 1:
        return starts, 0.0
    diffs = [b - a for a, b in zip(starts, starts[1:]) if b > a]
    pitch = float(median(diffs))
    if pitch <= 0:
        return starts, 0.0
    tol = max(0.22 * pitch, 6.0)
    sequences: list[list[float]] = []
    cur: list[float] = [float(starts[0])]
    prev = float(starts[0])
    for s in starts[1:]:
        gap = s - prev
        k = int(round(gap / pitch))
        if 1 <= k <= 4 and abs(gap - k * pitch) <= tol:
            # Fill k-1 missed title bands (e.g. a currently-playing title in pink).
            for j in range(1, k):
                cur.append(prev + gap * j / k)
            cur.append(float(s))
        else:
            sequences.append(cur)
            cur = [float(s)]
        prev = float(s)
    sequences.append(cur)
    best = max(sequences, key=len)
    anchors = [int(round(v)) for v in best]
    if len(anchors) >= 2:
        pitch = float(median([b - a for a, b in zip(anchors, anchors[1:])]))
    return anchors, pitch


def analyze_layout(image: Path | str) -> LayoutResult:
    """Analyze one user-cropped screenshot and return row anchors using the generic model."""
    path = Path(image)
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        W, H = rgb.size
    gray = np.asarray(rgb.convert("L"), dtype=np.float32)
    bands, theme = _detect_title_bands(gray)
    anchors, pitch = _resolve_anchors([b[0] for b in bands])
    return LayoutResult(anchors=anchors, pitch=pitch, image_width=W, image_height=H,
                        mode="generic", notices=[], background=theme)
