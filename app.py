"""
UK Top 50 playlist - market structure dashboard
Atlantic Recording Corporation | Unified Mentor internship project

Run locally:   streamlit run app.py
"""
from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src import metrics as M
from src.data_processing import (
    ALBUM_SIZE_ORDER, DURATION_ORDER, POP_ORDER, RANK_ORDER,
    load_and_prepare, load_origin_lookup,
)
from src.network import packed_layout

NAVY, RED, GREY, TEAL, AMBER = "#1f3a5f", "#c8102e", "#8d99ae", "#2a9d8f", "#e9a23b"
ORIGIN_COLORS = {"UK": RED, "International": NAVY, "Unclassified": GREY, "Not in lookup": "#c5ccd6"}

st.set_page_config(page_title="UK Top 50 market structure", page_icon="🎧", layout="wide")

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem; max-width: 1280px;}
    div[data-testid="stMetric"] {background: #f4f6f9; padding: 0.8rem 1rem; border-radius: 6px;}
    div[data-testid="stMetricLabel"] p {font-size: 0.82rem; color: #4a5568;}
    </style>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------
@st.cache_data(show_spinner="Loading and validating the playlist data...")
def get_data():
    tracks, credits, report = load_and_prepare()
    return tracks, credits, report, load_origin_lookup()


tracks_all, credits_all, report, lookup = get_data()


def pct(x, d=1):
    return "-" if pd.isna(x) else f"{x:.{d}%}"


def style(fig, height=380, legend=True):
    fig.update_layout(template="plotly_white", height=height, margin=dict(l=10, r=10, t=50, b=10),
                      legend=dict(orientation="h", y=-0.2) if legend else None,
                      title_font=dict(size=15), font=dict(size=12))
    return fig


# --------------------------------------------------------------------------
# sidebar filters
# --------------------------------------------------------------------------
st.sidebar.header("Filters")
dmin, dmax = tracks_all["date"].min().date(), tracks_all["date"].max().date()
date_sel = st.sidebar.date_input("Date range", value=(dmin, dmax), min_value=dmin, max_value=dmax)
if not (isinstance(date_sel, (tuple, list)) and len(date_sel) == 2):
    st.info("Select both a start and an end date to continue.")
    st.stop()

artist_options = credits_all["credit_artist"].value_counts().index.tolist()
artist_sel = st.sidebar.multiselect(
    "Artist", artist_options, placeholder="All artists",
    help="Keeps every playlist entry that credits at least one selected artist. "
         "Co-credited artists on those entries stay visible in the charts.",
)
collab_sel = st.sidebar.radio("Track type", ["All tracks", "Solo only", "Collaborations only"])
album_options = sorted(tracks_all["album_type"].unique())
album_sel = st.sidebar.multiselect("Album type", album_options, default=album_options)

# apply filters -------------------------------------------------------------
t = tracks_all[(tracks_all["date"].dt.date >= date_sel[0]) & (tracks_all["date"].dt.date <= date_sel[1])]
if artist_sel:
    rows = credits_all.loc[credits_all["credit_artist"].isin(artist_sel), "row_id"].unique()
    t = t[t["row_id"].isin(rows)]
if collab_sel == "Solo only":
    t = t[~t["is_collab"]]
elif collab_sel == "Collaborations only":
    t = t[t["is_collab"]]
t = t[t["album_type"].isin(album_sel)]
c = M.filter_credits(t, credits_all)

st.sidebar.caption(f"{len(t):,} playlist entries across {t['date'].nunique():,} days in view")
st.sidebar.caption("Data: Atlantic Recording Corporation UK Top 50 snapshots")

# --------------------------------------------------------------------------
# header + KPIs
# --------------------------------------------------------------------------
st.title("UK Top 50 playlist: market structure")
st.caption("Artist diversity, collaboration, explicit content and release strategy in the UK market")

if t.empty:
    st.warning("No playlist entries match these filters. Widen the date range or clear the artist, track type or album type filters.")
    st.stop()

k = M.compute_kpis(t, c)
r1 = st.columns(6)
r1[0].metric("Artist concentration index", f"{k['Artist Concentration Index']:,.0f}",
             help="Herfindahl-Hirschman index of artist credit shares (0-10,000). Higher means fewer artists dominate.")
r1[1].metric("Unique artists", f"{k['Unique Artist Count']:,}", help="Distinct artists credited in the selected view.")
r1[2].metric("Collaboration ratio", pct(k["Collaboration Ratio"]), help="Share of playlist entries credited to more than one artist.")
r1[3].metric("Explicit content share", pct(k["Explicit Content Share"]), help="Share of playlist entries flagged explicit.")
r1[4].metric("Single vs album ratio", f"{k['Single vs Album Ratio']:.2f}" if pd.notna(k["Single vs Album Ratio"]) else "-",
             help="Single entries divided by album entries (compilations excluded). Below 1 means albums dominate.")
r1[5].metric("Content variety index", f"{k['Content Variety Index']:.2f}" if pd.notna(k["Content Variety Index"]) else "-",
             help="0-1 balance of release type, explicit flag, duration and solo/collab mix. 1 means perfectly balanced.")
r2 = st.columns(4)
r2[0].metric("Top 5 artists' share", pct(k["Top-5 Concentration (CR5)"]), help="Share of all artist credits held by the five most-credited artists.")
r2[1].metric("Avg unique artists per day", f"{k['Avg Daily Unique Artists']:.1f}")
r2[2].metric("Diversity score (daily)", f"{k['Diversity Score (daily avg)']:.2f}",
             help="Unique artists divided by artist credits on a day, averaged across days.")
r2[3].metric("Avg daily concentration index", f"{k['Avg Daily ACI']:,.0f}")

tabs = st.tabs(["Overview", "Artist dominance", "Collaboration", "Explicit vs clean",
                "Album structure", "Track duration", "Data and method"])

# --------------------------------------------------------------------------
# overview
# --------------------------------------------------------------------------
with tabs[0]:
    dm = M.daily_metrics(c).sort_values("date")
    dm["unique_14d"] = dm["unique_artists"].rolling(14, min_periods=1).mean()
    dm["aci_14d"] = dm["daily_aci"].rolling(14, min_periods=1).mean()
    a, b = st.columns(2)
    f = go.Figure()
    f.add_trace(go.Scatter(x=dm["date"], y=dm["unique_artists"], name="Daily", line=dict(color="#c9d1dc", width=1)))
    f.add_trace(go.Scatter(x=dm["date"], y=dm["unique_14d"], name="14-day average", line=dict(color=NAVY, width=3)))
    f.update_layout(title="Unique artists per day")
    a.plotly_chart(style(f), width="stretch")
    f = go.Figure()
    f.add_trace(go.Scatter(x=dm["date"], y=dm["daily_aci"], name="Daily", line=dict(color="#e7c3c9", width=1)))
    f.add_trace(go.Scatter(x=dm["date"], y=dm["aci_14d"], name="14-day average", line=dict(color=RED, width=3)))
    f.update_layout(title="Daily artist concentration index")
    b.plotly_chart(style(f), width="stretch")

    mc = M.monthly_cr5(c)
    f = px.bar(mc, x="month", y="cr5", title="Top 5 artists' share of credits by month",
               color_discrete_sequence=[NAVY], labels={"cr5": "Share", "month": ""})
    f.update_yaxes(tickformat=".0%")
    st.plotly_chart(style(f, 320, False), width="stretch")

    peak = dm.loc[dm["daily_aci"].idxmax()]
    top = M.artist_leaderboard(c, 1).iloc[0]
    st.info(f"**{top['artist']}** is the most-present artist in this view with {top['appearances']:,} appearances "
            f"({top['slot_share_pct']:.1f}% of entries). Concentration peaked on **{peak['date']:%d %b %Y}**, "
            f"when one artist held {peak['top_artist_share']:.0%} of the day's artist credits.")

# --------------------------------------------------------------------------
# artist dominance
# --------------------------------------------------------------------------
with tabs[1]:
    top_n = st.slider("Artists to show", 5, 30, 15, key="topn")
    lb = M.artist_leaderboard(c, top_n)
    a, b = st.columns([3, 2])
    with a:
        f = px.bar(lb.iloc[::-1], x="appearances", y="artist", orientation="h",
                   title=f"Top {top_n} artists by playlist appearances", color_discrete_sequence=[NAVY],
                   hover_data={"slot_share_pct": True, "unique_songs": True, "avg_position": True})
        f.update_layout(yaxis_title="", xaxis_title="Appearances (days on the playlist, summed over songs)")
        st.plotly_chart(style(f, max(380, top_n * 26), False), width="stretch")
    with b:
        lc = M.lorenz_curve(c)
        f = go.Figure()
        f.add_trace(go.Scatter(x=lc["cum_artist_share"], y=lc["cum_credit_share"], name="Observed", line=dict(color=RED, width=3),
                               fill="tonexty", fillcolor="rgba(200,16,46,0.07)"))
        f.add_trace(go.Scatter(x=[0, 1], y=[0, 1], name="Equal share", line=dict(color=GREY, dash="dash")), )
        f.data = f.data[::-1]
        f.update_layout(title=f"Concentration curve (Gini {M.gini(c):.2f})",
                        xaxis_title="Share of artists, smallest to largest", yaxis_title="Share of credits")
        f.update_xaxes(tickformat=".0%")
        f.update_yaxes(tickformat=".0%")
        st.plotly_chart(style(f, 380), width="stretch")

    st.subheader("Leaderboard")
    st.dataframe(
        lb, hide_index=True, width="stretch",
        column_config={
            "rank": st.column_config.NumberColumn("Rank", width="small"),
            "artist": "Artist",
            "appearances": st.column_config.NumberColumn("Appearances"),
            "slot_share_pct": st.column_config.ProgressColumn("Share of entries (%)", min_value=0, max_value=float(max(lb["slot_share_pct"].max(), 1)), format="%.2f"),
            "unique_songs": "Songs",
            "days_on_chart": "Days on playlist",
            "avg_position": "Avg position",
            "best_position": "Best position",
            "collab_share_pct": "Collab share (%)",
        },
    )

    if len(lookup):
        st.subheader("UK-origin versus international artists")
        o = M.origin_split(c, lookup)
        f = px.bar(o, x="origin", y="share_pct", color="origin", color_discrete_map=ORIGIN_COLORS,
                   text="share_pct", title="Share of artist credits by origin (curated lookup)",
                   labels={"share_pct": "Share of credits (%)", "origin": ""})
        f.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        st.plotly_chart(style(f, 340, False), width="stretch")
        st.caption("Origin comes from a hand-curated lookup (data/artist_origin_lookup.csv) that covers the most-credited artists only. "
                   "Artists outside it appear as 'Not in lookup'. Please verify before citing.")

# --------------------------------------------------------------------------
# collaboration
# --------------------------------------------------------------------------
with tabs[2]:
    cs = M.collaboration_summary(t)
    a, b, c3 = st.columns(3)
    a.metric("Collaboration ratio", pct(cs["collab_ratio"]))
    b.metric("Avg artists per entry", f"{cs['avg_artists_per_track']:.2f}")
    c3.metric("Avg artists on a collaboration", f"{cs['avg_artists_in_collabs']:.2f}" if pd.notna(cs["avg_artists_in_collabs"]) else "-")

    a, b = st.columns(2)
    cg = M.collab_by_rank_group(t)
    f = px.bar(cg, x="rank_group", y="collab_ratio", text="collab_ratio", color_discrete_sequence=[NAVY],
               title="Collaboration ratio by rank group", labels={"collab_ratio": "Share of entries", "rank_group": ""})
    f.update_traces(texttemplate="%{text:.1%}", textposition="outside")
    f.update_yaxes(tickformat=".0%", range=[0, max(0.05, cg["collab_ratio"].max() * 1.3)])
    a.plotly_chart(style(f, 340, False), width="stretch")
    prof = M.collab_popularity(t)
    f = px.bar(prof, x="collab_type", y="avg_position", text="avg_position", color="collab_type",
               color_discrete_map={"Solo": GREY, "Collaboration": RED}, title="Average chart position (lower is better)",
               labels={"avg_position": "Average position", "collab_type": ""})
    f.update_traces(texttemplate="%{text:.1f}", textposition="outside")
    b.plotly_chart(style(f, 340, False), width="stretch")

    st.subheader("Collaboration network")
    nc = st.columns(3)
    min_songs = nc[0].slider("Minimum shared songs", 1, 5, 1, help="Hide links between artists with fewer shared songs than this.")
    min_cluster = nc[1].slider("Minimum cluster size", 2, 8, 3, help="Hide clusters with fewer artists than this.")
    show_labels = nc[2].checkbox("Show artist names", value=True)

    G = M.build_collab_graph(t, c, lookup)
    G.remove_edges_from([(u, v) for u, v, d in G.edges(data=True) if d["weight"] < min_songs])
    G.remove_nodes_from(list(nx.isolates(G)))
    keep = [n for comp in nx.connected_components(G) if len(comp) >= min_cluster for n in comp]
    H = G.subgraph(keep).copy()

    if H.number_of_nodes() == 0:
        st.info("No collaboration clusters match these settings. Lower the minimum cluster size or shared songs, or include collaborations in the track type filter.")
    else:
        pos = packed_layout(H)
        ex, ey = [], []
        for u, v in H.edges:
            ex += [pos[u][0], pos[v][0], None]
            ey += [pos[u][1], pos[v][1], None]
        f = go.Figure()
        f.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line=dict(width=1.5, color="#b8c1cc"), hoverinfo="none", showlegend=False))
        for origin_name, colour in ORIGIN_COLORS.items():
            nodes = [n for n in H.nodes if H.nodes[n]["origin"] == origin_name]
            if not nodes:
                continue
            f.add_trace(go.Scatter(
                x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes],
                mode="markers+text" if show_labels else "markers",
                text=nodes if show_labels else None, textposition="top center", textfont=dict(size=10),
                marker=dict(color=colour, size=[max(9, min(38, H.nodes[n]["appearances"] ** 0.5 * 1.1)) for n in nodes],
                            line=dict(color="white", width=1)),
                name=origin_name,
                hovertext=[f"<b>{n}</b><br>Appearances: {H.nodes[n]['appearances']:,}<br>Collaborators: {H.degree(n)}" for n in nodes],
                hoverinfo="text"))
        f.update_layout(title=f"Collaboration network: {H.number_of_nodes()} artists in "
                              f"{nx.number_connected_components(H)} clusters",
                        xaxis=dict(visible=False), yaxis=dict(visible=False), plot_bgcolor="white",
                        legend=dict(orientation="h", y=-0.02, title="Artist origin"))
        st.plotly_chart(style(f, 640), width="stretch")
        st.caption("Node size shows playlist appearances. Hover for details. Clusters are arranged side by side, so distance between clusters means nothing.")

    a, b = st.columns(2)
    e = M.collab_edges(t).head(10)
    if len(e):
        e = e.rename(columns={"artist_a": "Artist A", "artist_b": "Artist B", "songs": "Shared songs", "slots": "Days together"})
        a.subheader("Most frequent pairings")
        a.dataframe(e, hide_index=True, width="stretch")
    ts = M.top_collab_songs(t, 10)
    if len(ts):
        b.subheader("Longest-running collaborations")
        b.dataframe(ts.rename(columns={"song": "Song", "artist": "Artists", "days_on_chart": "Days on playlist",
                                       "avg_position": "Avg position", "best_position": "Best position"}),
                    hide_index=True, width="stretch")
    st.caption("Collaborations are identified from the artist field, split on '&'. Featured artists named only in the song title "
               "are not counted; including them raises the overall ratio (see Data and method).")

