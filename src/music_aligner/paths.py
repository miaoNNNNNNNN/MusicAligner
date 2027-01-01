# -*- coding: utf-8 -*-
"""Resolve bundled resource paths in development and in a frozen (PyInstaller) build."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def bundle_root() -> Path:
    """Return the directory containing ``models/`` and ``resources/``."""
    env = os.environ.get("MUSIC_ALIGNER_BUNDLE")
    if env:
        return Path(env).resolve()
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
        return Path(sys.executable).resolve().parent
    # src/music_aligner/paths.py -> project root
    return Path(__file__).resolve().parents[2]


def models_dir() -> Path:
    env = os.environ.get("MUSIC_ALIGNER_MODELS_DIR")
    return Path(env).resolve() if env else bundle_root() / "models"


def resources_dir() -> Path:
    return bundle_root() / "resources"


MODEL_FILES = {
    "det": ("det/ch_PP-OCRv4_det_infer.onnx", None),
    "cls": ("cls/ch_ppocr_mobile_v2.0_cls_infer.onnx", None),
    "zh": ("rec_zh/ch_PP-OCRv4_rec_infer.onnx", "rec_zh/ch_dict.txt"),
    "ja": ("rec_ja/japan_PP-OCRv3_rec_infer.onnx", "rec_ja/japan_dict.txt"),
    "en": ("rec_en/en_PP-OCRv4_rec_infer.onnx", "rec_en/en_dict.txt"),
}
