# -*- coding: utf-8 -*-
"""Plain data objects shared by the core engine and the GUI."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Any, Optional


class OutputMode(str, Enum):
    COPY = "copy"       # copy into numbered new files, originals untouched
    INPLACE = "inplace"  # rename original files in place (old filenames replaced)


class NumberingMode(str, Enum):
    REORDER = "reorder"     # ignore existing numbers, restart from 1 in reference-image order
    CONTINUE = "continue"   # continue after the largest existing number in the relevant directory


STATUS_LABELS = {
    "auto": "自动匹配",
    "review": "需复核",
    "missing": "未匹配",
    "manual": "人工改选",
    "manual_skip": "已跳过",
}


@dataclass
class ReferenceRow:
    """One song row recognized from a reference screenshot."""

    index: int                         # 0-based index across all images
    image_index: int                   # 0-based image index in the user's ordered list
    image_path: str
    row_in_image: int                  # 1-based row number within the image
    anchor_y: int                      # top y of the detected title band
    row_top: int
    row_bottom: int
    title: str = ""
    artist: str = ""
    confidence: float = 0.0
    title_variants: list[str] = field(default_factory=list)
    artist_variants: list[str] = field(default_factory=list)
    layout_mode: str = "generic"       # generic recognition is the only mode

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Track:
    """One local audio file candidate."""

    index: int
    path: Path
    filename: str
    original_number: Optional[int]
    base_name: str                     # filename with an old 3-digit prefix removed
    stem: str                          # base_name without trailing audio extension
    extension: str                     # original extension suffix, e.g. ".kgg.m4a"
    artist: str
    title: str
    size: int = 0
    metadata_title: str = ""
    metadata_artist: str = ""

    @property
    def display_name(self) -> str:
        return self.filename

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["path"] = str(self.path)
        return d


@dataclass
class RowMatch:
    """Result of matching one ReferenceRow to one Track (or to nothing)."""

    row_index: int
    track_index: Optional[int]
    score: float = 0.0
    title_sim: float = 0.0
    artist_sim: float = 0.0
    margin: float = 0.0
    status: str = "missing"             # auto / review / missing / manual / manual_skip

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PlanItem:
    row_index: int
    track_index: int
    number: int
    image_index: int
    row_in_image: int
    title: str
    artist: str
    matched_filename: str
    old_path: Path
    new_name: str
    new_path: Path
    action: str                         # "copy" or "rename"
    noop: bool = False

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["old_path"] = str(self.old_path)
        d["new_path"] = str(self.new_path)
        return d


@dataclass
class ExecutionReport:
    mode: str
    directory: str
    total: int = 0
    succeeded: list[str] = field(default_factory=list)
    failed: list[dict[str, str]] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    verified: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PlanCheckResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    needs_staging: bool = False

    @property
    def ok(self) -> bool:
        return not self.errors
