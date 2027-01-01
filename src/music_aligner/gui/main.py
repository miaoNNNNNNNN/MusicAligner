# -*- coding: utf-8 -*-
"""PySide6 desktop UI for Music Aligner.

Layout: compact top toolbar + fixed-width left configuration column + stretchable
right match-results workspace + fixed bottom status/action bar.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThread, Signal, QSize
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QButtonGroup, QDialog, QDialogButtonBox,
    QFileDialog, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
    QProgressBar, QPushButton, QRadioButton, QScrollArea, QSizePolicy,
    QStackedWidget, QStyle, QStyledItemDelegate, QTabWidget, QTableWidget,
    QTableWidgetItem, QTextBrowser, QTextEdit, QVBoxLayout, QWidget,
)

from .. import __version__
from ..matching import assign_matches, manual_match_for_row
from ..models import (
    STATUS_LABELS, ExecutionReport, NumberingMode, OutputMode, PlanCheckResult,
    PlanItem, ReferenceRow, RowMatch, Track,
)
from ..paths import resources_dir
from ..pipeline import AnalysisResult, analyze_screenshots
from ..planning import (
    PlanError, build_plan, check_plan, execute_plan,
    find_existing_content_duplicates, resolve_start_number,
)

DIGITS = 4
MAX_NUMBER = 10 ** DIGITS - 1  # 9999

EMPTY_TEXT = "还没有匹配结果。请先添加参考截图并选择本地音乐目录，然后点击开始识别并匹配。"

ABOUT_HTML = f"""
<h2 style="color:#243247;">MusicAligner {__version__}</h2>
<p>一款本地离线的歌单截图识别与音乐文件编号桌面工具：把歌单界面截图中的歌曲顺序，对应到本地歌曲文件，并生成四位编号的新文件名或原位编号文件名。</p>
<h3>目前支持的功能</h3>
<ul>
<li>上传一张或多张手动裁切后的歌单截图，支持调整截图顺序、查看缩略图；【查看截图示例】提供推荐/不推荐示例图。</li>
<li>本地 OCR 识别中文、日文、英文的歌曲标题与歌手，支持纯色背景列表截图的通用识别。</li>
<li>根据标题、歌手及 Remix/Live/英文版等版本标记进行模糊匹配，使用全局唯一分配，一篇歌曲只对应一个本地文件。</li>
<li>匹配结果表支持人工复核：可“改选所选行匹配...”、“跳过所选行”或“恢复自动匹配结果”；缺失歌曲和本地多余文件清晰列出。</li>
<li>四位零填充编号 0001–9999；两种编号方式：忽略原编号按上传图片顺序重新编号，或续接目录现有最大编号 + 1；兼容读取旧版三位编号。</li>
<li>两种输出方式：复制为新的带编号文件（原文件不动，SHA-256 校验副本，不覆盖同名目标并提示重复内容）；直接覆盖原始文件（原位改名，不改写音频字节，冲突/循环使用临时名中转）。</li>
</ul>
<h3>完全本地运行、不联网</h3>
<p><b>本软件运行时不联网：</b>所有 OCR 模型随软件安装包一起分发，截图识别、模糊匹配、编号、复制/改名和校验全部在本机完成；不需要注册账号，也不会上传任何截图、文件名、路径或音频内容，断网也可以正常使用。</p>
<h3>开源许可</h3>
<p>本项目采用 <b>MIT License</b> 开源许可。在遵守 MIT 许可条款（保留版权声明与许可声明）的前提下，可自由使用、复制、修改、合并、发布和再分发。</p>
<p><b>作者：@miaoNNNNNNNN</b></p>
"""

GUIDANCE_DETAIL_HTML = """
<h3>截图准备</h3>
<ol>
<li>把播放器皮肤切回<b>默认纯色背景</b>（默认浅色或深色均可），不要使用自定义人物、渐变、透明或动态背景。</li>
<li>只保留中间的<b>歌曲列表</b>，裁掉顶部状态栏、标题栏、搜索框、分类标签和底部播放控制条、迷你播放器、悬浮按钮、广告。</li>
<li>确保第一首和最后一首歌曲<b>完整可见</b>，不要只露出半行。</li>
<li>关闭桌面歌词、悬浮歌词、消息通知等遮挡。</li>
<li>多张截图按歌单顺序上传，尽量保持相同的窗口宽度、缩放比例和皮肤。</li>
</ol>
<h3>操作流程</h3>
<ol>
<li><b>① 参考截图</b>：点击“+ 添加截图”，可上移/下移调整多张图的顺序。</li>
<li><b>② 本地音乐目录</b>：选择要整理的音乐文件夹。只扫描直接子文件，不会进入子文件夹。</li>
<li><b>③ 开始识别并匹配</b>：本地离线识别中日英歌曲行并与文件名模糊匹配；低置信度项目会标为“需复核”。</li>
<li><b>④ 匹配结果</b>：可对选中行“改选所选行匹配...”、“跳过所选行”或“恢复自动匹配结果”。</li>
<li><b>⑤ 输出设置</b>：选择输出方式（复制为新编号文件 / 直接覆盖原始文件）、目标目录和编号方式（忽略原编号按图片顺序重排 / 续接现有编号）。</li>
<li><b>⑥ 生成计划预览并执行...</b>：确认完整计划后才会修改或复制文件；执行后不提供回滚。</li>
</ol>
<h3>编号方式</h3>
<p><b>忽略原编号，按图片顺序重新编号</b>：完全忽略旧编号，从 0001 开始按上传图片中的歌曲顺序重新编号。</p>
<p><b>续接现有编号</b>：从相关目录现有最大编号 + 1 开始。复制模式取目标目录，原位改名模式取音乐目录。例如已有 0295，则新编号从 0296 开始。</p>
<p>图片中有但本地没有的歌曲、以及人工跳过的行不会占用编号；本地多余文件保持不动。</p>
"""

APP_STYLE = """
QWidget#centralRoot { background-color:#F6F8FC; color:#243247; font-family:"Microsoft YaHei UI","Segoe UI","Yu Gothic UI"; font-size:13px; }
QFrame#topBar { background-color:#FFFFFF; border:none; border-bottom:1px solid #DCE5F2; }
QFrame#bottomBar { background-color:#FFFFFF; border:none; border-top:1px solid #DCE5F2; }
QFrame#card { background-color:#FFFFFF; border:1px solid #DCE5F2; border-radius:8px; }
QLabel { color:#243247; background:transparent; }
QLabel#topTitle { font-size:18px; font-weight:600; color:#243247; }
QLabel#topSubtitle { font-size:12px; color:#64748B; }
QLabel#cardTitle { font-size:14px; font-weight:600; color:#243247; }
QLabel#stepBadge { font-size:14px; font-weight:600; color:#E06B95; }
QLabel#hintLabel { font-size:12px; color:#64748B; }
QLabel#fieldLabel { font-size:13px; color:#243247; }
QLabel#emptyState { font-size:14px; color:#64748B; padding:20px; }
QLabel#statusLabel { font-size:13px; color:#243247; }
QLineEdit { background:#FFFFFF; color:#243247; border:1px solid #DCE5F2; border-radius:6px; padding:5px 8px; font-size:13px; selection-background-color:#FFE1EC; }
QLineEdit:focus { border:1px solid #8FC2FF; background:#F2F8FF; }
QLineEdit:disabled { background:#F8FAFD; color:#94A3B8; border-color:#E8EEF7; }
QRadioButton { color:#243247; font-size:13px; spacing:6px; background:transparent; }
QRadioButton:disabled { color:#94A3B8; }
QRadioButton#optionRadio { background-color:#F1F5F9; border:1px solid #E2E8F0; border-radius:8px; padding:5px 9px; color:#243247; }
QRadioButton#optionRadio:hover { background-color:#F2F8FF; border-color:#BFD8FF; }
QRadioButton#optionRadio:checked { background-color:#F1F5F9; border-color:#8FC2FF; color:#243247; }
QRadioButton#optionRadio:disabled { background-color:#F8FAFC; color:#94A3B8; border-color:#EEF2F7; }
QRadioButton#optionRadio::indicator { width:14px; height:14px; border:1px solid #94A3B8; border-radius:8px; background:#FFFFFF; }
QRadioButton#optionRadio::indicator:hover { border-color:#5B9DFF; }
QRadioButton#optionRadio::indicator:checked { background:#5B9DFF; border:1px solid #5B9DFF; }
QRadioButton#optionRadio::indicator:disabled { background:#F8FAFC; border-color:#CBD5E1; }
QListWidget { background:#FFFFFF; color:#243247; border:1px solid #E8EEF7; border-radius:6px; padding:2px; outline:0; font-size:12px; }
QListWidget::item { padding:2px 4px; border-radius:4px; }
QListWidget::item:hover { background:#F2F8FF; }
QListWidget::item:selected { background:#FFF0F6; color:#243247; border-left:3px solid #E06B95; }
QPushButton { background:#FFFFFF; color:#243247; border:1px solid #DCE5F2; border-radius:6px; padding:5px 10px; font-size:13px; }
QPushButton:hover { background:#FFF2F7; border-color:#F1B6CE; }
QPushButton:pressed { background:#FDE3EE; }
QPushButton:disabled { background:#F8FAFD; color:#A8B4C5; border-color:#E8EEF7; }
QPushButton#primaryButton { background:#5B9DFF; color:#FFFFFF; border:1px solid #5B9DFF; font-weight:600; padding:7px 16px; }
QPushButton#primaryButton:hover { background:#6AAEFF; border-color:#6AAEFF; }
QPushButton#primaryButton:pressed { background:#4A8CEB; border-color:#4A8CEB; }
QPushButton#primaryButton:disabled { background:#D6E6FC; color:#FFFFFF; border-color:#D6E6FC; }
QProgressBar { border:none; background:#EAF4FF; border-radius:4px; }
QProgressBar::chunk { background:#8FC2FF; border-radius:4px; }
QTableWidget { background:#FFFFFF; alternate-background-color:#FFFFFF; color:#243247; border:none; gridline-color:#EEF3FA; font-size:13px; selection-background-color:#FFF0F6; selection-color:#243247; outline:0; }
QTableWidget::item { padding:4px 6px; border-bottom:1px solid #EEF3FA; }
QTableWidget::item:hover { background:#F2F8FF; }
QTableWidget::item:selected { background:#FFF0F6; color:#243247; }
QHeaderView::section { background:#EAF4FF; color:#243247; border:none; border-bottom:1px solid #DCE5F2; padding:7px 6px; font-weight:600; font-size:12px; }
QScrollArea { background:transparent; border:none; }
QScrollBar:vertical { background:transparent; width:8px; margin:0; }
QScrollBar::handle:vertical { background:#CBD5E1; border-radius:4px; min-height:24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height:0; }
QToolTip { background:#243247; color:#FFFFFF; border:none; padding:4px; }
QTabWidget::pane { border:1px solid #DCE5F2; border-radius:6px; background:#FFFFFF; top:-1px; }
QTabBar::tab { background:#F1F5F9; color:#64748B; padding:6px 18px; border:1px solid #DCE5F2; border-bottom:none; border-top-left-radius:6px; border-top-right-radius:6px; margin-right:3px; }
QTabBar::tab:selected { background:#EAF4FF; color:#243247; font-weight:600; border-color:#8FC2FF; }
"""

BADGE_STYLES = {
    "auto": ("#E8F6EE", "#A6D9BC", "#16794C", "自动匹配"),
    "review": ("#FFF7DF", "#F3C96B", "#9A6400", "需复核"),
    "missing": ("#F1F5F9", "#CBD5E1", "#64748B", "未匹配"),
    "manual": ("#EBF4FF", "#A9CCFF", "#2B63C5", "人工改选"),
    "manual_skip": ("#F1F5F9", "#CBD5E1", "#64748B", "已跳过"),
}


class SelectedRowBarDelegate(QStyledItemDelegate):
    """Draw the 3px #E06B95 selection bar only on the left edge of the selected row."""

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        if index.column() == 0 and bool(option.state & QStyle.StateFlag.State_Selected):
            painter.save()
            painter.fillRect(option.rect.left(), option.rect.top(), 3, option.rect.height(),
                             QColor("#E06B95"))
            painter.restore()


class AnalysisWorker(QThread):
    progress = Signal(str, int)
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, images: list[Path], folder: Path):
        super().__init__()
        self.images = images
        self.folder = folder

    def run(self) -> None:  # noqa: D401
        try:
            result = analyze_screenshots(
                self.images, self.folder,
                progress=lambda msg, pct: self.progress.emit(msg, pct),
            )
            self.succeeded.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))


class ExecutionWorker(QThread):
    progress = Signal(str, int)
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, plan: list[PlanItem], mode: OutputMode):
        super().__init__()
        self.plan = plan
        self.mode = mode

    def run(self) -> None:  # noqa: D401
        try:
            report = execute_plan(
                self.plan, self.mode,
                progress=lambda done, total, msg: self.progress.emit(msg, int(100 * done / max(1, total))),
            )
            self.succeeded.emit(report)
        except Exception as exc:
            self.failed.emit(str(exc))


class TrackPickerDialog(QDialog):
    """Manual review helper: search and choose a local file for the selected row."""

    def __init__(self, parent, tracks: list[Track], current_index: Optional[int] = None):
        super().__init__(parent)
        self.setWindowTitle("改选匹配文件")
        self.resize(760, 560)
        self.tracks = tracks
        self.selected_index: Optional[int] = None
        layout = QVBoxLayout(self)
        self.info_label = QLabel("从本地曲库中选择与当前截图行对应的文件：")
        layout.addWidget(self.info_label)
        self.search = QLineEdit()
        self.search.setPlaceholderText("输入关键词过滤文件名…")
        self.search.textChanged.connect(self._filter)
        layout.addWidget(self.search)
        self.list = QListWidget()
        for t in tracks:
            it = QListWidgetItem(t.filename)
            it.setData(Qt.ItemDataRole.UserRole, t.index)
            self.list.addItem(it)
            if current_index is not None and t.index == current_index:
                self.list.setCurrentItem(it)
        self.list.itemDoubleClicked.connect(lambda _it: self._accept())
        layout.addWidget(self.list, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("选定")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _filter(self, text: str) -> None:
        q = text.strip().casefold()
        for i in range(self.list.count()):
            it = self.list.item(i)
            it.setHidden(bool(q) and q not in it.text().casefold())

    def _accept(self) -> None:
        it = self.list.currentItem()
        if it is None or it.isHidden():
            QMessageBox.information(self, "提示", "请先在列表中选择一个文件。")
            return
        self.selected_index = int(it.data(Qt.ItemDataRole.UserRole))
        self.accept()


class ScreenshotExamplesDialog(QDialog):
    """User-provided example screenshots: recommended preparation vs noisy/uncropped screenshot."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("截图准备示例")
        self.resize(1180, 920)
        layout = QVBoxLayout(self)
        top = QLabel(
            "推荐：默认纯色背景、默认字体和窗口宽度，只保留歌曲列表主体，首尾歌曲完整。"
            "不推荐：复杂渐变/人物背景、保留顶部标题与搜索栏、底部播放器悬浮条、通知遮挡。"
        )
        top.setWordWrap(True)
        layout.addWidget(top)
        row = QHBoxLayout()
        examples = resources_dir() / "examples"
        for title, name in (("✓ 推荐示例", "recommended.jpg"), ("✗ 不推荐示例", "not_recommended.jpg")):
            col = QVBoxLayout()
            lab = QLabel("<b>%s</b>" % title)
            lab.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col.addWidget(lab)
            pic = QLabel()
            pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pic.setMinimumSize(500, 720)
            path = examples / name
            if path.is_file():
                pm = QPixmap(str(path)).scaled(500, 720, Qt.AspectRatioMode.KeepAspectRatio,
                                                Qt.TransformationMode.SmoothTransformation)
                pic.setPixmap(pm)
            else:
                pic.setText("示例图片未找到：%s" % path)
            col.addWidget(pic, 1)
            row.addLayout(col)
        layout.addLayout(row, 1)
        note = QLabel(
            "截图前请先将播放器皮肤切回默认纯色背景（默认浅色或深色都可）；"
            "多张截图按歌单顺序上传，尽量保持窗口宽度和缩放比例一致。"
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("关闭")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class HelpDialog(QDialog):
    """Help dialog with a software introduction tab and an operation-guide tab."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("操作说明")
        self.resize(820, 660)
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        self.about_browser = QTextBrowser()
        self.about_browser.setOpenExternalLinks(False)
        self.about_browser.setHtml(ABOUT_HTML)
        self.guide_browser = QTextBrowser()
        self.guide_browser.setOpenExternalLinks(False)
        self.guide_browser.setHtml(GUIDANCE_DETAIL_HTML)
        self.tabs.addTab(self.about_browser, "软件简介")
        self.tabs.addTab(self.guide_browser, "操作说明")
        layout.addWidget(self.tabs, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText("关闭")
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class PlanPreviewDialog(QDialog):
    """Shows the complete old-name -> new-name plan before the user confirms execution."""

    def __init__(self, parent, plan: list[PlanItem], mode: OutputMode,
                 source_dir: str, target_dir: str, check: PlanCheckResult,
                 duplicates: list[dict]):
        super().__init__(parent)
        self.setWindowTitle("确认执行计划")
        self.resize(1050, 700)
        layout = QVBoxLayout(self)
        mode_text = ("复制为新的带编号文件（原文件保持不变）" if mode == OutputMode.COPY
                     else "直接覆盖原始文件（原位改名，音频内容不改写）")
        first, last = plan[0].number, plan[-1].number
        html = (
            "<b>请确认目录与输出方式</b><br>"
            "输出方式：<b>%s</b><br>源目录：%s<br>目标目录：%s<br>"
            "共 <b>%d</b> 个文件，四位编号 %04d–%04d。请仔细核对以下信息。"
            % (mode_text, source_dir, target_dir, len(plan), first, last)
        )
        summary = QLabel(html)
        summary.setWordWrap(True)
        summary.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(summary)

        self.no_rollback_banner = QLabel(
            "⚠ 重要提示：执行后不提供回滚 / 撤销！\n"
            "文件将被直接复制或原位改名，原文件名与目录状态无法自动恢复。"
            "请先核对上方目录并检查下方完整清单，再点击“确认执行”。"
        )
        self.no_rollback_banner.setObjectName("noRollbackBanner")
        self.no_rollback_banner.setWordWrap(True)
        self.no_rollback_banner.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.no_rollback_banner.setStyleSheet(
            "QLabel#noRollbackBanner{background:#FFF7DF;border:2px solid #F3C96B;"
            "border-radius:8px;color:#9A6400;font-size:15px;font-weight:700;padding:11px 14px;}"
        )
        layout.addWidget(self.no_rollback_banner)

        table = QTableWidget(len(plan), 4)
        table.setHorizontalHeaderLabels(["新编号", "原文件名", "新文件名", "操作"])
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        for r, it in enumerate(plan):
            action = {"copy": "复制", "rename": "改为"}.get(it.action, it.action)
            if it.noop:
                action = "无需更改"
            vals = ["%04d" % it.number, it.old_path.name, it.new_name, action]
            for c, v in enumerate(vals):
                table.setItem(r, c, QTableWidgetItem(v))
        layout.addWidget(table, 1)

        warn_lines: list[str] = []
        for w in dict.fromkeys(check.warnings):
            warn_lines.append("提示：" + w)
        if duplicates:
            warn_lines.append("检测到 %d 个待复制文件与目标目录已有文件内容完全相同：" % len(duplicates))
            for d in duplicates[:50]:
                warn_lines.append("  · %s  ==  已有 %s" % (d["new_name"], d["existing_name"]))
            if len(duplicates) > 50:
                warn_lines.append("  … 其余 %d 项省略" % (len(duplicates) - 50))
        if warn_lines or check.errors:
            warn = QTextEdit()
            warn.setReadOnly(True)
            warn.setMaximumHeight(140)
            warn.setPlainText("\n".join(warn_lines + (["错误：" + e for e in check.errors])))
            layout.addWidget(warn)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        ok_btn = buttons.button(QDialogButtonBox.StandardButton.Ok)
        ok_btn.setText("确认执行")
        ok_btn.setObjectName("primaryButton")
        ok_btn.setMinimumHeight(34)
        cancel_btn = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        cancel_btn.setText("取消")
        cancel_btn.setMinimumHeight(34)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


class MainWindow(QMainWindow):
    def __init__(self, images: Optional[list[str]] = None, folder: Optional[str] = None):
        super().__init__()
        self.setWindowTitle("MusicAligner" + __version__)
        icon_file = resources_dir() / "icon.ico"
        if icon_file.is_file():
            self.setWindowIcon(QIcon(str(icon_file)))
        self.resize(1380, 880)
        self.setMinimumSize(1100, 720)
        self.images: list[Path] = []
        self.result: Optional[AnalysisResult] = None
        self.tracks: list[Track] = []
        self.rows: list[ReferenceRow] = []
        self.matches: list[RowMatch] = []
        self.extras: list[int] = []
        self.source_folder: Optional[Path] = None
        self.worker: Optional[QThread] = None
        self._busy = False
        self._build_ui()
        self.setStyleSheet(APP_STYLE)
        self._apply_stage_primary("run")
        if images:
            self.add_images(images)
        if folder:
            self.folder_edit.setText(str(folder))
        self._on_mode_changed()
        self._set_result_controls(False)
        self._update_range_label()

    # ------------------------------------------------------------------ UI
    def _make_card(self, number: str, title: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame(self)
        card.setObjectName("card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(12, 10, 12, 12)
        lay.setSpacing(8)
        header = QHBoxLayout()
        header.setSpacing(4)
        step = QLabel(number)
        step.setObjectName("stepBadge")
        title_label = QLabel(title)
        title_label.setObjectName("cardTitle")
        header.addWidget(step)
        header.addWidget(title_label)
        header.addStretch(1)
        lay.addLayout(header)
        return card, lay

    def _build_ui(self) -> None:
        central = QWidget(self)
        central.setObjectName("centralRoot")
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------------- top compact toolbar ----------------
        top = QFrame()
        top.setObjectName("topBar")
        self.top_bar = top
        tl = QHBoxLayout(top)
        tl.setContentsMargins(16, 8, 16, 8)
        tl.setSpacing(10)
        title = QLabel("MusicAligner" + __version__)
        title.setObjectName("topTitle")
        self.top_title = title
        subtitle = QLabel("本地歌单识别与编号")
        subtitle.setObjectName("topSubtitle")
        self.examples_button = QPushButton("查看截图示例")
        self.help_button = QPushButton("操作说明")
        tl.addWidget(title)
        tl.addWidget(subtitle)
        tl.addStretch(1)
        tl.addWidget(self.examples_button)
        tl.addWidget(self.help_button)
        root.addWidget(top)
        self.examples_button.clicked.connect(self._show_examples)
        self.help_button.clicked.connect(self._show_help)

        # ---------------- body: left config + right workspace ----------------
        body = QWidget()
        bl = QHBoxLayout(body)
        bl.setContentsMargins(16, 12, 16, 12)
        bl.setSpacing(12)

        self.sidebar = QScrollArea()
        self.sidebar.setWidgetResizable(True)
        self.sidebar.setFixedWidth(352)
        self.sidebar.setFrameShape(QFrame.Shape.NoFrame)
        self.sidebar.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        side_widget = QWidget()
        side_widget.setObjectName("sidebarInner")
        side_widget.setStyleSheet("QWidget#sidebarInner{background:transparent;}")
        sv = QVBoxLayout(side_widget)
        sv.setContentsMargins(0, 0, 0, 0)
        sv.setSpacing(12)
        self.sidebar.setWidget(side_widget)
        bl.addWidget(self.sidebar)

        # ① reference screenshots
        card_ref, lr = self._make_card("①", "参考截图")
        self.image_list = QListWidget()
        self.image_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.image_list.setIconSize(QSize(44, 32))
        self.image_list.setUniformItemSizes(True)
        self.image_list.setSpacing(2)
        self.image_list.setFixedHeight(116)
        self.image_list.setToolTip("按歌单顺序上传；建议只保留裁切后的歌曲列表")
        self.image_list.setWordWrap(False)
        self.image_list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        lr.addWidget(self.image_list)
        tb = QHBoxLayout()
        tb.setSpacing(6)
        self.add_images_button = QPushButton("+ 添加截图")
        self.up_button = QPushButton("上移")
        self.down_button = QPushButton("下移")
        self.remove_button = QPushButton("移除")
        tb.addWidget(self.add_images_button, 1)
        tb.addWidget(self.up_button)
        tb.addWidget(self.down_button)
        tb.addWidget(self.remove_button)
        lr.addLayout(tb)
        sv.addWidget(card_ref)
        self.add_images_button.clicked.connect(self._choose_images)
        self.up_button.clicked.connect(lambda: self._move_image(-1))
        self.down_button.clicked.connect(lambda: self._move_image(1))
        self.remove_button.clicked.connect(self._remove_image)

        # ② local music folder
        card_folder, lf = self._make_card("②", "本地音乐目录")
        row = QHBoxLayout()
        row.setSpacing(6)
        self.folder_edit = QLineEdit()
        self.folder_edit.setPlaceholderText(r"example:\example")
        self.folder_button = QPushButton("选择目录...")
        self.folder_button.setMinimumWidth(88)
        row.addWidget(self.folder_edit, 1)
        row.addWidget(self.folder_button)
        lf.addLayout(row)
        fol_hint = QLabel("仅扫描该目录的直接子文件，不会进入子文件夹")
        fol_hint.setObjectName("hintLabel")
        fol_hint.setWordWrap(True)
        lf.addWidget(fol_hint)
        sv.addWidget(card_folder)
        self.folder_button.clicked.connect(self._choose_folder)

        # ⑤ output settings
        card_out, lo = self._make_card("⑤", "输出设置")
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(4)
        grid.setColumnMinimumWidth(0, 76)
        grid.setColumnStretch(1, 1)
        lo.addLayout(grid)

        lbl_mode = QLabel("输出方式")
        lbl_mode.setObjectName("fieldLabel")
        lbl_mode.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        grid.addWidget(lbl_mode, 0, 0)
        self.copy_radio = QRadioButton("复制为新的带编号文件")
        self.copy_radio.setToolTip("复制为新的带编号文件（保留原始文件不动）")
        self.inplace_radio = QRadioButton("直接覆盖原始文件")
        self.inplace_radio.setToolTip("直接覆盖原始文件（在原目录把文件名替换为编号名，不改音频内容）")
        for _radio in (self.copy_radio, self.inplace_radio):
            _radio.setObjectName("optionRadio")
            _radio.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        # Output-mode and numbering-mode are independent radio groups, even though all
        # radios share the same parent card.
        self.copy_radio.setAutoExclusive(False)
        self.inplace_radio.setAutoExclusive(False)
        self.output_group = QButtonGroup(self)
        self.output_group.setExclusive(True)
        self.output_group.addButton(self.copy_radio)
        self.output_group.addButton(self.inplace_radio)
        self.copy_radio.setChecked(True)
        obox = QVBoxLayout()
        obox.setSpacing(4)
        obox.addWidget(self.copy_radio)
        hint_copy = QLabel("保留原始文件不动")
        hint_copy.setObjectName("hintLabel")
        hint_copy.setContentsMargins(22, 0, 0, 0)
        obox.addWidget(hint_copy)
        obox.addWidget(self.inplace_radio)
        hint_inplace = QLabel("在原目录把文件名替换为编号名，不改音频内容")
        hint_inplace.setObjectName("hintLabel")
        hint_inplace.setWordWrap(True)
        hint_inplace.setContentsMargins(22, 0, 0, 0)
        obox.addWidget(hint_inplace)
        grid.addLayout(obox, 0, 1)

        lbl_target = QLabel("复制目标目录")
        lbl_target.setObjectName("fieldLabel")
        grid.addWidget(lbl_target, 1, 0)
        tbox = QHBoxLayout()
        tbox.setSpacing(6)
        self.target_edit = QLineEdit()
        self.target_edit.setPlaceholderText(r"example:\example")
        self.target_button = QPushButton("选择目标...")
        self.target_button.setMinimumWidth(88)
        tbox.addWidget(self.target_edit, 1)
        tbox.addWidget(self.target_button)
        grid.addLayout(tbox, 1, 1)

        lbl_num = QLabel("编号方式")
        lbl_num.setObjectName("fieldLabel")
        lbl_num.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        grid.addWidget(lbl_num, 2, 0)
        self.reorder_radio = QRadioButton("忽略原编号，按图片顺序重新编号")
        self.reorder_radio.setToolTip("忽略原编号，按上传图片中的歌曲顺序从 0001 重新编号")
        self.continue_radio = QRadioButton("续接现有编号")
        self.continue_radio.setToolTip("续接现有编号：从目标目录现有最大编号 + 1 开始（原位改名时取音乐目录）")
        for _radio in (self.reorder_radio, self.continue_radio):
            _radio.setObjectName("optionRadio")
            _radio.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.reorder_radio.setAutoExclusive(False)
        self.continue_radio.setAutoExclusive(False)
        self.numbering_group = QButtonGroup(self)
        self.numbering_group.setExclusive(True)
        self.numbering_group.addButton(self.reorder_radio)
        self.numbering_group.addButton(self.continue_radio)
        self.reorder_radio.setChecked(True)
        nbox = QVBoxLayout()
        nbox.setSpacing(4)
        nbox.addWidget(self.reorder_radio)
        hint_reorder = QLabel("按上传图片中的歌曲顺序，从 0001 开始重新排序")
        hint_reorder.setObjectName("hintLabel")
        hint_reorder.setWordWrap(True)
        hint_reorder.setContentsMargins(22, 0, 0, 0)
        nbox.addWidget(hint_reorder)
        nbox.addWidget(self.continue_radio)
        hint_continue = QLabel("从目标目录现有最大编号 + 1 开始（原位改名时取音乐目录）")
        hint_continue.setObjectName("hintLabel")
        hint_continue.setWordWrap(True)
        hint_continue.setContentsMargins(22, 0, 0, 0)
        nbox.addWidget(hint_continue)
        grid.addLayout(nbox, 2, 1)

        self.range_label = QLabel("")
        self.range_label.setObjectName("hintLabel")
        self.range_label.setWordWrap(True)
        grid.addWidget(self.range_label, 3, 0, 1, 2)
        sv.addWidget(card_out)
        sv.addStretch(1)

        # ④ match results workspace
        self.right_card = QFrame()
        self.right_card.setObjectName("card")
        rr = QVBoxLayout(self.right_card)
        rr.setContentsMargins(12, 10, 12, 12)
        rr.setSpacing(8)
        header = QHBoxLayout()
        header.setSpacing(4)
        step4 = QLabel("④")
        step4.setObjectName("stepBadge")
        title4 = QLabel("匹配结果")
        title4.setObjectName("cardTitle")
        self.summary_label = QLabel("")
        self.summary_label.setObjectName("hintLabel")
        header.addWidget(step4)
        header.addWidget(title4)
        header.addStretch(1)
        header.addWidget(self.summary_label)
        rr.addLayout(header)

        tb2 = QHBoxLayout()
        tb2.setSpacing(8)
        self.change_match_button = QPushButton("改选所选行匹配...")
        self.skip_button = QPushButton("跳过所选行")
        self.reset_button = QPushButton("恢复自动匹配结果")
        tb2.addWidget(self.change_match_button)
        tb2.addWidget(self.skip_button)
        tb2.addWidget(self.reset_button)
        tb2.addStretch(1)
        rr.addLayout(tb2)

        self.result_stack = QStackedWidget()
        self.empty_label = QLabel(EMPTY_TEXT)
        self.empty_label.setObjectName("emptyState")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setWordWrap(True)
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(["#", "截图/行", "识别标题", "识别歌手", "匹配到的本地文件", "分数", "状态"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.table.horizontalHeader().setHighlightSections(False)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(36)
        self.table.verticalHeader().setMinimumSectionSize(34)
        hh = self.table.horizontalHeader()
        hh.setFixedHeight(36)
        for col, width in ((0, 46), (1, 120), (3, 125), (5, 64), (6, 98)):
            hh.setSectionResizeMode(col, QHeaderView.ResizeMode.Fixed)
            self.table.setColumnWidth(col, width)
        hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table.cellDoubleClicked.connect(lambda _r, _c: self._change_selected_match())
        self.table.setItemDelegateForColumn(0, SelectedRowBarDelegate(self.table))
        self.result_stack.addWidget(self.empty_label)
        self.result_stack.addWidget(self.table)
        self.result_stack.setCurrentWidget(self.empty_label)
        rr.addWidget(self.result_stack, 1)
        bl.addWidget(self.right_card, 1)
        root.addWidget(body, 1)

        # ---------------- fixed bottom status/action bar ----------------
        bottom = QFrame()
        bottom.setObjectName("bottomBar")
        self.bottom_bar = bottom
        blay = QHBoxLayout(bottom)
        blay.setContentsMargins(16, 8, 16, 8)
        blay.setSpacing(8)
        self.status_label = QLabel("请先准备裁切后的参考截图，并选择本地音乐目录。")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setMinimumWidth(180)
        self.status_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        blay.addWidget(self.status_label, 1)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedWidth(190)
        self.progress_bar.setFixedHeight(10)
        blay.addWidget(self.progress_bar)
        self.percent_label = QLabel("0%")
        self.percent_label.setObjectName("hintLabel")
        self.percent_label.setFixedWidth(44)
        self.percent_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        blay.addWidget(self.percent_label)
        blay.addSpacing(4)
        self.run_button = QPushButton("③ 开始识别并匹配")
        self.run_button.setMinimumWidth(160)
        self.run_button.setMinimumHeight(38)
        self.run_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview_button = QPushButton("⑥ 生成计划预览并执行...")
        self.preview_button.setMinimumWidth(220)
        self.preview_button.setMinimumHeight(38)
        self.preview_button.setCursor(Qt.CursorShape.PointingHandCursor)
        blay.addWidget(self.run_button)
        blay.addWidget(self.preview_button)
        root.addWidget(bottom)

        # signals
        self.run_button.clicked.connect(self._start_analysis)
        self.preview_button.clicked.connect(self._preview_and_execute)
        self.copy_radio.toggled.connect(self._on_mode_changed)
        self.target_button.clicked.connect(self._choose_target)
        self.reorder_radio.toggled.connect(self._update_range_label)
        self.continue_radio.toggled.connect(self._update_range_label)
        self.folder_edit.textChanged.connect(self._update_range_label)
        self.target_edit.textChanged.connect(self._update_range_label)
        self.change_match_button.clicked.connect(self._change_selected_match)
        self.skip_button.clicked.connect(self._skip_selected)
        self.reset_button.clicked.connect(self._reset_matches)

    # ------------------------------------------------------------ utilities
    def _show_examples(self) -> None:
        ScreenshotExamplesDialog(self).exec()

    def _show_help(self) -> None:
        HelpDialog(self).exec()

    def _set_button_role(self, button: QPushButton, primary: bool) -> None:
        button.setObjectName("primaryButton" if primary else "secondaryButton")
        button.style().unpolish(button)
        button.style().polish(button)
        button.update()

    def _apply_stage_primary(self, stage: str) -> None:
        """Only one solid-blue primary button at a time: stage 3 run or stage 6 preview."""
        if stage == "preview":
            self._set_button_role(self.run_button, False)
            self._set_button_role(self.preview_button, True)
        else:
            self._set_button_role(self.run_button, True)
            self._set_button_role(self.preview_button, False)
        self._primary_stage = stage

    def _set_result_controls(self, enabled: bool) -> None:
        for b in (self.change_match_button, self.skip_button, self.reset_button):
            b.setEnabled(enabled)
        self.preview_button.setEnabled(enabled and not self._busy)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.run_button.setEnabled(not busy)
        self.preview_button.setEnabled((not busy) and self.result is not None)
        for b in (self.add_images_button, self.remove_button, self.up_button, self.down_button,
                  self.folder_button, self.target_button, self.copy_radio, self.inplace_radio,
                  self.reorder_radio, self.continue_radio, self.change_match_button,
                  self.skip_button, self.reset_button):
            b.setEnabled(not busy)
        self._on_mode_changed()

    def _current_mode(self) -> OutputMode:
        return OutputMode.COPY if self.copy_radio.isChecked() else OutputMode.INPLACE

    def _mode_target_dir(self) -> Optional[Path]:
        if self._current_mode() == OutputMode.INPLACE:
            f = self.folder_edit.text().strip()
            return Path(f) if f else None
        t = self.target_edit.text().strip()
        return Path(t) if t else None

    def _on_mode_changed(self, *_args) -> None:
        copy = self.copy_radio.isChecked()
        self.target_edit.setEnabled(copy)
        self.target_button.setEnabled(copy and not self._is_busy())
        self._update_range_label()

    def _is_busy(self) -> bool:
        return self._busy or (self.worker is not None and self.worker.isRunning())

    def _effective_start_number(self) -> Optional[int]:
        """Resolve the first number from the selected numbering strategy and directory."""
        if self.continue_radio.isChecked():
            directory = self._mode_target_dir()
            if directory is None:
                return None
            try:
                return resolve_start_number(NumberingMode.CONTINUE, directory)
            except PlanError:
                return MAX_NUMBER + 1  # sentinel: existing max is already 9999
        return 1

    def _update_range_label(self, *_args) -> None:
        start = self._effective_start_number()
        n = len(self.plan_row_indices()) if self.result is not None else 0
        if start is None:
            self.range_label.setText("续接现有编号：请先选择有效目录。")
        elif start > MAX_NUMBER:
            self.range_label.setText("目录现有最大编号已到 9999，无法继续使用四位编号。")
        elif self.range_label is not None and self.continue_radio.isChecked():
            if n:
                self.range_label.setText("续接现有编号：将从 %04d 开始，编号为 %04d–%04d（共 %d 个匹配项）。"
                                         % (start, start, start + n - 1, n))
            else:
                self.range_label.setText("续接现有编号：将从 %04d 开始。" % start)
        elif n:
            self.range_label.setText("忽略原编号按图片顺序重排：将编号为 %04d–%04d（共 %d 个匹配项）。"
                                     % (start, start + n - 1, n))
        else:
            self.range_label.setText("忽略原编号按图片顺序重排：将从 0001 开始。")

    def plan_row_indices(self) -> list[int]:
        return [m.row_index for m in self.matches if m.track_index is not None]

    # ---------------------------------------------------------- image list
    def _refresh_images(self) -> None:
        self.image_list.clear()
        for i, p in enumerate(self.images):
            icon = QIcon()
            try:
                pm = QPixmap(str(p))
                if not pm.isNull():
                    icon = QIcon(pm.scaled(88, 64, Qt.AspectRatioMode.KeepAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation))
            except Exception:
                icon = QIcon()
            it = QListWidgetItem(icon, "%d. %s" % (i + 1, p.name))
            it.setToolTip(str(p))
            it.setSizeHint(QSize(0, 38))
            self.image_list.addItem(it)
        if self.images and self.image_list.currentRow() < 0:
            self.image_list.setCurrentRow(0)

    def add_images(self, paths) -> None:
        for p in paths:
            p = Path(p)
            if p.is_file() and p not in self.images:
                self.images.append(p)
        self._refresh_images()

    def _choose_images(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择参考截图（可多选）", "",
            "图片 (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff);;所有文件 (*.*)",
        )
        if files:
            self.add_images(files)

    def _move_image(self, delta: int) -> None:
        r = self.image_list.currentRow()
        nr = r + delta
        if r < 0 or nr < 0 or nr >= len(self.images):
            return
        self.images[r], self.images[nr] = self.images[nr], self.images[r]
        self._refresh_images()
        self.image_list.setCurrentRow(nr)

    def _remove_image(self) -> None:
        r = self.image_list.currentRow()
        if 0 <= r < len(self.images):
            del self.images[r]
            self._refresh_images()

    # --------------------------------------------------------- folder paths
    def _choose_folder(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "选择本地音乐目录")
        if d:
            self.folder_edit.setText(str(Path(d)))
            if not self.target_edit.text().strip():
                self.target_edit.setText(str(Path(d).parent / (Path(d).name + "_numbered")))

    def _choose_target(self) -> None:
        d = QFileDialog.getExistingDirectory(self, "选择复制目标目录")
        if d:
            self.target_edit.setText(str(Path(d)))

    # ------------------------------------------------------------- analysis
    def _start_analysis(self) -> None:
        if self._is_busy():
            return
        if not self.images:
            QMessageBox.information(self, "提示", "请先添加参考截图。")
            return
        folder_text = self.folder_edit.text().strip()
        if not folder_text or not Path(folder_text).is_dir():
            QMessageBox.information(self, "提示", "请先选择有效的本地音乐目录。")
            return
        self.source_folder = Path(folder_text)
        self.progress_bar.setValue(0)
        self.percent_label.setText("0%")
        self.status_label.setText("正在识别与匹配...")
        self.table.setRowCount(0)
        self.result = None
        self.rows = []
        self.tracks = []
        self.matches = []
        self.extras = []
        self._apply_stage_primary("run")
        self._set_result_controls(False)
        self.empty_label.setText("正在识别与匹配，请稍候...")
        self.result_stack.setCurrentWidget(self.empty_label)
        self.summary_label.setText("")
        self.worker = AnalysisWorker(list(self.images), self.source_folder)
        self._set_busy(True)
        self.worker.progress.connect(self._on_progress)
        self.worker.succeeded.connect(self._on_analysis_done)
        self.worker.failed.connect(self._on_worker_failed)
        self.worker.start()

    def _on_progress(self, msg: str, pct: int) -> None:
        self.progress_bar.setValue(max(0, min(100, int(pct))))
        self.percent_label.setText("%d%%" % max(0, min(100, int(pct))))
        self.status_label.setText(msg)

    def _on_worker_failed(self, message: str) -> None:
        self.worker = None
        self._set_busy(False)
        self.progress_bar.setValue(0)
        self.percent_label.setText("0%")
        self.status_label.setText("任务失败。")
        if self.result is None:
            self.empty_label.setText(EMPTY_TEXT)
            self.result_stack.setCurrentWidget(self.empty_label)
        self._apply_stage_primary("preview" if self.result is not None else "run")
        QMessageBox.critical(self, "出错了", message)

    def _on_analysis_done(self, result: AnalysisResult) -> None:
        self.worker = None
        self.result = result
        self._busy = False
        self._set_busy(False)
        self.rows = result.rows
        self.tracks = result.tracks
        self.matches = result.matching.matches
        self.extras = result.matching.extras
        self.progress_bar.setValue(100)
        self.percent_label.setText("100%")
        auto = sum(x.status == "auto" for x in self.matches)
        review = sum(x.status == "review" for x in self.matches)
        missing = sum(x.track_index is None for x in self.matches)
        self.status_label.setText(
            "分析完成：共 %d 行；自动匹配 %d，需复核 %d，未匹配 %d；待复核 %d 项，可生成预览。"
            % (len(self.rows), auto, review, missing, review)
        )
        self._refresh_table()
        self._set_result_controls(bool(self.rows))
        self._apply_stage_primary("preview")
        self._update_range_label()

    # ---------------------------------------------------------------- table
    def _refresh_table(self) -> None:
        self.table.setRowCount(len(self.rows))
        for i, (row, m) in enumerate(zip(self.rows, self.matches)):
            vals = [
                "%04d" % (i + 1),
                "%d·%d" % (row.image_index + 1, row.row_in_image),
                row.title or "（未识别）",
                row.artist or "",
                self.tracks[m.track_index].filename if m.track_index is not None else "—",
                ("%.2f" % m.score) if m.track_index is not None else "",
            ]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if m.track_index is None:
                    it.setForeground(QColor("#64748B"))
                if c in (2, 4):
                    it.setToolTip(v)
                self.table.setItem(i, c, it)
            # status badge
            bg, border, fg, default_label = BADGE_STYLES.get(
                m.status, ("#F1F5F9", "#CBD5E1", "#64748B", STATUS_LABELS.get(m.status, m.status)))
            label = default_label
            holder = QWidget()
            holder.setStyleSheet("background:transparent;")
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(6, 5, 6, 5)
            hl.setSpacing(0)
            badge = QLabel(label)
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            badge.setStyleSheet(
                "QLabel{background:%s;border:1px solid %s;border-radius:10px;color:%s;"
                "font-size:12px;font-weight:600;padding:1px 7px;}" % (bg, border, fg)
            )
            hl.addWidget(badge)
            hl.addStretch(1)
            self.table.setCellWidget(i, 6, holder)
            self.table.setRowHeight(i, 36)
        self.result_stack.setCurrentWidget(self.table if self.rows else self.empty_label)
        if not self.rows:
            self.empty_label.setText(EMPTY_TEXT)
        self.summary_label.setText("本地未匹配文件：%d 个" % len(self.extras))

    def _current_row(self) -> Optional[int]:
        r = self.table.currentRow()
        if r < 0 or r >= len(self.rows):
            return None
        return r

    def _change_selected_match(self) -> None:
        if self.result is None:
            return
        r = self._current_row()
        if r is None:
            QMessageBox.information(self, "提示", "请先在结果表中选中一行。")
            return
        current = self.matches[r].track_index
        dlg = TrackPickerDialog(self, self.tracks, current)
        if dlg.exec() != QDialog.DialogCode.Accepted or dlg.selected_index is None:
            return
        chosen = dlg.selected_index
        # One file can be assigned to only one row: release it from any other row first.
        for k, m in enumerate(self.matches):
            if k != r and m.track_index == chosen:
                self.matches[k] = RowMatch(row_index=k, track_index=None, status="missing")
        self.matches[r] = manual_match_for_row(self.rows[r], self.tracks[chosen])
        self._refresh_table()
        self.table.selectRow(r)
        self._status_custom("已人工改选第 %d 行。" % (r + 1))

    def _skip_selected(self) -> None:
        if self.result is None:
            return
        r = self._current_row()
        if r is None:
            QMessageBox.information(self, "提示", "请先在结果表中选中一行。")
            return
        self.matches[r] = RowMatch(row_index=r, track_index=None, status="manual_skip")
        self._refresh_table()
        self.table.selectRow(r)
        self._status_custom("已跳过第 %d 行（不参与编号）。" % (r + 1))

    def _reset_matches(self) -> None:
        if self.result is None:
            return
        mr = assign_matches(self.rows, self.tracks)
        self.matches = mr.matches
        self.extras = mr.extras
        self._refresh_table()
        self._status_custom("已恢复自动匹配结果。")

    def _status_custom(self, msg: str) -> None:
        auto = sum(x.status == "auto" for x in self.matches)
        review = sum(x.status == "review" for x in self.matches)
        missing = sum(x.track_index is None for x in self.matches)
        self.status_label.setText("%s  当前：自动 %d，需复核 %d，未匹配/跳过 %d。" % (msg, auto, review, missing))

    # -------------------------------------------------------------- execute
    def _preview_and_execute(self) -> None:
        if self.result is None or self._is_busy():
            return
        if not self.rows:
            return
        mode = self._current_mode()
        target = self._mode_target_dir()
        if target is None:
            QMessageBox.information(self, "提示", "请先选择复制目标目录。" if mode == OutputMode.COPY else "请先选择音乐目录。")
            return
        if mode == OutputMode.COPY and not self.target_edit.text().strip():
            QMessageBox.information(self, "提示", "复制模式需要选择目标目录。")
            return
        start = self._effective_start_number()
        if start is None or start > MAX_NUMBER:
            QMessageBox.warning(self, "无法确定起始编号",
                                "续接模式需要目录中现有最大四位编号不超过 9998。请检查目录，或改用“忽略原编号按图片顺序重新编号”。")
            return
        try:
            plan = build_plan(self.rows, self.tracks, self.matches, mode, start, target)
        except PlanError as exc:
            QMessageBox.warning(self, "无法生成计划", str(exc))
            return
        if not plan:
            QMessageBox.information(self, "提示", "当前没有匹配到任何文件，无法生成执行计划。")
            return
        check = check_plan(plan, mode)
        if not check.ok:
            QMessageBox.warning(self, "预检未通过", "\n".join(check.errors[:15]))
            return
        dups: list[dict] = []
        if mode == OutputMode.COPY:
            try:
                self.setCursor(Qt.CursorShape.WaitCursor)
                QApplication.processEvents()
                dups = find_existing_content_duplicates(plan)
            finally:
                self.unsetCursor()
        source_dir = str(self._folder_path())
        target_dir_text = str(target)
        dlg = PlanPreviewDialog(self, plan, mode, source_dir, target_dir_text, check, dups)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            self.status_label.setText("已取消执行，未修改任何文件。")
            return
        self._set_busy(True)
        self.progress_bar.setValue(0)
        self.percent_label.setText("0%")
        self.status_label.setText("正在执行...")
        self.worker = ExecutionWorker(plan, mode)
        self.worker.progress.connect(self._on_progress)
        self.worker.succeeded.connect(self._on_exec_done)
        self.worker.failed.connect(self._on_worker_failed)
        self.worker.start()

    def _folder_path(self) -> Path:
        return Path(self.folder_edit.text().strip())

    def _on_exec_done(self, report: ExecutionReport) -> None:
        self.worker = None
        self._set_busy(False)
        self.progress_bar.setValue(100)
        self.percent_label.setText("100%")
        if report.failed:
            self.status_label.setText("执行中断：成功 %d，失败 %d。" % (len(report.succeeded), len(report.failed)))
            first = report.failed[0]
            QMessageBox.warning(
                self, "执行未完全成功",
                "成功 %d 个，失败 %d 个。\n未提供回滚，请查看以下错误：\n%s\n%s"
                % (len(report.succeeded), len(report.failed), first.get("new", ""), first.get("error", "")),
            )
        else:
            mode_text = "复制为新的带编号文件" if report.mode == OutputMode.COPY.value else "原位改名"
            self.status_label.setText(
                "执行完成：%s %d 个文件，SHA-256 校验通过 %d 个。"
                % (mode_text, len(report.succeeded), report.verified)
            )
            QMessageBox.information(
                self, "执行完成",
                "%s完成：成功 %d 个，校验通过 %d 个。\n目录：%s"
                % (mode_text, len(report.succeeded), report.verified, report.directory),
            )
        # Require a fresh analysis before another run.
        self._set_result_controls(False)
        self.preview_button.setEnabled(False)
        self._apply_stage_primary("run")

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._is_busy():
            QMessageBox.information(self, "任务进行中", "后台任务仍在运行，请等待完成后再关闭窗口。")
            event.ignore()
            return
        super().closeEvent(event)


def main(images: Optional[list[str]] = None, folder: Optional[str] = None) -> int:
    app = QApplication.instance() or QApplication([sys.argv[0]])
    app.setStyle("Fusion")
    app.setApplicationName("MusicAligner")
    app.setApplicationVersion(__version__)
    icon_file = resources_dir() / "icon.ico"
    if icon_file.is_file():
        app.setWindowIcon(QIcon(str(icon_file)))
    win = MainWindow(images=images, folder=folder)
    win.show()
    return int(app.exec())
