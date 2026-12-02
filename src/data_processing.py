"""
Data loading, validation and standardisation for the UK Top 50 project.

Pipeline (follows the project brief, step 1):
    1. Parse dates (dd-mm-yyyy) and validate the daily Top 50 snapshots
    2. Normalise artist names
    3. Split multi-artist collaborations on the "&" delimiter
    4. Derive analysis features (rank group, duration bucket, ...)

Two tables are produced:
    tracks  - one row per playlist slot (date x position)
    credits - one row per artist credit (a slot with 3 artists -> 3 rows)
"""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "Atlantic_United_Kingdom.csv"
ORIGIN_PATH = ROOT / "data" / "artist_origin_lookup.csv"

DELIMITER = "&"

# Acts whose official name contains the delimiter. They are protected so they
# are NOT split into two artists.
PROTECTED_ACTS = [
    "Chase & Status",
    "Earth, Wind & Fire",
    "Baddiel, Skinner & Lightning Seeds",
    'Bobby "Boris" Pickett & The Crypt-Kickers',
    "Richy Mitch & The Coal Miners",
    "Florence & The Machine",
    "Years & Years",
    "Mumford & Sons",
    "Simon & Garfunkel",
    "Hall & Oates",
    "Kool & The Gang",
]

# Credit tokens that are edit labels, not artists
NON_ARTIST_TOKENS = ["sped up + slowed", "sped up", "slowed"]

# Alias fixes for inconsistent credits found during validation
ALIASES = {
    "Baddiel, Skinner & Lightning Seeds & The Lightning Seeds": "Baddiel, Skinner & Lightning Seeds",
}

# Featured-artist markers inside song titles, e.g. "Karma (feat. Ice Spice)"
TITLE_COLLAB_RE = re.compile(r"[\(\[]\s*(?:feat\.?|ft\.?|featuring|with)\s+[^)\]]+[\)\]]", re.I)

RANK_ORDER = ["Top 10", "11-25", "26-50"]
DURATION_ORDER = ["Short (<3 min)", "Medium (3-4 min)", "Long (>4 min)"]
POP_ORDER = ["Below 80", "80-89", "90+"]
ALBUM_SIZE_ORDER = ["1 track", "2-6", "7-12", "13-20", "21+"]


def _clean_text(s: str) -> str:
    s = unicodedata.normalize("NFKC", str(s))
    s = s.replace("\u2019", "'")
    return re.sub(r"\s+", " ", s).strip()