# --------------------------------------------------------------------------
# explicit
# --------------------------------------------------------------------------
with tabs[3]:
    es = M.explicit_summary(t)
    eg = M.explicit_by_rank_group(t)
    a, b = st.columns(2)
    f = px.pie(t, names="explicit_label", hole=0.55, color="explicit_label",
               color_discrete_map={"Explicit": RED, "Clean": NAVY}, title="Explicit vs clean share of entries")
    a.plotly_chart(style(f, 340), width="stretch")
    f = px.bar(eg, x="rank_group", y="explicit_share", text="explicit_share", color_discrete_sequence=[NAVY],
               title="Explicit share by rank group", labels={"explicit_share": "Explicit share", "rank_group": ""})
    f.update_traces(texttemplate="%{text:.1%}", textposition="outside")
    f.update_yaxes(tickformat=".0%", range=[0, max(0.1, eg["explicit_share"].max() * 1.3)])
    b.plotly_chart(style(f, 340, False), width="stretch")

    a, b = st.columns(2)
    ep = M.explicit_by_position(t)
    ep["trend"] = ep["explicit_share"].rolling(5, center=True, min_periods=1).mean()
    f = go.Figure()
    f.add_trace(go.Scatter(x=ep["position"], y=ep["explicit_share"], mode="markers", name="Position", marker=dict(color=GREY, size=6)))
    f.add_trace(go.Scatter(x=ep["position"], y=ep["trend"], name="5-position average", line=dict(color=RED, width=3)))
    f.update_layout(title="Explicit share by playlist position", xaxis_title="Position (1 = top)")
    f.update_yaxes(tickformat=".0%")
    a.plotly_chart(style(f, 340), width="stretch")
    em = M.explicit_monthly(t)
    f = px.line(em, x="month", y="explicit_share", markers=True, title="Explicit share by month",
                color_discrete_sequence=[NAVY], labels={"explicit_share": "Explicit share", "month": ""})
    f.update_yaxes(tickformat=".0%")
    b.plotly_chart(style(f, 340, False), width="stretch")

    st.subheader("Explicit versus clean entries")
    pr = M.explicit_vs_clean_profile(t)
    pr = pr.rename(columns={"explicit_label": "Content", "slots": "Entries", "avg_position": "Avg position",
                            "avg_popularity": "Avg popularity", "top10_share": "Share in Top 10",
                            "avg_duration_min": "Avg duration (min)", "collab_ratio": "Collaboration ratio"})
    st.dataframe(pr.style.format({"Entries": "{:,.0f}", "Avg position": "{:.1f}", "Avg popularity": "{:.1f}",
                                  "Share in Top 10": "{:.1%}", "Avg duration (min)": "{:.2f}", "Collaboration ratio": "{:.1%}"}),
                 hide_index=True, width="stretch")
    top10 = eg.loc[eg["rank_group"] == "Top 10", "explicit_share"]
    low = eg.loc[eg["rank_group"] == "26-50", "explicit_share"]
    if len(top10) and len(low) and pd.notna(top10.iloc[0]) and pd.notna(low.iloc[0]):
        direction = "higher" if top10.iloc[0] > low.iloc[0] else "lower"
        st.info(f"Explicit content makes up {pct(es['explicit_share'])} of entries in this view. Its share in the Top 10 "
                f"({pct(top10.iloc[0])}) is {direction} than in positions 26 to 50 ({pct(low.iloc[0])}), so UK listeners "
                f"are not pushing explicit tracks down the playlist.")

