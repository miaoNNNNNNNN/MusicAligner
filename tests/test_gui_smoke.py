# -*- coding: utf-8 -*-
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QLabel, QTableWidget

from music_aligner.library import scan_library
from music_aligner.matching import assign_matches
from music_aligner.models import OutputMode, ReferenceRow
from music_aligner.pipeline import AnalysisResult
from music_aligner.planning import build_plan, check_plan


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def _write_audio(p: Path, b: bytes):
    p.write_bytes(b)


def _badge_text(win, row: int) -> str:
    holder = win.table.cellWidget(row, 6)
    badge = holder.findChild(QLabel)
    return badge.text()


def _badge_style(win, row: int) -> str:
    return win.table.cellWidget(row, 6).findChild(QLabel).styleSheet()


def test_mainwindow_layout_and_controls(qapp, tmp_path):
    from music_aligner import __version__
    from music_aligner.gui.main import MainWindow, EMPTY_TEXT, APP_STYLE
    from music_aligner.paths import resources_dir
    from PIL import Image

    img = tmp_path / "shot.png"
    img.write_bytes(b"not opened by constructor")
    win = MainWindow(images=[str(img)], folder=str(tmp_path))
    win.show()
    qapp.processEvents()

    # --- new wide split layout: fixed compact sidebar + larger right workspace ---
    assert win.sidebar.width() == 352
    assert 320 <= win.sidebar.width() <= 360
    assert win.right_card.width() > win.sidebar.width() * 2
    assert win.right_card.width() / (win.right_card.width() + win.sidebar.width()) > 0.65
    # version 0.3.0: exact window title MusicAligner + version, no extra decoration
    assert __version__ == "0.3.0"
    assert win.windowTitle() == "MusicAligner0.3.0"
    assert win.top_title.text() == "MusicAligner0.3.0"
    # the old top workflow hint has been removed from the main window
    assert not hasattr(win, "flow_label")
    assert not [lab for lab in win.findChildren(QLabel) if lab.objectName() == "topFlow"]
    assert win.examples_button.text() == "查看截图示例"
    assert win.help_button.text() == "操作说明"
    # uploaded logo is used as the window icon and bundled in several sizes
    assert not win.windowIcon().isNull()
    resources = resources_dir()
    assert (resources / "icon.ico").is_file() and (resources / "icon.ico").stat().st_size > 10000
    assert (resources / "icon.png").is_file()
    with Image.open(resources / "icon.png") as ic:
        assert ic.size == (900, 900)
    assert (resources / "icon.ico").read_bytes()[:4] == b"\x00\x00\x01\x00"
    # right result table is a stacked page with a centred empty-state guide, not a blank grid
    assert win.result_stack.currentWidget() is win.empty_label
    assert win.empty_label.text() == EMPTY_TEXT
    # result table columns approximate requested widths
    assert 36 <= win.table.columnWidth(0) <= 50
    assert 110 <= win.table.columnWidth(1) <= 130
    assert 110 <= win.table.columnWidth(3) <= 130
    assert 52 <= win.table.columnWidth(5) <= 72
    assert 80 <= win.table.columnWidth(6) <= 100
    assert win.table.verticalHeader().defaultSectionSize() == 36

    # --- compact reference list with thumbnail icons and horizontal toolbar ---
    assert win.image_list.count() == 1
    assert "shot.png" in win.image_list.item(0).text()
    assert win.image_list.iconSize().width() <= 48
    assert win.image_list.maximumHeight() <= 130
    assert win.add_images_button.text() == "+ 添加截图"
    assert win.up_button.text() == "上移" and win.down_button.text() == "下移"
    assert win.remove_button.text() == "移除"
    assert win.folder_edit.placeholderText() == r"example:\example"
    assert win.target_edit.placeholderText() == r"example:\example"

    # --- bottom action bar: regular-width buttons, one solid primary at each stage ---
    assert win.run_button.minimumHeight() >= 36
    assert win.run_button.width() < win.width() * 0.4  # regular-width button, not a full-width bar
    assert win.preview_button.width() < win.width() * 0.45
    assert win.run_button.objectName() == "primaryButton"
    assert win.preview_button.objectName() == "secondaryButton"
    assert not win.preview_button.isEnabled()
    assert "#5B9DFF" in APP_STYLE and "#FFF0F6" in APP_STYLE and "#F6F8FC" in APP_STYLE
    assert "QHeaderView::section" in APP_STYLE and "font-weight:600" in APP_STYLE
    # Output-mode / numbering-mode options look like clickable neutral-gray rounded cards.
    assert "QRadioButton#optionRadio" in APP_STYLE
    assert "background-color:#F1F5F9" in APP_STYLE and "border-radius:8px" in APP_STYLE
    for radio in (win.copy_radio, win.inplace_radio, win.reorder_radio, win.continue_radio):
        assert radio.objectName() == "optionRadio"
        from PySide6.QtWidgets import QSizePolicy
        assert radio.sizePolicy().horizontalPolicy() == QSizePolicy.Policy.Expanding

    # --- output-mode and numbering-mode radio groups are independent ---
    assert win.copy_radio.isChecked() and win.target_edit.isEnabled()
    win.inplace_radio.setChecked(True)
    assert not win.target_edit.isEnabled()
    assert win.reorder_radio.isChecked()
    win.copy_radio.setChecked(True)
    assert win.target_edit.isEnabled()
    assert win.reorder_radio.isChecked()
    assert win._effective_start_number() == 1
    assert "0001" in win.range_label.text()

    # "continue existing numbering" takes max existing prefix + 1 from target dir
    target = tmp_path / "existing_target"; target.mkdir()
    (target / "0295 Old - Track.mp3").write_bytes(b"x")
    win.target_edit.setText(str(target))
    win.continue_radio.setChecked(True)
    assert win.copy_radio.isChecked()  # numbering choice must not uncheck output mode
    assert win._effective_start_number() == 296
    assert "0296" in win.range_label.text()
    # ignoring old numbers restarts from 0001 in uploaded-image order
    win.reorder_radio.setChecked(True)
    assert win.copy_radio.isChecked()
    assert win._effective_start_number() == 1
    assert "0001" in win.range_label.text()

    # move/remove operations on the ordered image list
    img2 = tmp_path / "shot2.png"; img2.write_bytes(b"x")
    win.add_images([str(img2)])
    assert win.images == [img, img2]
    win.image_list.setCurrentRow(1); win._move_image(-1)
    assert win.images == [img2, img]
    win.image_list.setCurrentRow(1); win._remove_image()
    assert win.images == [img2]
    win.close()