def load_raw(path: Path | str = DATA_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def validate(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Validate the daily Top 50 snapshots and return (clean_df, report)."""
    df = raw.copy()
    report: dict = {"raw_rows": len(df)}

    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
    report["unparseable_dates"] = int(df["date"].isna().sum())
    df = df.dropna(subset=["date"])

    # Days that do not contain exactly 50 rows
    per_day = df.groupby("date").size()
    report["days_not_50_rows"] = {str(d.date()): int(n) for d, n in per_day[per_day != 50].items()}

    # Duplicate (date, position) rows -> repeated snapshot
    dup_mask = df.duplicated(["date", "position"], keep="first")
    report["duplicate_slots_removed"] = int(dup_mask.sum())
    df = df[~dup_mask]

    per_day = df.groupby("date").size()
    report["days_after_cleaning"] = int(per_day.size)
    report["all_days_have_50"] = bool((per_day == 50).all())
    full_range = pd.date_range(df["date"].min(), df["date"].max())
    missing = full_range.difference(per_day.index)
    report["missing_calendar_days"] = [str(d.date()) for d in missing]
    report["date_min"] = str(df["date"].min().date())
    report["date_max"] = str(df["date"].max().date())

    report["position_out_of_range"] = int((~df["position"].between(1, 50)).sum())
    report["null_cells"] = int(df.isna().sum().sum())

    # popularity == 0 is a data glitch (e.g. re-released catalogue); treat as missing
    report["popularity_zero_rows"] = int((df["popularity"] == 0).sum())
    df["popularity"] = df["popularity"].astype(float)
    df.loc[df["popularity"] == 0, "popularity"] = np.nan

    report["very_short_tracks_lt_60s"] = int((df["duration_ms"] < 60_000).sum())
    report["very_long_tracks_gt_8min"] = int((df["duration_ms"] > 480_000).sum())
    report["clean_rows"] = len(df)
    return df.reset_index(drop=True), report


def normalise_artists(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Standardise artist strings: whitespace, unicode, casing variants, aliases."""
    df = df.copy()
    df["artist_raw"] = df["artist"]
    df["artist"] = df["artist"].map(_clean_text)
    df["song"] = df["song"].map(_clean_text)

    # remove edit labels like "& sped up + slowed"
    def strip_tokens(a: str) -> str:
        for tok in NON_ARTIST_TOKENS:
            a = re.sub(rf"\s*&\s*{re.escape(tok)}\s*$", "", a, flags=re.I)
        return a

    df["artist"] = df["artist"].map(strip_tokens).replace(ALIASES)

    # case-variant consolidation: keep the most frequent spelling
    before = df["artist"].nunique()
    counts = df["artist"].value_counts()
    canon: dict[str, str] = {}
    for name in counts.index:  # most frequent first
        canon.setdefault(name.casefold(), name)
    df["artist"] = df["artist"].map(lambda n: canon[n.casefold()])
    return df, {"artist_strings_before": int(before), "artist_strings_after": int(df["artist"].nunique())}


def split_artists(artist: str) -> list[str]:
    """Split a credit string on '&', protecting acts whose names contain '&'."""
    placeholders: dict[str, str] = {}
    text = artist
    for i, act in enumerate(sorted(PROTECTED_ACTS, key=len, reverse=True)):
        if act in text:
            key = f"@@ACT{i}@@"
            placeholders[key] = act
            text = text.replace(act, key)
    parts = []
    for p in text.split(DELIMITER):
        p = p.strip()
        for k, v in placeholders.items():
            p = p.replace(k, v)
        if p:
            parts.append(p)
    # de-duplicate while preserving order
    seen, result = set(), []
    for p in parts:
        if p.casefold() not in seen:
            seen.add(p.casefold())
            result.append(p)
    return result


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["artist_list"] = df["artist"].map(split_artists)
    df["n_artists"] = df["artist_list"].map(len)
    df["is_collab"] = df["n_artists"] > 1
    df["collab_type"] = np.where(df["is_collab"], "Collaboration", "Solo")
    # Sensitivity flag: also catches "(feat. X)" / "(with X)" in the title
    df["is_collab_ext"] = df["is_collab"] | df["song"].str.contains(TITLE_COLLAB_RE)

    df["rank_group"] = pd.cut(df["position"], bins=[0, 10, 25, 50], labels=RANK_ORDER).astype(str)
    df["is_top10"] = df["position"] <= 10

    df["duration_min"] = df["duration_ms"] / 60_000
    df["duration_bucket"] = pd.cut(
        df["duration_ms"], bins=[0, 180_000, 240_000, np.inf], labels=DURATION_ORDER, right=False
    ).astype(str)

    df["popularity_bucket"] = pd.cut(df["popularity"], bins=[-1, 79, 89, 100], labels=POP_ORDER).astype(object)
    df["album_size_bucket"] = pd.cut(
        df["total_tracks"], bins=[0, 1, 6, 12, 20, np.inf], labels=ALBUM_SIZE_ORDER
    ).astype(str)

    df["explicit_label"] = np.where(df["is_explicit"], "Explicit", "Clean")
    df["album_type"] = df["album_type"].str.title()
    df["month"] = df["date"].dt.to_period("M").dt.to_timestamp()
    df["row_id"] = np.arange(len(df))
    return df


def build_credits(tracks: pd.DataFrame) -> pd.DataFrame:
    """One row per artist credit (collaborations are exploded)."""
    cred = tracks.explode("artist_list").rename(columns={"artist_list": "credit_artist"})
    cred["credit_artist"] = cred["credit_artist"].astype(str)
    return cred.reset_index(drop=True)


def load_and_prepare(path: Path | str = DATA_PATH):
    """Full pipeline. Returns (tracks, credits, report)."""
    raw = load_raw(path)
    clean, report = validate(raw)
    clean, name_report = normalise_artists(clean)
    report.update(name_report)
    tracks = add_features(clean)
    credits = build_credits(tracks)
    report["unique_songs"] = int(tracks["song"].nunique())
    report["unique_artists_after_split"] = int(credits["credit_artist"].nunique())
    report["artist_credits"] = int(len(credits))
    return tracks, credits, report


def load_origin_lookup(path: Path | str = ORIGIN_PATH) -> pd.DataFrame:
    if Path(path).exists():
        return pd.read_csv(path)
    return pd.DataFrame(columns=["artist", "origin", "note"])