# --------------------------------------------------------------------------
# album structure
# --------------------------------------------------------------------------
with tabs[4]:
    asum = M.album_summary(t)
    prof = M.album_type_profile(t)
    songs = t.drop_duplicates(["song", "artist"])
    a, b = st.columns(2)
    f = px.pie(prof, names="album_type", values="slots", hole=0.55, color="album_type",
               color_discrete_map={"Single": RED, "Album": NAVY, "Compilation": GREY}, title="Share of playlist entries by release type")
    a.plotly_chart(style(f, 340), width="stretch")
    cmp_df = pd.DataFrame({
        "Release type": prof["album_type"],
        "Share of unique songs": prof["album_type"].map(songs["album_type"].value_counts(normalize=True)).values,
        "Share of playlist entries": (prof["slots"] / prof["slots"].sum()).values,
    }).melt("Release type", var_name="Measure", value_name="Share")
    f = px.bar(cmp_df, x="Release type", y="Share", color="Measure", barmode="group",
               color_discrete_sequence=[GREY, NAVY], title="Songs versus entries by release type")
    f.update_yaxes(tickformat=".0%")
    b.plotly_chart(style(f, 340), width="stretch")

    a, b = st.columns(2)
    sz = M.album_size_profile(t)
    f = px.bar(sz, x="album_size_bucket", y="slot_share_pct", text="slot_share_pct", color_discrete_sequence=[NAVY],
               title="Share of entries by number of tracks on the release",
               labels={"album_size_bucket": "Tracks on release", "slot_share_pct": "Share of entries (%)"},
               category_orders={"album_size_bucket": ALBUM_SIZE_ORDER})
    f.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
    a.plotly_chart(style(f, 340, False), width="stretch")
    f = go.Figure()
    f.add_trace(go.Bar(x=sz["album_size_bucket"], y=sz["top10_share"], name="Share of entries in Top 10", marker_color=TEAL))
    f.add_trace(go.Scatter(x=sz["album_size_bucket"], y=sz["avg_position"], name="Avg position (right axis)", yaxis="y2",
                           mode="lines+markers", line=dict(color=RED, width=3)))
    f.update_layout(title="Top 10 share and average position by release size",
                    yaxis=dict(tickformat=".0%"), yaxis2=dict(overlaying="y", side="right", title="Avg position"))
    b.plotly_chart(style(f, 340), width="stretch")

    mon = M.album_type_monthly(t)
    f = px.area(mon, x="month", y="share", color="album_type", title="Release type mix by month",
                color_discrete_map={"Single": RED, "Album": NAVY, "Compilation": GREY}, labels={"share": "Share of entries", "month": ""})
    f.update_yaxes(tickformat=".0%")
    st.plotly_chart(style(f, 320), width="stretch")

    days = t.groupby(["album_type", "song", "artist"]).size().groupby("album_type").mean()
    if "Single" in days.index and "Album" in days.index:
        st.info(f"Singles are {pct(asum['single_share'])} of entries. A typical single stays on the playlist for "
                f"{days['Single']:.1f} days, against {days['Album']:.1f} days for an album track.")

