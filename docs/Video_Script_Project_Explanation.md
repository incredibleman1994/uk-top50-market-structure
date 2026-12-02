# Project explanation video: script (about 6 to 7 minutes)

**Set up before recording:** the Streamlit app open and awake, the research paper open, the GitHub repository open, and the notebook open at the KPI section. Speak in your own words; this script is a guide, not something to read word for word.

| Time | On screen | What to say |
|---|---|---|
| 0:00 to 0:30 | Title slide or the README | "Hi, I'm [name]. This is my project for Atlantic Recording Corporation through Unified Mentor. I analysed the UK Top 50 playlist to understand how the market is structured, not just which songs are popular." |
| 0:30 to 1:30 | Paper, Section 1 | "The UK is globally influential but different from the US: strong domestic artists, lots of collaboration, different attitudes to explicit content. Atlantic wanted answers to five questions: who dominates, whether the chart favours UK or international artists, how collaborations matter, whether explicit content performs differently, and how single versus album releases affect success." |
| 1:30 to 2:30 | Notebook, Section 1 (validation output) | "The data has 27,800 rows over 555 days. Before any analysis I validated it. One day, 1 March 2025, was recorded twice, so I removed the 50 duplicate rows. Four days are missing. 136 popularity scores were zero, which isn't realistic for a Top 50 track, so I treated them as missing. I also cleaned artist names, and split collaborations on the ampersand, protecting acts like Chase & Status whose names contain one." |
| 2:30 to 3:15 | Paper, Table 2 (KPI definitions) | "I built six KPIs: the Artist Concentration Index, unique artist count, collaboration ratio, explicit share, single versus album ratio, and a content variety index. All the definitions live in one file, so the notebook, the paper and the dashboard always agree." |
| 3:15 to 5:15 | **Live dashboard** | See the demo steps below. |
| 5:15 to 6:15 | Paper, Section 5 (recommendations) | "Five recommendations: lead with singles, pair them with UK collaborators, don't treat explicit lyrics as a UK-specific risk, build around UK scenes and hub artists like Chase & Status and Central Cee, and plan around concentration spikes and evergreen catalogue." |
| 6:15 to 6:45 | Paper, Section 6 | "Limits to be honest about: the data shows what charts, not why. The artist field undercounts collaborations, and there's no country field, so my UK-origin labels are a manual lookup and are minimum estimates. There was also no US data, so I can't compare the two markets directly." |
| 6:45 to 7:00 | GitHub repo | "Everything is on GitHub: code, notebook, the paper and the dashboard link. Thanks for watching." |

## Dashboard demo steps (3:15 to 5:15)

1. **Top of page (KPIs).** "These KPIs update with every filter."
2. **Overview tab.** "Unique artists per day dropped from about 55 to about 43. The spike here in April 2025 is one artist taking over half the day's credits."
3. **Artist dominance tab.** "Taylor Swift holds 7.5% of all entries. The curve shows how unequal artist presence is."
4. **Collaboration tab.** Move the cluster-size slider. "This network shows who collaborates. The big cluster is a UK dance, rap and grime scene around Chase & Status. Red nodes are UK-origin acts."
5. **Explicit vs clean tab.** "Explicit tracks are 40% of the Top 10 but 28% of positions 26 to 50, so UK listeners aren't pushing them down."
6. **Album structure tab.** "Albums give volume, but singles stay about 46 days against 26.5 and take 54% of the Top 10."
7. **Sidebar filters.** Set the date range to one quarter, choose "Collaborations only", then pick an artist such as Central Cee. "Every chart and KPI responds."
8. **Track duration tab.** "The median track is just over three minutes, and Top 10 tracks are a little shorter."

## Checklist

- [ ] Say your name and the client at the start
- [ ] Show the dashboard live, using at least three filters
- [ ] State the limits clearly
- [ ] Keep it under 8 minutes
