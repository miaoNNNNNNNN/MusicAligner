# -*- coding: utf-8 -*-
"""Score reference rows against local tracks and solve a global one-to-one assignment."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy.optimize import linear_sum_assignment

from .library import track_artist_candidates, track_display_candidates
from .models import ReferenceRow, RowMatch, Track
from .normalize import best_artist_similarity, best_title_similarity

UNMATCHED_THRESHOLD = 0.62
ARTIST_WEIGHT = 0.32
AUTO_TITLE_MIN = 0.88
AUTO_SCORE_MIN = 1.02
AUTO_MARGIN_MIN = 0.06


def _row_titles(row: ReferenceRow) -> list[str]:
    vals = [row.title, *row.title_variants]
    return list(dict.fromkeys(v for v in vals if v and v.strip()))


def _row_artists(row: ReferenceRow) -> list[str]:
    vals = [row.artist, *row.artist_variants]
    return list(dict.fromkeys(v for v in vals if v and v.strip()))


def score_pair(row: ReferenceRow, track: Track) -> tuple[float, float, float]:
    """Return (total_score, title_similarity, artist_similarity)."""
    titles = _row_titles(row)
    t_titles = track_display_candidates(track)
    ts, _, _ = best_title_similarity(titles, t_titles)
    artists = _row_artists(row)
    t_artists = track_artist_candidates(track)
    if artists and t_artists:
        asim = max(best_artist_similarity(artists, ta) for ta in t_artists)
    else:
        asim = 0.0
    return float(ts + ARTIST_WEIGHT * asim), float(ts), float(asim)


def _score_row(row: ReferenceRow, tracks: Sequence[Track]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n = len(tracks)
    total = np.zeros(n, dtype=np.float64)
    ts_arr = np.zeros(n, dtype=np.float64)
    as_arr = np.zeros(n, dtype=np.float64)
    for j, t in enumerate(tracks):
        total[j], ts_arr[j], as_arr[j] = score_pair(row, t)
    return total, ts_arr, as_arr


@dataclass
class MatchingResult:
    matches: list[RowMatch]
    extras: list[int]
    score_matrix: np.ndarray  # shape (rows, tracks)

    @property
    def review_count(self) -> int:
        return sum(m.status == "review" for m in self.matches)

    @property
    def missing_count(self) -> int:
        return sum(m.track_index is None for m in self.matches)


def classify_match(total: float, ts: float, artist: float, margin: float) -> str:
    if ts >= AUTO_TITLE_MIN and total >= AUTO_SCORE_MIN and margin >= AUTO_MARGIN_MIN:
        return "auto"
    if ts >= 0.96 and artist >= 0.5 and total >= 1.10 and margin >= 0.08:
        return "auto"
    return "review"


def assign_matches(rows: Sequence[ReferenceRow], tracks: Sequence[Track]) -> MatchingResult:
    """Globally assign each reference row to at most one track.

    A dummy "unmatched" column is added for every row. Matching a real track is
    worthwhile only if its score exceeds UNMATCHED_THRESHOLD; low-confidence
    assignments are kept but labelled ``review`` for the human reviewer.
    """
    n, m = len(rows), len(tracks)
    score = np.zeros((n, m), dtype=np.float64)
    ts_mat = np.zeros((n, m), dtype=np.float64)
    as_mat = np.zeros((n, m), dtype=np.float64)
    for i, row in enumerate(rows):
        score[i], ts_mat[i], as_mat[i] = _score_row(row, tracks)

    if n == 0:
        return MatchingResult([], list(range(m)), score)
    if m == 0:
        return MatchingResult(
            [RowMatch(row_index=i, track_index=None, status="missing") for i in range(n)],
            [], score,
        )

    cost = np.empty((n, m + n), dtype=np.float64)
    cost[:, :m] = -score
    cost[:, m:] = 1.0e6
    for i in range(n):
        cost[i, m + i] = -UNMATCHED_THRESHOLD
    ri, ci = linear_sum_assignment(cost)
    chosen: dict[int, int] = {}
    for r, c in zip(ri.tolist(), ci.tolist()):
        if c < m and score[r, c] >= UNMATCHED_THRESHOLD - 1e-12:
            chosen[r] = c

    matches: list[RowMatch] = []
    used: set[int] = set()
    for i in range(n):
        j = chosen.get(i)
        if j is None:
            # report the best candidate score for information only
            best_score = float(score[i].max()) if m else 0.0
            matches.append(RowMatch(row_index=i, track_index=None, score=best_score,
                                    status="missing"))
            continue
        used.add(j)
        best = float(score[i, j])
        row_scores = score[i].copy()
        row_scores[j] = -1.0
        second = float(row_scores.max()) if m > 1 else 0.0
        margin = best - second
        ts = float(ts_mat[i, j])
        artist = float(as_mat[i, j])
        status = classify_match(best, ts, artist, margin)
        matches.append(RowMatch(row_index=i, track_index=j, score=best, title_sim=ts,
                                artist_sim=artist, margin=margin, status=status))
    extras = [j for j in range(m) if j not in used]
    return MatchingResult(matches, extras, score)


def manual_match_for_row(row: ReferenceRow, track: Track) -> RowMatch:
    total, ts, artist = score_pair(row, track)
    return RowMatch(row_index=row.index, track_index=track.index, score=total,
                    title_sim=ts, artist_sim=artist, margin=0.0, status="manual")
