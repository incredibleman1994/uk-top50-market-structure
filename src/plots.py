"""Static (matplotlib) figures used in the notebook and the research paper."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd

from . import metrics as M
from .data_processing import DURATION_ORDER, POP_ORDER, RANK_ORDER
from .network import packed_layout

NAVY, RED, GREY, TEAL, AMBER, LIGHT = "#1f3a5f", "#c8102e", "#8d99ae", "#2a9d8f", "#e9a23b", "#dfe6ee"
ORIGIN_COLORS = {"UK": RED, "International": NAVY, "Unclassified": GREY, "Not in lookup": "#c5ccd6"}


def _style():
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 200, "font.size": 10, "axes.titlesize": 11.5,
        "axes.titleweight": "bold", "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.25, "axes.axisbelow": True, "legend.frameon": False,
    })


_style()


def _pct(ax, axis="y"):
    fmt = matplotlib.ticker.PercentFormatter(1.0, decimals=0)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def fig_top_artists(credits, n=15):
    lb = M.artist_leaderboard(credits, n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5.4))
    bars = ax.barh(lb["artist"], lb["appearances"], color=NAVY)
    bars[-1].set_color(RED)
    for b, s in zip(bars, lb["slot_share_pct"]):
        ax.text(b.get_width() + 20, b.get_y() + b.get_height() / 2, f"{s:.1f}% of slots", va="center", fontsize=8.5)
    ax.set_xlabel("Playlist appearances (slot-days)")
    ax.set_title(f"Top {n} artists by playlist appearances")
    ax.set_xlim(0, lb["appearances"].max() * 1.18)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    return fig


def fig_concentration(credits):
    lc = M.lorenz_curve(credits)
    g = M.gini(credits)
    mc = M.monthly_cr5(credits)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    ax = axes[0]
    ax.plot(lc["cum_artist_share"], lc["cum_credit_share"], color=RED, lw=2, label="Observed")
    ax.plot([0, 1], [0, 1], color=GREY, ls="--", label="Perfect equality")
    ax.fill_between(lc["cum_artist_share"], lc["cum_credit_share"], lc["cum_artist_share"], color=RED, alpha=0.08)
    ax.set_xlabel("Cumulative share of artists (smallest to largest)")
    ax.set_ylabel("Cumulative share of credits")
    ax.set_title(f"Lorenz curve of artist presence (Gini = {g:.2f})")
    ax.legend(loc="upper left")
    ax = axes[1]
    ax.plot(mc["month"], mc["cr5"], marker="o", color=NAVY, lw=2)
    pk = mc.loc[mc["cr5"].idxmax()]
    ax.annotate(f"Peak {pk['cr5']:.0%}\n{pk['month']:%b %Y}", (pk["month"], pk["cr5"]),
                xytext=(-70, -10), textcoords="offset points", fontsize=8.5, arrowprops=dict(arrowstyle="-", color=GREY))
    ax.set_title("Top-5 artist share of credits by month (CR5)")
    _pct(ax)
    ax.set_ylim(0, mc["cr5"].max() * 1.25)
    ax.tick_params(axis="x", rotation=40)
    fig.tight_layout()
    return fig


def fig_daily_diversity(credits):
    dm = M.daily_metrics(credits).set_index("date").sort_index()
    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
    axes[0].plot(dm.index, dm["unique_artists"], color=GREY, alpha=0.35, lw=0.8)
    axes[0].plot(dm.index, dm["unique_artists"].rolling(14, center=True).mean(), color=NAVY, lw=2)
    axes[0].set_title("Unique artists per day (grey = daily, blue = 14-day average)")
    axes[1].plot(dm.index, dm["daily_aci"], color=GREY, alpha=0.35, lw=0.8)
    axes[1].plot(dm.index, dm["daily_aci"].rolling(14, center=True).mean(), color=RED, lw=2)
    axes[1].set_title("Daily Artist Concentration Index (higher = fewer artists dominate)")
    spike = dm["daily_aci"].idxmax()
    axes[1].annotate(f"Max {dm['daily_aci'].max():,.0f}\n{spike:%d %b %Y}", (spike, dm["daily_aci"].max()),
                     xytext=(25, -5), textcoords="offset points", fontsize=8.5)
    fig.tight_layout()
    return fig


def fig_collaboration(tracks):
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    cg = M.collab_by_rank_group(tracks)
    ax = axes[0]
    colors = [NAVY, NAVY, NAVY, RED]
    ax.bar(cg["rank_group"], cg["collab_ratio"], color=colors)
    for i, v in enumerate(cg["collab_ratio"]):
        ax.text(i, v + 0.004, f"{v:.1%}", ha="center", fontsize=9)
    ax.set_title("Collaboration ratio by rank group")
    _pct(ax)
    ax.set_ylim(0, cg["collab_ratio"].max() * 1.25)
    ax.tick_params(axis="x", labelsize=8.5)
    ax = axes[1]
    vc = tracks["n_artists"].value_counts(normalize=True).sort_index()
    ax.bar(vc.index.astype(str), vc.values, color=[GREY, NAVY, TEAL][: len(vc)])
    for i, v in enumerate(vc.values):
        ax.text(i, v + 0.01, f"{v:.1%}", ha="center", fontsize=9)
    ax.set_title("Artists credited per slot")
    ax.set_xlabel("Number of artists")
    _pct(ax)
    ax.set_ylim(0, 1)
    ax = axes[2]
    cs = M.collaboration_summary(tracks)
    labels = ["Slot level\n(artist field)", "Unique-song\nlevel", "Slot level + title\n'feat./with'"]
    vals = [cs["collab_ratio"], cs["song_level_collab_ratio"], cs["collab_ratio_ext"]]
    ax.bar(labels, vals, color=[NAVY, TEAL, AMBER])
    for i, v in enumerate(vals):
        ax.text(i, v + 0.004, f"{v:.1%}", ha="center", fontsize=9)
    ax.set_title("Collaboration ratio: sensitivity")
    _pct(ax)
    ax.set_ylim(0, max(vals) * 1.25)
    ax.tick_params(axis="x", labelsize=8)
    fig.tight_layout()
    return fig


def fig_network(G, min_component=3, figsize=(14, 10), font_size=7.5):
    """Collaboration network. Isolated duos are hidden for legibility (min_component)."""
    keep = [n for comp in nx.connected_components(G) if len(comp) >= min_component for n in comp]
    H = G.subgraph(keep).copy()
    n_pairs = sum(1 for comp in nx.connected_components(G) if len(comp) < min_component)
    pos = packed_layout(H)
    fig, ax = plt.subplots(figsize=figsize)
    sizes = [max(H.nodes[n]["appearances"], 120) / 2.0 for n in H.nodes]
    colors = [ORIGIN_COLORS.get(H.nodes[n]["origin"], GREY) for n in H.nodes]
    widths = [1 + 1.0 * min(H[u][v]["weight"], 4) for u, v in H.edges]
    nx.draw_networkx_edges(H, pos, ax=ax, width=widths, edge_color="#aab4c0", alpha=0.9)
    nx.draw_networkx_nodes(H, pos, ax=ax, node_size=sizes, node_color=colors, edgecolors="white", linewidths=0.8)
    label_pos = {n: (x, y + 0.13) for n, (x, y) in pos.items()}  # sit just above the node
    nx.draw_networkx_labels(H, label_pos, ax=ax, font_size=font_size,
                            bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.6))
    ax.set_axis_off()
    ax.margins(0.05)
    ax.set_title(f"Artist collaboration network - clusters of {min_component}+ artists\n"
                 f"(node size = appearances; edge width = songs together; {n_pairs} isolated duos not shown)")
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], marker="o", ls="", color=c, label=l) for l, c in ORIGIN_COLORS.items()]
    ax.legend(handles=handles, title="Artist origin (curated)", loc="upper center", ncol=4, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout()
    return fig


def fig_explicit(tracks):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    eg = M.explicit_by_rank_group(tracks)
    ax = axes[0]
    ax.bar(eg["rank_group"], eg["explicit_share"], color=[RED, NAVY, NAVY])
    for i, v in enumerate(eg["explicit_share"]):
        ax.text(i, v + 0.008, f"{v:.1%}", ha="center", fontsize=9)
    ax.set_title("Explicit share by rank group")
    _pct(ax)
    ax.set_ylim(0, 0.5)
    ep = M.explicit_by_position(tracks)
    ax = axes[1]
    ax.scatter(ep["position"], ep["explicit_share"], s=14, color=GREY)
    ax.plot(ep["position"], ep["explicit_share"].rolling(5, center=True, min_periods=1).mean(), color=RED, lw=2)
    ax.set_xlabel("Playlist position")
    ax.set_title("Explicit share by position")
    _pct(ax)
    ax = axes[2]
    em = M.explicit_monthly(tracks)
    ax.plot(em["month"], em["explicit_share"], marker="o", color=NAVY)
    ax.axhline(tracks["is_explicit"].mean(), color=GREY, ls="--", lw=1)
    ax.set_title("Explicit share by month")
    _pct(ax)
    ax.set_ylim(0, 0.5)
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    return fig


def fig_album(tracks):
    prof = M.album_type_profile(tracks)
    songs = tracks.drop_duplicates(["song", "artist"])
    song_share = songs["album_type"].value_counts(normalize=True)
    slot_share = tracks["album_type"].value_counts(normalize=True)
    order = ["Single", "Album", "Compilation"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    ax = axes[0]
    x = np.arange(len(order))
    ax.bar(x - 0.2, [song_share.get(o, 0) for o in order], 0.4, color=GREY, label="Share of unique songs")
    ax.bar(x + 0.2, [slot_share.get(o, 0) for o in order], 0.4, color=NAVY, label="Share of playlist slots")
    ax.set_xticks(x, order)
    ax.set_title("Release type: songs vs slots")
    ax.legend(fontsize=8)
    _pct(ax)
    ax = axes[1]
    days = tracks.groupby(["album_type", "song", "artist"]).size().groupby("album_type").mean().reindex(order)
    ax.bar(order, days.values, color=[RED, NAVY, GREY])
    for i, v in enumerate(days.values):
        ax.text(i, v + 0.8, f"{v:.1f}", ha="center", fontsize=9)
    ax.set_title("Avg days on chart per song")
    ax = axes[2]
    p = prof.set_index("album_type").reindex(order)
    ax.bar(order, p["top10_share"], color=[RED, NAVY, GREY])
    for i, v in enumerate(p["top10_share"].values):
        ax.text(i, v + 0.006, f"{v:.0%}", ha="center", fontsize=9)
    ax.set_title("Share of slots in the Top 10")
    _pct(ax)
    fig.tight_layout()
    return fig


def fig_album_size(tracks):
    s = M.album_size_profile(tracks)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    ax = axes[0]
    ax.bar(s["album_size_bucket"], s["slot_share_pct"] / 100, color=NAVY)
    for i, v in enumerate(s["slot_share_pct"] / 100):
        ax.text(i, v + 0.005, f"{v:.0%}", ha="center", fontsize=9)
    ax.set_title("Share of playlist slots by release size (tracks on release)")
    _pct(ax)
    ax = axes[1]
    ax.bar(s["album_size_bucket"], s["top10_share"], color=TEAL)
    ax2 = ax.twinx()
    ax2.plot(s["album_size_bucket"], s["avg_position"], color=RED, marker="o", lw=2)
    ax2.set_ylim(15, 35)
    ax2.set_ylabel("Avg position (lower = better)", color=RED)
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    ax.set_title("Top-10 share (bars) and average position (line)")
    _pct(ax)
    fig.tight_layout()
    return fig


def fig_duration(tracks):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    ax = axes[0]
    ax.hist(tracks["duration_min"].clip(upper=7), bins=45, color=NAVY, alpha=0.9)
    for x in (3, 4):
        ax.axvline(x, color=RED, ls="--", lw=1)
    ax.axvline(tracks["duration_min"].median(), color=AMBER, lw=2)
    ax.set_title(f"Duration distribution (median {tracks['duration_min'].median():.2f} min)")
    ax.set_xlabel("Minutes (clipped at 7)")
    ax = axes[1]
    vc = tracks["duration_bucket"].value_counts(normalize=True).reindex(DURATION_ORDER)
    ax.bar(["Short\n<3 min", "Medium\n3-4 min", "Long\n>4 min"], vc.values, color=[TEAL, NAVY, RED])
    for i, v in enumerate(vc.values):
        ax.text(i, v + 0.008, f"{v:.1%}", ha="center", fontsize=9)
    ax.set_title("Short-form vs long-form share")
    _pct(ax)
    ax.set_ylim(0, 0.55)
    ax = axes[2]
    dp = M.duration_vs_popularity(tracks)
    x = np.arange(len(dp))
    ax.bar(x - 0.2, dp["short_share"], 0.4, color=TEAL, label="Short-form share")
    ax.bar(x + 0.2, dp["long_share"], 0.4, color=RED, label="Long-form share")
    ax.set_xticks(x, dp["popularity_bucket"])
    ax.set_xlabel("Popularity score bucket")
    ax.set_title("Duration mix by popularity bucket")
    ax.legend(fontsize=8)
    _pct(ax)
    fig.tight_layout()
    return fig


def fig_origin(tracks, credits, lookup):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    o = M.origin_split(credits, lookup).set_index("origin").reindex(["UK", "International", "Unclassified", "Not in lookup"]).fillna(0)
    ax = axes[0]
    ax.bar(o.index, o["share_pct"] / 100, color=[ORIGIN_COLORS[i] for i in o.index])
    for i, v in enumerate(o["share_pct"] / 100):
        ax.text(i, v + 0.008, f"{v:.1%}", ha="center", fontsize=9)
    ax.set_title("Share of artist credits by origin (curated lookup)")
    ax.tick_params(axis="x", labelsize=8.5)
    _pct(ax)
    u = M.uk_involvement(tracks, lookup)
    ax = axes[1]
    labels = ["All slots", "Solo slots", "Collab slots", "Top 10", "Ranks 26-50"]
    vals = [u["uk_share_all"], u["uk_share_solo"], u["uk_share_collab"], u["uk_share_top10"], u["uk_share_26_50"]]
    ax.bar(labels, vals, color=[RED, GREY, RED, NAVY, NAVY])
    for i, v in enumerate(vals):
        ax.text(i, v + 0.01, f"{v:.1%}", ha="center", fontsize=9)
    ax.set_title("Slots crediting at least one UK-origin act")
    ax.tick_params(axis="x", labelsize=8.5)
    _pct(ax)
    ax.set_ylim(0, 0.6)
    fig.tight_layout()
    return fig