# --------------------------------------------------------------------------
# duration
# --------------------------------------------------------------------------
with tabs[5]:
    ds = M.duration_summary(t)
    m = st.columns(4)
    m[0].metric("Median duration", f"{ds['median_min']:.2f} min")
    m[1].metric("Short (under 3 min)", pct(ds["short_share"]))
    m[2].metric("Medium (3 to 4 min)", pct(ds["medium_share"]))
    m[3].metric("Long (over 4 min)", pct(ds["long_share"]))
    a, b = st.columns(2)
    f = px.histogram(t, x=t["duration_min"].clip(upper=7), nbins=50, color_discrete_sequence=[NAVY],
                     title="Track duration distribution", labels={"x": "Minutes (clipped at 7)"})
    f.update_layout(xaxis_title="Minutes (clipped at 7)", yaxis_title="Entries")
    f.add_vline(x=3, line_dash="dash", line_color=RED)
    f.add_vline(x=4, line_dash="dash", line_color=RED)
    a.plotly_chart(style(f, 340, False), width="stretch")
    f = px.box(t, x="rank_group", y="duration_min", category_orders={"rank_group": RANK_ORDER},
               color_discrete_sequence=[NAVY], title="Duration by rank group",
               labels={"duration_min": "Minutes", "rank_group": ""})
    f.update_yaxes(range=[0, 7])
    b.plotly_chart(style(f, 340, False), width="stretch")

    dp = M.duration_vs_popularity(t)
    if len(dp):
        f = go.Figure()
        f.add_trace(go.Bar(x=dp["popularity_bucket"], y=dp["short_share"], name="Short-form (under 3 min)", marker_color=TEAL))
        f.add_trace(go.Bar(x=dp["popularity_bucket"], y=dp["long_share"], name="Long-form (over 4 min)", marker_color=RED))
        f.update_layout(barmode="group", title="Duration mix by popularity score bucket",
                        xaxis_title="Popularity score", yaxis=dict(tickformat=".0%"))
        st.plotly_chart(style(f, 340), width="stretch")
        st.dataframe(dp.rename(columns={"popularity_bucket": "Popularity bucket", "slots": "Entries",
                                        "avg_duration_min": "Avg duration (min)", "median_duration_min": "Median duration (min)",
                                        "short_share": "Short-form share", "long_share": "Long-form share"})
                     .style.format({"Entries": "{:,.0f}", "Avg duration (min)": "{:.2f}", "Median duration (min)": "{:.2f}",
                                    "Short-form share": "{:.1%}", "Long-form share": "{:.1%}"}),
                     hide_index=True, width="stretch")
    st.caption("Popularity scores of 0 are treated as missing (a data issue on 136 entries) and excluded from the popularity buckets.")

