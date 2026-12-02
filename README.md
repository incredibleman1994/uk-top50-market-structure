# UK Top 50 Playlist: Market Structure, Artist Diversity & Content Localisation

Data science project for **Atlantic Recording Corporation** (Unified Mentor internship).

Instead of asking *which songs are popular*, this project asks *how the UK Top 50 is built*: who dominates, how often artists collaborate, how explicit content and release formats behave, and how long tracks are. It uses 555 daily snapshots (18 May 2024 to 27 November 2025).

## Deliverables

| Deliverable | Location |
|---|---|
| GitHub repository | [[_add your repository link here_](https://github.com/incredibleman1994/uk-top50-market-structure)](https://github.com/incredibleman1994/uk-top50-market-structure) |
| Research paper | [`reports/Research_Paper_UK_Top50.docx`](reports/Research_Paper_UK_Top50.docx) ([PDF](reports/Research_Paper_UK_Top50.pdf)) |
| Executive summary | [`reports/Executive_Summary_UK_Top50.docx`](reports/Executive_Summary_UK_Top50.docx) ([PDF](reports/Executive_Summary_UK_Top50.pdf)) |
| Deployed Streamlit app | _add your Streamlit Cloud link here_ |
| Project explanation video | _add your video link here_ |
| Internship experience and feedback video | _add your video link here_ |

## Key findings

1. **Top-heavy and concentrating.** Taylor Swift alone holds 7.5% of all playlist entries. Unique artists per day fell from about 55 (mid-2024) to about 43 (late 2025); the top 5 artists' share of credits rose from 18% to 28%.
2. **Collaboration is UK-led.** 17.7% of entries are collaborations (23% counting `feat.`/`with` credits in song titles). At least 48% of collaboration entries include a UK-origin act, against 12.5% of solo entries.
3. **Explicit content is not penalised.** Explicit tracks are 40% of Top 10 entries but 28% of positions 26 to 50.
4. **Singles win on rank and longevity.** Singles are 54% of Top 10 entries and stay on the playlist about 46 days on average, against 26.5 for an album track.
5. **The typical track is about 3 min 7 s.** Top 10 tracks are slightly shorter than those at 26 to 50.

### KPIs

| KPI | Value |
|---|---|
| Artist Concentration Index (HHI, 0 to 10,000) | 116 (period); 387 (daily average) |
| Unique Artist Count | 355 (about 48 per day) |
| Collaboration Ratio | 17.7% |
| Explicit Content Share | 32.0% |
| Single vs Album Ratio | 0.66 |
| Content Variety Index (0 to 1) | 0.78 |
| Top 5 artists' share of credits | 15.3% |

Definitions are in [`src/metrics.py`](src/metrics.py) and Table 2 of the research paper.

## Repository structure

```
.
├── app.py                          Streamlit dashboard
├── run_analysis.py                 Regenerates processed data, KPI summary and figures
├── requirements.txt                Dashboard dependencies (used for deployment)
├── requirements-dev.txt            Adds notebook and plotting dependencies
├── src/
│   ├── data_processing.py          Validation, name standardisation, collaboration split, features
│   ├── metrics.py                  KPI and analysis functions
│   ├── network.py                  Network layout helper
│   └── plots.py                    Static figures (matplotlib)
├── notebooks/UK_Top50_Analysis.ipynb   Step-by-step analysis (executed)
├── data/
│   ├── Atlantic_United_Kingdom.csv     Source data
│   ├── artist_origin_lookup.csv        Curated artist origin labels (verify before citing)
│   └── processed/                      Cleaned data, leaderboard, KPI summary (JSON)
├── figures/                        All figures used in the paper
├── reports/                        Research paper and executive summary
└── docs/                           Deployment guide and video scripts
```

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

python run_analysis.py               # rebuild figures and processed data
streamlit run app.py                 # launch the dashboard
jupyter notebook notebooks/UK_Top50_Analysis.ipynb
```

## Dashboard

| Module | What it shows |
|---|---|
| Overview | Daily diversity and concentration trends, monthly top-5 share |
| Artist dominance | Leaderboard, concentration curve, UK-origin vs international |
| Collaboration | Ratio by rank group, interactive collaboration network, top pairings |
| Explicit vs clean | Share by rank group, position and month; explicit vs clean profile |
| Album structure | Release type mix, release size, Top 10 share |
| Track duration | Distribution, short vs long form, duration by popularity |

Filters in the sidebar: **date range**, **artist**, **solo vs collaboration**, **album type**.

## Method in brief

1. **Validate.** Parse `dd-mm-yyyy` dates; remove a duplicated snapshot (2025-03-01 had 100 rows); flag four missing days; treat 136 popularity scores of 0 as missing.
2. **Standardise.** Merge name variants (e.g. `Charli XCX` / `Charli xcx`); split credits on `&`, protecting acts whose names contain `&` (Chase & Status, Earth, Wind & Fire).
3. **Measure.** Artist dominance and diversity, collaboration structure, explicit content, release format, duration, and six KPIs.

## Limitations

- An entry is a song on a day, so long-running songs weigh heavily.
- The `artist` field often lists only the lead artist, so collaborations are undercounted by the headline ratio.
- The dataset has no country field. UK-origin labels come from a hand-built lookup of the top artists and are **minimum estimates that should be verified**.
- Findings are associations, not causes. No US data was supplied, so the UK and US cannot be compared directly.

## Data

`data/Atlantic_United_Kingdom.csv` was supplied by Atlantic Recording Corporation through Unified Mentor for this project.
