# -*- coding: utf-8 -*-
"""Local music directory scanning and filename parsing."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from .models import Track

# Compound wrappers (.kgg.m4a, .kgm.mp3) must be matched before plain audio extensions.
AUDIO_EXT_RE = re.compile(
    r"\.(?:kgg\.m4a|kgm\.mp3|kgm\.m4a|kgg\.mp3|kgg\.flac|kgm\.flac|"
    r"m4a|mp3|flac|aac|ogg|opus|wav|wma|ape|mka)$",
    re.IGNORECASE,
)
# New files use four-digit numbers. Three-digit prefixes from older versions are
# still recognized as legacy input so existing libraries can be read and migrated.
PREFIX_RE = re.compile(r"^(\d{4}|\d{3}) (.+)$", re.DOTALL)


def is_audio_filename(name: str) -> bool:
    return bool(AUDIO_EXT_RE.search(name))


def parse_number_prefix(name: str) -> tuple[Optional[int], str]:
    """Return (original number or None, filename without the numbered prefix)."""
    m = PREFIX_RE.match(name)
    if m:
        return int(m.group(1)), m.group(2)
    return None, name


def split_artist_title(stem: str) -> tuple[str, str]:
    """Split an audio basename into (artist, title).

    The conventional separator is ' - '. If there are several, the first one is
    used, which matches the naming convention used in the target collections.
    """
    if " - " in stem:
        artist, title = stem.split(" - ", 1)
        return artist.strip(), title.strip()
    return "", stem.strip()


def _read_metadata(path: Path) -> tuple[str, str]:
    try:
        from tinytag import TinyTag

        tag = TinyTag.get(str(path))
        title = (getattr(tag, "title", "") or "").strip()
        artist = (getattr(tag, "artist", "") or "").strip()
        return title, artist
    except Exception:
        return "", ""


def scan_library(folder: Path | str, read_metadata: bool = True) -> list[Track]:
    """Scan direct-child audio files of *folder*. Subdirectories are never touched."""
    folder = Path(folder)
    if not folder.is_dir():
        raise NotADirectoryError(str(folder))
    entries = sorted((p for p in folder.iterdir() if p.is_file()), key=lambda p: p.name)
    tracks: list[Track] = []
    for p in entries:
        if not is_audio_filename(p.name):
            continue
        num, base_name = parse_number_prefix(p.name)
        m = AUDIO_EXT_RE.search(base_name)
        ext = m.group(0) if m else ""
        stem = base_name[: m.start()] if m else base_name
        artist, title = split_artist_title(stem)
        meta_title = meta_artist = ""
        if read_metadata:
            meta_title, meta_artist = _read_metadata(p)
        try:
            size = p.stat().st_size
        except OSError:
            size = 0
        tracks.append(
            Track(
                index=len(tracks),
                path=p,
                filename=p.name,
                original_number=num,
                base_name=base_name,
                stem=stem,
                extension=ext,
                artist=artist,
                title=title,
                size=size,
                metadata_title=meta_title,
                metadata_artist=meta_artist,
            )
        )
    return tracks


def max_existing_number(folder: Path | str) -> int:
    """Largest existing 3- or 4-digit prefix among direct-child files (0 if none)."""
    folder = Path(folder)
    if not folder.is_dir():
        return 0
    best = 0
    for p in folder.iterdir():
        if not p.is_file():
            continue
        m = re.match(r"^(\d{3,4}) ", p.name)
        if m:
            best = max(best, int(m.group(1)))
    return best


def track_display_candidates(track: Track) -> list[str]:
    """Titles/artists usable for matching, including optional metadata aliases."""
    titles = [track.title]
    if track.metadata_title and track.metadata_title not in titles:
        titles.append(track.metadata_title)
    return titles


def track_artist_candidates(track: Track) -> list[str]:
    artists = [a for a in (track.artist, track.metadata_artist) if a]
    return artists
