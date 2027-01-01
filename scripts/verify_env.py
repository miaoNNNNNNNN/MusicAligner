# -*- coding: utf-8 -*-
r"""Verify the locally installed music-aligner development environment.

Run from the repository root (Windows, with Microsoft YaHei / Yu Gothic fonts installed):
    python scripts\verify_env.py

Everything runs locally. Generated smoke-test images go to a temporary directory and are removed at the end.
"""
from __future__ import annotations

import importlib.metadata as md
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
FAILURES: list[str] = []


def check(name: str, fn) -> None:
    try:
        detail = fn()
        print(f"[PASS] {name}" + (f" -- {detail}" if detail else ""))
    except Exception as exc:  # noqa: BLE001
        FAILURES.append(f"{name}: {exc!r}")
        print(f"[FAIL] {name} -- {exc!r}")


def versions() -> str:
    names = [
        "PySide6", "shiboken6", "Pillow", "numpy", "opencv-python", "onnxruntime",
        "rapidocr_onnxruntime", "rapidfuzz", "scipy", "tinytag", "pydantic", "PyYAML",
        "imagehash", "pytest", "pytest-qt", "nuitka", "pyinstaller", "zstandard", "uv",
    ]
    return "; ".join(f"{n}={md.version(n)}" for n in names if _has_dist(n))


def _has_dist(name: str) -> bool:
    try:
        md.version(name)
        return True
    except md.PackageNotFoundError:
        return False


def smoke_ocr(lang: str, text: str, font_file: str) -> str:
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    from rapidocr_onnxruntime import RapidOCR

    fonts = Path(r"C:\Windows\Fonts")
    font = ImageFont.truetype(str(fonts / font_file), 56)
    tmpdir = Path(tempfile.mkdtemp(prefix="music-aligner-smoke-"))
    img_path = tmpdir / f"ocr_{lang}.png"
    try:
        img = Image.new("RGB", (1100, 130), "white")
        d = ImageDraw.Draw(img)
        d.text((30, 25), text, fill="black", font=font)
        img.save(img_path)
        kwargs = dict(
            det_model_path=str(MODELS / "det" / "ch_PP-OCRv4_det_infer.onnx"),
            cls_model_path=str(MODELS / "cls" / "ch_ppocr_mobile_v2.0_cls_infer.onnx"),
        )
        if lang == "zh":
            kwargs.update(rec_model_path=str(MODELS / "rec_zh" / "ch_PP-OCRv4_rec_infer.onnx"),
                          rec_keys_path=str(MODELS / "rec_zh" / "ch_dict.txt"))
        elif lang == "ja":
            kwargs.update(rec_model_path=str(MODELS / "rec_ja" / "japan_PP-OCRv3_rec_infer.onnx"),
                          rec_keys_path=str(MODELS / "rec_ja" / "japan_dict.txt"))
        elif lang == "en":
            kwargs.update(rec_model_path=str(MODELS / "rec_en" / "en_PP-OCRv4_rec_infer.onnx"),
                          rec_keys_path=str(MODELS / "rec_en" / "en_dict.txt"))
        t0 = time.time()
        ocr = RapidOCR(**kwargs)
        res, _ = ocr(np.array(img))
        assert res, f"{lang} OCR returned no boxes"
        texts = [str(item[1]).strip() for item in res]
        out = " | ".join(texts)
        print(f"    {lang}: {out!r}  ({time.time()-t0:.2f}s)")
        return f"{out} ({time.time()-t0:.2f}s)"
    finally:
        try:
            img_path.unlink(missing_ok=True)
            tmpdir.rmdir()
        except OSError:
            pass


def check_qt():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
    from PySide6.QtWidgets import QApplication, QLabel
    from PySide6.QtGui import QImage, QPainter, QColor
    from PySide6.QtCore import Qt
    app = QApplication.instance() or QApplication([])
    img = QImage(320, 80, QImage.Format.Format_RGB32)
    img.fill(QColor("white"))
    p = QPainter(img)
    p.setPen(QColor("black"))
    p.drawText(img.rect(), Qt.AlignmentFlag.AlignCenter, "PySide6 OK 中文 日本語")
    p.end()
    label = QLabel("Qt offscreen render test")
    label.resize(300, 60)
    label.show()
    app.processEvents()
    pix = label.grab()
    assert not pix.isNull() and pix.width() > 0
    label.close()
    return f"Qt image {img.width()}x{img.height()}, QLabel grab {pix.width()}x{pix.height()}"


def check_onnx():
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = 2
    sess = ort.InferenceSession(str(MODELS / "det" / "ch_PP-OCRv4_det_infer.onnx"), sess_options=so, providers=["CPUExecutionProvider"])
    return "providers=" + str(ort.get_available_providers()) + ", det inputs=" + ",".join(i.name for i in sess.get_inputs())


def check_scipy():
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    cost = np.array([[0.9, 0.1, 0.8], [0.2, 0.9, 0.1], [0.7, 0.2, 0.9]])
    r, c = linear_sum_assignment(cost)
    # Optimal assignment is row0->col1, row1->col2, row2->col0 (total cost 0.9)
    got = set(zip(r.tolist(), c.tolist()))
    assert got == {(0, 1), (1, 2), (2, 0)}, got
    return f"assignment={sorted(got)} total={cost[r, c].sum():.1f}"


def check_text():
    from rapidfuzz import fuzz, process
    from pydantic import BaseModel
    import yaml, tinytag, imagehash
    score = fuzz.ratio("モニタリング (Monitoring)", "モニタリング (Monitoring)(Best Friend Remix)")
    assert score > 50
    class T(BaseModel):
        name: str
    assert T(name="ok").name == "ok"
    return f"RapidFuzz ratio={score}, Pydantic/YAML/TinyTag/ImageHash import OK"


def main() -> int:
    print("Python:", sys.version.replace("\n", " "))
    print("Executable:", sys.executable)
    print("Project root:", ROOT)
    print("TEMPDIR:", tempfile.gettempdir())
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    print("Versions:", versions())
    print("--- module and tool checks ---")
    check("ONNX Runtime model load", check_onnx)
    check("PySide6 Qt GUI offscreen rendering", check_qt)
    check("SciPy Hungarian assignment", check_scipy)
    check("Text/metadata libraries", check_text)
    print("--- local OCR model checks ---")
    check("OCR English (en_PP-OCRv4_rec)", lambda: smoke_ocr("en", "American Idiot", "arial.ttf"))
    check("OCR Chinese (ch_PP-OCRv4_rec)", lambda: smoke_ocr("zh", "炉心融解", "msyh.ttc"))
    check("OCR Japanese (japan_PP-OCRv3_rec)", lambda: smoke_ocr("ja", "彷徨い酔い温度", "YuGothM.ttc"))
    print("--- result ---")
    if FAILURES:
        print(f"FAILED ({len(FAILURES)}):")
        for f in FAILURES:
            print("  -", f)
        return 1
    print("ALL CHECKS PASSED - environment is ready and models run locally.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