def test_results_badges_manual_review_stage_buttons_and_plan_dialog(qapp, tmp_path):
    from music_aligner.gui.main import MainWindow, PlanPreviewDialog
    from synthetic import make_list_image

    img = make_list_image(tmp_path / "shot.png", [("American Idiot", "Green Day")])
    music = tmp_path / "music"; music.mkdir()
    _write_audio(music / "Green Day - American Idiot (Explicit).kgg.m4a", b"g")
    _write_audio(music / "ilem - 告死鸟.mp3", b"i")
    _write_audio(music / "Eagles - Take It Easy.kgg.m4a", b"e")
    tracks = scan_library(music, read_metadata=False)

    def _row(i, title, artist):
        return ReferenceRow(i, 0, str(img), i + 1, 0, 0, 100, title=title, artist=artist,
                            confidence=0.99, title_variants=[title], artist_variants=[artist])

    rows = [
        _row(0, "American Idiot", "Green Day"),
        _row(1, "告死弓", "ilem"),  # review candidate (OCR garble, not auto-accepted)
        _row(2, "zzqx不存在神秘歌曲", "NobodyAtAllXYZ"),  # missing
    ]
    mr = assign_matches(rows, tracks)
    win = MainWindow(images=[str(img)], folder=str(music))
    result = AnalysisResult(images=[img], source_folder=music, rows=rows, tracks=tracks,
                            matching=mr, layouts=[], notices=[])
    win._on_analysis_done(result)
    assert win.table.rowCount() == 3
    assert win.result_stack.currentWidget() is win.table
    assert win.table.item(0, 0).text() == "0001"
    assert _badge_text(win, 0) == "自动匹配"
    assert _badge_text(win, 1) == "需复核"
    assert _badge_text(win, 2) == "未匹配"
    # yellow review badge explicitly uses the warning palette, distinct from pink selection
    review_style = _badge_style(win, 1)
    assert "#FFF7DF" in review_style and "#F3C96B" in review_style and "#9A6400" in review_style
    assert "#FFF0F6" not in review_style
    assert win.matches[0].track_index is not None
    assert win.matches[2].track_index is None
    assert win.preview_button.isEnabled()
    # after analysis the stage-6 preview button becomes the only solid primary
    assert win.preview_button.objectName() == "primaryButton"
    assert win.run_button.objectName() == "secondaryButton"
    # select row 1 and press "跳过所选行"
    win.table.selectRow(1); win._skip_selected()
    assert win.matches[1].track_index is None and win.matches[1].status == "manual_skip"
    assert _badge_text(win, 1) == "已跳过"
    # Restore automatic result
    win._reset_matches()
    assert win.matches[1].status == "review"
    assert _badge_text(win, 1) == "需复核"
    # Plan + preview dialog construction with four-digit number
    plan = build_plan(win.rows, win.tracks, win.matches, OutputMode.COPY, 1, tmp_path / "out")
    chk = check_plan(plan, OutputMode.COPY)
    assert chk.ok
    assert plan[0].new_name.startswith("0001 ")
    dlg = PlanPreviewDialog(win, plan, OutputMode.COPY, str(music), str(tmp_path / "out"), chk, [])
    assert dlg.windowTitle() == "确认执行计划"
    banner = dlg.no_rollback_banner
    assert banner.objectName() == "noRollbackBanner"
    assert "不提供回滚" in banner.text() and "撤销" in banner.text()
    bstyle = banner.styleSheet()
    assert "#FFF7DF" in bstyle and "#F3C96B" in bstyle and "#9A6400" in bstyle
    assert "font-size:15px" in bstyle and "font-weight:700" in bstyle and "2px solid" in bstyle
    tables = dlg.findChildren(QTableWidget)
    assert tables and tables[0].item(0, 0).text() == "0001"
    dlg.close(); win.close()
    qapp.processEvents()


