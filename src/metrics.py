"""
Metric definitions for the UK Top 50 market-structure analysis.

Terminology
-----------
slot / entry : one row of the playlist (one date x one position)
credit       : one artist credited on a slot ("A & B" = 2 credits)

KPI definitions
---------------
Artist Concentration Index (ACI)
    Herfindahl-Hirschman Index over artist credit shares, scaled 0-10,000.
    ACI = 10,000 * sum(share_i ** 2).  Higher = more dominated by few artists.
Unique Artist Count      : number of distinct artists credited.
Diversity Score          : unique artists / total artist credits  (0-1).
Top-5 Concentration (CR5): share of all credits held by the five most-credited artists.
Collaboration Ratio      : share of slots credited to more than one artist.
Explicit Content Share   : share of slots flagged explicit.
Single vs Album Ratio    : single slots / album slots (compilations excluded).
Content Variety Index    : mean normalised Shannon entropy (0-1) of four content
                           dimensions: release type, explicit flag, duration bucket
                           and solo/collab. 1 = perfectly balanced mix.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from .data_processing import DURATION_ORDER, RANK_ORDER

# --------------------------------------------------------------------------
# generic helpers
# --------------------------------------------------------------------------

def _norm_entropy(counts: pd.Series, k: int) -> float:
    counts = counts[counts > 0]
    if counts.sum() == 0 or k <= 1:
        return np.nan
    p = counts / counts.sum()
    return float(-(p * np.log(p)).sum() / np.log(k))


def filter_credits(tracks: pd.DataFrame, credits: pd.DataFrame) -> pd.DataFrame:
    """Credits belonging to the (already filtered) tracks."""
    return credits[credits["row_id"].isin(tracks["row_id"])]


# --------------------------------------------------------------------------
# artist dominance & diversity
# --------------------------------------------------------------------------

def artist_leaderboard(credits: pd.DataFrame, top_n: int | None = 20) -> pd.DataFrame:
    if credits.empty:
        return pd.DataFrame(columns=["artist", "appearances", "slot_share_pct", "unique_songs",
                                     "days_on_chart", "avg_position", "best_position", "collab_share_pct"])
    n_slots = credits["row_id"].nunique()
    g = credits.groupby("credit_artist")
    lb = pd.DataFrame({
        "appearances": g.size(),
        "unique_songs": g["song"].nunique(),
        "days_on_chart": g["date"].nunique(),
        "avg_position": g["position"].mean().round(1),
        "best_position": g["position"].min(),
        "collab_share_pct": (g["is_collab"].mean() * 100).round(1),
    })
    lb["slot_share_pct"] = (lb["appearances"] / n_slots * 100).round(2)
    lb = lb.sort_values("appearances", ascending=False).reset_index().rename(columns={"credit_artist": "artist"})
    lb.insert(0, "rank", np.arange(1, len(lb) + 1))
    cols = ["rank", "artist", "appearances", "slot_share_pct", "unique_songs", "days_on_chart",
            "avg_position", "best_position", "collab_share_pct"]
    lb = lb[cols]
    return lb.head(top_n) if top_n else lb


def concentration_metrics(credits: pd.DataFrame) -> dict:
    """Period-level concentration / diversity metrics."""
    if credits.empty:
        return dict(aci=np.nan, cr5=np.nan, cr10=np.nan, unique_artists=0, diversity_score=np.nan,
                    entropy=np.nan, total_credits=0)
    counts = credits.groupby("credit_artist").size()
    total = counts.sum()
    share = counts / total
    return dict(
        aci=float((share ** 2).sum() * 10_000),
        cr5=float(share.nlargest(5).sum()),
        cr10=float(share.nlargest(10).sum()),
        unique_artists=int(len(counts)),
        diversity_score=float(len(counts) / total),
        entropy=_norm_entropy(counts, len(counts)),
        total_credits=int(total),
    )


def daily_metrics(credits: pd.DataFrame) -> pd.DataFrame:
    """Per-day unique artists, diversity score and daily ACI (vectorised)."""
    if credits.empty:
        return pd.DataFrame(columns=["date", "unique_artists", "credits", "diversity_score", "daily_aci", "top_artist_share"])
    per = credits.groupby(["date", "credit_artist"]).size().rename("n").reset_index()
    per["tot"] = per.groupby("date")["n"].transform("sum")
    per["share"] = per["n"] / per["tot"]
    out = per.groupby("date").agg(
        unique_artists=("credit_artist", "nunique"),
        credits=("n", "sum"),
        daily_aci=("share", lambda x: float((x ** 2).sum() * 10_000)),
        top_artist_share=("share", "max"),
    ).reset_index()
    out["diversity_score"] = out["unique_artists"] / out["credits"]
    return out


def monthly_cr5(credits: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for m, g in credits.groupby("month"):
        c = g.groupby("credit_artist").size()
        s = c / c.sum()
        rows.append(dict(month=m, cr5=float(s.nlargest(5).sum()), aci=float((s ** 2).sum() * 10_000),
                         unique_artists=len(c)))
    return pd.DataFrame(rows)


def lorenz_curve(credits: pd.DataFrame) -> pd.DataFrame:
    c = credits.groupby("credit_artist").size().sort_values()
    cum_artists = np.arange(1, len(c) + 1) / len(c)
    cum_share = c.cumsum() / c.sum()
    return pd.DataFrame({"cum_artist_share": np.r_[0, cum_artists], "cum_credit_share": np.r_[0, cum_share.values]})


def gini(credits: pd.DataFrame) -> float:
    lc = lorenz_curve(credits)
    trapezoid = getattr(np, "trapezoid", None) or np.trapz  # numpy 2.x / 1.x
    return float(1 - 2 * trapezoid(lc["cum_credit_share"], lc["cum_artist_share"]))


def origin_split(credits: pd.DataFrame, lookup: pd.DataFrame) -> pd.DataFrame:
    """Appearances by artist origin (curated lookup, top artists only)."""
    m = credits.merge(lookup[["artist", "origin"]], left_on="credit_artist", right_on="artist", how="left")
    m["origin"] = m["origin"].fillna("Not in lookup")
    out = m.groupby("origin").size().rename("credits").reset_index()
    out["share_pct"] = (out["credits"] / out["credits"].sum() * 100).round(1)
    return out.sort_values("credits", ascending=False)


# --------------------------------------------------------------------------
# collaboration
# --------------------------------------------------------------------------

def collaboration_summary(tracks: pd.DataFrame) -> dict:
    if tracks.empty:
        return dict(collab_ratio=np.nan, avg_artists_per_track=np.nan, avg_artists_in_collabs=np.nan,
                    collab_ratio_ext=np.nan, song_level_collab_ratio=np.nan)
    songs = tracks.drop_duplicates(["song", "artist"])
    return dict(
        collab_ratio=float(tracks["is_collab"].mean()),
        avg_artists_per_track=float(tracks["n_artists"].mean()),
        avg_artists_in_collabs=float(tracks.loc[tracks["is_collab"], "n_artists"].mean()) if tracks["is_collab"].any() else np.nan,
        collab_ratio_ext=float(tracks["is_collab_ext"].mean()),
        song_level_collab_ratio=float(songs["is_collab"].mean()),
    )


def collab_by_rank_group(tracks: pd.DataFrame) -> pd.DataFrame:
    g = tracks.groupby("rank_group").agg(
        slots=("row_id", "size"),
        collab_ratio=("is_collab", "mean"),
        avg_artists=("n_artists", "mean"),
    ).reindex(RANK_ORDER).reset_index()
    all_row = pd.DataFrame([dict(rank_group="Top 50 (all)", slots=len(tracks),
                                 collab_ratio=tracks["is_collab"].mean(), avg_artists=tracks["n_artists"].mean())])
    return pd.concat([g, all_row], ignore_index=True)


def collab_popularity(tracks: pd.DataFrame) -> pd.DataFrame:
    return tracks.groupby("collab_type").agg(
        slots=("row_id", "size"),
        avg_position=("position", "mean"),
        avg_popularity=("popularity", "mean"),
        top10_share=("is_top10", "mean"),
    ).reset_index()


def collab_edges(tracks: pd.DataFrame) -> pd.DataFrame:
    """Artist-pair edges. weight = distinct songs co-credited; slots = chart days."""
    collabs = tracks[tracks["is_collab"]]
    rows = []
    for (song, artist), g in collabs.groupby(["song", "artist"]):
        names = g["artist_list"].iloc[0]
        for a, b in itertools.combinations(sorted(names), 2):
            rows.append((a, b, song, len(g)))
    if not rows:
        return pd.DataFrame(columns=["artist_a", "artist_b", "songs", "slots"])
    e = pd.DataFrame(rows, columns=["artist_a", "artist_b", "song", "slots"])
    return (e.groupby(["artist_a", "artist_b"])
              .agg(songs=("song", "nunique"), slots=("slots", "sum"))
              .reset_index().sort_values(["slots", "songs"], ascending=False))


def top_collab_songs(tracks: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    c = tracks[tracks["is_collab"]].groupby(["song", "artist"]).agg(
        days_on_chart=("date", "nunique"), avg_position=("position", "mean"), best_position=("position", "min")
    ).reset_index().sort_values("days_on_chart", ascending=False)
    c["avg_position"] = c["avg_position"].round(1)
    return c.head(n)


def build_collab_graph(tracks: pd.DataFrame, credits: pd.DataFrame, lookup: pd.DataFrame | None = None):
    """networkx graph of artist collaborations (edge weight = distinct songs)."""
    import networkx as nx
    edges = collab_edges(tracks)
    G = nx.Graph()
    app = credits.groupby("credit_artist").size()
    origin = {}
    if lookup is not None and len(lookup):
        origin = dict(zip(lookup["artist"], lookup["origin"]))
    for _, r in edges.iterrows():
        G.add_edge(r.artist_a, r.artist_b, weight=int(r.songs), slots=int(r.slots))
    for n in G.nodes:
        G.nodes[n]["appearances"] = int(app.get(n, 0))
        G.nodes[n]["origin"] = origin.get(n, "Not in lookup")
    return G


def network_summary(G) -> dict:
    import networkx as nx
    if G.number_of_nodes() == 0:
        return dict(nodes=0, edges=0, density=np.nan, components=0, largest_component=0)
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    deg = pd.Series(dict(G.degree())).sort_values(ascending=False)
    btw = pd.Series(nx.betweenness_centrality(G)).sort_values(ascending=False)
    return dict(
        nodes=G.number_of_nodes(), edges=G.number_of_edges(), density=float(nx.density(G)),
        components=len(comps), largest_component=len(comps[0]),
        largest_component_members=sorted(comps[0]),
        top_degree=deg.head(8).to_dict(), top_betweenness=btw.head(5).round(3).to_dict(),
    )


def uk_involvement(tracks: pd.DataFrame, lookup: pd.DataFrame) -> dict:
    """Share of slots crediting at least one UK-origin / international act (curated lookup)."""
    uk = set(lookup.loc[lookup["origin"] == "UK", "artist"])
    intl = set(lookup.loc[lookup["origin"] == "International", "artist"])
    has_uk = tracks["artist_list"].map(lambda l: any(a in uk for a in l))
    has_intl = tracks["artist_list"].map(lambda l: any(a in intl for a in l))
    coll = tracks["is_collab"]
    return dict(
        uk_share_all=float(has_uk.mean()), intl_share_all=float(has_intl.mean()),
        uk_share_collab=float(has_uk[coll].mean()) if coll.any() else np.nan,
        uk_share_solo=float(has_uk[~coll].mean()) if (~coll).any() else np.nan,
        uk_share_top10=float(has_uk[tracks["is_top10"]].mean()),
        uk_share_26_50=float(has_uk[tracks["rank_group"] == "26-50"].mean()),
    )


# --------------------------------------------------------------------------
# explicit content
# --------------------------------------------------------------------------

def explicit_summary(tracks: pd.DataFrame) -> dict:
    if tracks.empty:
        return dict(explicit_share=np.nan)
    songs = tracks.drop_duplicates(["song", "artist"])
    return dict(
        explicit_share=float(tracks["is_explicit"].mean()),
        song_level_explicit_share=float(songs["is_explicit"].mean()),
    )


def explicit_by_rank_group(tracks: pd.DataFrame) -> pd.DataFrame:
    g = tracks.groupby("rank_group")["is_explicit"].agg(["size", "mean"]).reindex(RANK_ORDER).reset_index()
    g.columns = ["rank_group", "slots", "explicit_share"]
    return g


def explicit_by_position(tracks: pd.DataFrame) -> pd.DataFrame:
    return tracks.groupby("position")["is_explicit"].mean().rename("explicit_share").reset_index()


def explicit_monthly(tracks: pd.DataFrame) -> pd.DataFrame:
    return tracks.groupby("month")["is_explicit"].mean().rename("explicit_share").reset_index()


def explicit_vs_clean_profile(tracks: pd.DataFrame) -> pd.DataFrame:
    return tracks.groupby("explicit_label").agg(
        slots=("row_id", "size"),
        avg_position=("position", "mean"),
        avg_popularity=("popularity", "mean"),
        top10_share=("is_top10", "mean"),
        avg_duration_min=("duration_min", "mean"),
        collab_ratio=("is_collab", "mean"),
    ).reset_index()


# --------------------------------------------------------------------------
# album structure
# --------------------------------------------------------------------------

def album_summary(tracks: pd.DataFrame) -> dict:
    if tracks.empty:
        return dict(single_share=np.nan, single_album_ratio=np.nan)
    vc = tracks["album_type"].value_counts()
    singles, albums = vc.get("Single", 0), vc.get("Album", 0)
    return dict(
        single_share=float(singles / len(tracks)),
        album_share=float(albums / len(tracks)),
        compilation_share=float(vc.get("Compilation", 0) / len(tracks)),
        single_album_ratio=float(singles / albums) if albums else np.nan,
    )


def album_type_profile(tracks: pd.DataFrame) -> pd.DataFrame:
    g = tracks.groupby("album_type").agg(
        slots=("row_id", "size"),
        unique_songs=("song", "nunique"),
        avg_position=("position", "mean"),
        avg_popularity=("popularity", "mean"),
        top10_share=("is_top10", "mean"),
        avg_total_tracks=("total_tracks", "mean"),
    ).reset_index()
    g["slot_share_pct"] = (g["slots"] / g["slots"].sum() * 100).round(1)
    return g.sort_values("slots", ascending=False)


def album_size_profile(tracks: pd.DataFrame) -> pd.DataFrame:
    from .data_processing import ALBUM_SIZE_ORDER
    g = tracks.groupby("album_size_bucket").agg(
        slots=("row_id", "size"),
        unique_songs=("song", "nunique"),
        avg_position=("position", "mean"),
        top10_share=("is_top10", "mean"),
    ).reindex(ALBUM_SIZE_ORDER).dropna(how="all").reset_index()
    g["slot_share_pct"] = (g["slots"] / g["slots"].sum() * 100).round(1)
    return g


def album_type_monthly(tracks: pd.DataFrame) -> pd.DataFrame:
    m = tracks.groupby(["month", "album_type"]).size().rename("slots").reset_index()
    m["share"] = m["slots"] / m.groupby("month")["slots"].transform("sum")
    return m


# --------------------------------------------------------------------------
# duration
# --------------------------------------------------------------------------

def duration_summary(tracks: pd.DataFrame) -> dict:
    if tracks.empty:
        return dict(mean_min=np.nan, median_min=np.nan, short_share=np.nan, long_share=np.nan)
    return dict(
        mean_min=float(tracks["duration_min"].mean()),
        median_min=float(tracks["duration_min"].median()),
        short_share=float((tracks["duration_bucket"] == DURATION_ORDER[0]).mean()),
        medium_share=float((tracks["duration_bucket"] == DURATION_ORDER[1]).mean()),
        long_share=float((tracks["duration_bucket"] == DURATION_ORDER[2]).mean()),
    )


def duration_by_rank_group(tracks: pd.DataFrame) -> pd.DataFrame:
    return tracks.groupby("rank_group")["duration_min"].agg(["mean", "median"]).reindex(RANK_ORDER).reset_index()


def duration_vs_popularity(tracks: pd.DataFrame) -> pd.DataFrame:
    from .data_processing import POP_ORDER
    t = tracks.dropna(subset=["popularity_bucket"])
    g = t.groupby("popularity_bucket").agg(
        slots=("row_id", "size"),
        avg_duration_min=("duration_min", "mean"),
        median_duration_min=("duration_min", "median"),
        short_share=("duration_bucket", lambda s: (s == DURATION_ORDER[0]).mean()),
        long_share=("duration_bucket", lambda s: (s == DURATION_ORDER[2]).mean()),
    ).reindex(POP_ORDER).reset_index()
    return g


# --------------------------------------------------------------------------
# KPIs
# --------------------------------------------------------------------------

def content_variety_index(tracks: pd.DataFrame) -> dict:
    """Mean normalised entropy across four content dimensions."""
    if tracks.empty:
        return dict(cvi=np.nan)
    dims = {
        "Release type": (tracks["album_type"].value_counts(), 3),
        "Explicit flag": (tracks["explicit_label"].value_counts(), 2),
        "Duration bucket": (tracks["duration_bucket"].value_counts(), 3),
        "Solo / collab": (tracks["collab_type"].value_counts(), 2),
    }
    parts = {k: _norm_entropy(c, kk) for k, (c, kk) in dims.items()}
    return dict(cvi=float(np.nanmean(list(parts.values()))), parts=parts)


def compute_kpis(tracks: pd.DataFrame, credits: pd.DataFrame) -> dict:
    conc = concentration_metrics(credits)
    collab = collaboration_summary(tracks)
    expl = explicit_summary(tracks)
    alb = album_summary(tracks)
    cvi = content_variety_index(tracks)
    dm = daily_metrics(credits)
    return {
        "Artist Concentration Index": conc["aci"],
        "Unique Artist Count": conc["unique_artists"],
        "Collaboration Ratio": collab["collab_ratio"],
        "Explicit Content Share": expl["explicit_share"],
        "Single vs Album Ratio": alb["single_album_ratio"],
        "Content Variety Index": cvi["cvi"],
        "Top-5 Concentration (CR5)": conc["cr5"],
        "Avg Daily Unique Artists": float(dm["unique_artists"].mean()) if len(dm) else np.nan,
        "Diversity Score (daily avg)": float(dm["diversity_score"].mean()) if len(dm) else np.nan,
        "Avg Daily ACI": float(dm["daily_aci"].mean()) if len(dm) else np.nan,
    }
