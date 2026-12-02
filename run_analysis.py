"""
Run the full analysis pipeline and export every artefact used by the report.

    python run_analysis.py

Outputs
    data/processed/uk_top50_clean.csv          cleaned slot-level data
    data/processed/artist_leaderboard.csv
    data/processed/kpi_summary.json            KPIs + validation report + key findings
    figures/*.png
"""
import json
from pathlib import Path

import pandas as pd

from src import metrics as M
from src import plots as P
from src.data_processing import load_and_prepare, load_origin_lookup

ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figures"
OUT = ROOT / "data" / "processed"
FIG.mkdir(exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)


def main():
    tracks, credits, report = load_and_prepare()
    lookup = load_origin_lookup()

    # ---- processed data -------------------------------------------------
    t = tracks.copy()
    t["artist_list"] = t["artist_list"].map(lambda l: " | ".join(l))
    t.drop(columns=["album_cover_url"]).to_csv(OUT / "uk_top50_clean.csv", index=False)
    M.artist_leaderboard(credits, None).to_csv(OUT / "artist_leaderboard.csv", index=False)

    # ---- KPIs and findings ---------------------------------------------
    kpis = M.compute_kpis(tracks, credits)
    conc = M.concentration_metrics(credits)
    dm = M.daily_metrics(credits)
    G = M.build_collab_graph(tracks, credits, lookup)
    net = M.network_summary(G)
    results = {
        "validation": report,
        "kpis": kpis,
        "concentration": {**conc, "gini": M.gini(credits),
                          "daily_aci_median": float(dm["daily_aci"].median()),
                          "days_aci_over_1000": int((dm["daily_aci"] > 1000).sum()),
                          "max_daily_aci": float(dm["daily_aci"].max()),
                          "max_daily_aci_date": str(dm.loc[dm["daily_aci"].idxmax(), "date"].date())},
        "collaboration": {**M.collaboration_summary(tracks),
                          "by_rank_group": M.collab_by_rank_group(tracks).round(4).to_dict("records"),
                          "profile": M.collab_popularity(tracks).round(3).to_dict("records")},
        "network": {k: v for k, v in net.items()},
        "uk_involvement": M.uk_involvement(tracks, lookup),
        "explicit": {**M.explicit_summary(tracks),
                     "by_rank_group": M.explicit_by_rank_group(tracks).round(4).to_dict("records"),
                     "profile": M.explicit_vs_clean_profile(tracks).round(3).to_dict("records")},
        "album": {**M.album_summary(tracks),
                  "type_profile": M.album_type_profile(tracks).round(3).to_dict("records"),
                  "size_profile": M.album_size_profile(tracks).round(3).to_dict("records")},
        "duration": {**M.duration_summary(tracks),
                     "by_rank_group": M.duration_by_rank_group(tracks).round(3).to_dict("records"),
                     "vs_popularity": M.duration_vs_popularity(tracks).round(3).to_dict("records")},
        "cvi_parts": M.content_variety_index(tracks)["parts"],
        "top_artists": M.artist_leaderboard(credits, 10).to_dict("records"),
        "monthly_cr5": M.monthly_cr5(credits).assign(month=lambda d: d["month"].dt.strftime("%Y-%m")).round(4).to_dict("records"),
    }
    with open(OUT / "kpi_summary.json", "w") as f:
        json.dump(results, f, indent=2, default=str)

    # ---- figures --------------------------------------------------------
    figs = {
        "fig01_top_artists": P.fig_top_artists(credits),
        "fig02_concentration": P.fig_concentration(credits),
        "fig03_daily_diversity": P.fig_daily_diversity(credits),
        "fig04_collaboration": P.fig_collaboration(tracks),
        "fig05_collab_network": P.fig_network(G),
        "fig05b_collab_network_main": P.fig_network(G, min_component=4, figsize=(14, 6.6), font_size=9.5),
        "fig06_explicit": P.fig_explicit(tracks),
        "fig07_album_type": P.fig_album(tracks),
        "fig08_album_size": P.fig_album_size(tracks),
        "fig09_duration": P.fig_duration(tracks),
        "fig10_origin": P.fig_origin(tracks, credits, lookup),
    }
    for name, fig in figs.items():
        fig.savefig(FIG / f"{name}.png", bbox_inches="tight", facecolor="white")
    print(f"Saved {len(figs)} figures to {FIG}")
    print(json.dumps(kpis, indent=2))


if __name__ == "__main__":
    main()