def test_help_and_examples_dialogs_construct(qapp):
    from music_aligner.gui.main import ScreenshotExamplesDialog, HelpDialog
    from music_aligner.paths import resources_dir
    from PIL import Image

    examples = resources_dir() / "examples"
    rec = examples / "recommended.jpg"
    not_rec = examples / "not_recommended.jpg"
    assert rec.is_file() and not_rec.is_file()
    assert not (examples / "recommended.png").exists()
    assert not (examples / "not_recommended.png").exists()
    with Image.open(rec) as im:
        assert im.size == (1080, 1410)   # uploaded image 1 (cropped recommended example)
    with Image.open(not_rec) as im:
        assert im.size == (1080, 2520)   # uploaded image 2 (uncropped phone screenshot)
    ex = ScreenshotExamplesDialog()
    assert ex.windowTitle() == "截图准备示例"
    ex.show(); qapp.processEvents()
    shown = []
    for label in ex.findChildren(QLabel):
        pm = label.pixmap()
        if pm is not None and not pm.isNull():
            shown.append((pm.width(), pm.height()))
    assert len(shown) == 2
    assert any(w > 400 for w, _ in shown)  # recommended screenshot displayed large and legible
    assert all(h >= 600 for _, h in shown)  # both tall phone screenshots displayed with useful height
    ex.close()
    hd = HelpDialog()
    assert hd.windowTitle() == "操作说明"
    assert hd.tabs.count() == 2
    assert hd.tabs.tabText(0) == "软件简介"
    assert hd.tabs.tabText(1) == "操作说明"
    about = hd.about_browser.toPlainText()
    for needle in ("目前支持的功能", "本地运行", "不联网", "MIT License", "作者：@miaoNNNNNNNN",
                   "中文、日文、英文", "四位", "复制为新的带编号文件", "直接覆盖原始文件"):
        assert needle in about, needle
    lic = resources_dir().parent / "LICENSE"
    assert lic.is_file()
    lic_text = lic.read_text(encoding="utf-8")
    assert "MIT License" in lic_text and "Copyright (c) 2027 @miaoNNNNNNNN" in lic_text
    hd.close()
    qapp.processEvents()