# --------------------------------------------------------------------------
# data & method
# --------------------------------------------------------------------------
with tabs[6]:
    st.subheader("Data validation")
    v = report
    a, b, c3, d = st.columns(4)
    a.metric("Raw rows", f"{v['raw_rows']:,}")
    b.metric("Duplicate entries removed", f"{v['duplicate_slots_removed']:,}")
    c3.metric("Clean rows", f"{v['clean_rows']:,}")
    d.metric("Days covered", f"{v['days_after_cleaning']:,}")
    st.markdown(
        f"""
- Snapshots run from **{v['date_min']}** to **{v['date_max']}**. Four calendar days are missing from the source: {', '.join(v['missing_calendar_days'])}.
- **2025-03-01** held 100 rows (the Top 50 was recorded twice); the duplicate 50 were removed, so every remaining day has exactly 50 entries.
- **{v['popularity_zero_rows']}** entries had a popularity score of 0. They are treated as missing for popularity analysis only.
- Artist names were standardised (for example `Charli XCX` and `Charli xcx` merged) and split on `&`. Acts whose name contains `&`
  (Chase & Status, Earth, Wind & Fire and others) are protected from the split.
- {v['artist_strings_after']} distinct artist credit strings become **{v['unique_artists_after_split']}** individual artists.
        """
    )
    st.subheader("KPI definitions")
    st.markdown(
        """
| KPI | Definition |
|---|---|
| Artist concentration index | Herfindahl-Hirschman index of artist credit shares, 0 to 10,000. Higher means more concentrated. |
| Unique artists | Distinct artists credited. |
| Diversity score | Unique artists divided by artist credits (daily average). |
| Collaboration ratio | Entries credited to more than one artist, divided by all entries. |
| Explicit content share | Entries flagged explicit, divided by all entries. |
| Single vs album ratio | Single entries divided by album entries. |
| Content variety index | Average normalised entropy of release type, explicit flag, duration bucket and solo/collab (0 to 1). |
        """
    )
    st.subheader("Limits to keep in mind")
    st.markdown(
        """
- The `artist` field often lists only the lead artist, so collaborations are undercounted. Counting `feat.` and `with` credits in song titles lifts the overall ratio (see the Collaboration tab and the report).
- The dataset has no country field. UK-origin labels come from a manual lookup of the most-credited artists and should be checked before citing.
- Spotify-style `single` release types include EPs of up to about 10 tracks.
- Entries are playlist slot-days, so long-running songs weigh more than new releases.
        """
    )
    export = t.drop(columns=["artist_list", "album_cover_url", "row_id"], errors="ignore")
    st.download_button("Download filtered data (CSV)", export.to_csv(index=False).encode("utf-8"),
                       file_name="uk_top50_filtered.csv", mime="text/csv")
