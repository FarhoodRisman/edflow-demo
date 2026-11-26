# 🏥 EDflow — Emergency Department Intelligence Platform

> **A Python pipeline that turns messy emergency-department data exports into one clean, validated dataset and an interactive dashboard.**

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://edflow-demo.streamlit.app)

---

## What is EDflow?

EDflow automates the descriptive analytics and operational benchmarking that usually take days to produce by hand in Excel. Hospitals export emergency-department (EDIS) records with different column names, date formats and category codes; EDflow loads a CSV or Excel export, maps its columns to one canonical schema, standardizes and validates the values, writes a data-quality report, and computes the standard ED performance indicators in an interactive Streamlit dashboard.

EDflow is a personal portfolio project by Farhood Rismanchian, Ph.D., an operations analytics researcher who has worked on emergency-department redesign with simulation and data analytics since 2014.

---

## Live Demo

🔗 **[Launch EDflow Demo](https://edflow-demo.streamlit.app)**

The demo includes three data options:
- 🧪 **Synthetic data** — statistically modelled ED dataset (4,500 visits, 91 days)
- 🏥 **MIMIC-IV-ED** — real de-identified research data from Beth Israel Deaconess Medical Center, Boston (MIT / PhysioNet)
- 📁 **Your own data** — upload a CSV or Excel export from Epic, Cerner, Meditech, or any EDIS

---

## Features

### Implemented
| Feature | Status |
|---|---|
| Intelligent column mapping (fuzzy match, 20+ EDIS formats) | ✅ Live |
| Automated data standardization and quality check | ✅ Live |
| LOS statistics — by disposition, acuity, location, psych | ✅ Live |
| Cross-segment analysis (Acute×Dispo, Psych×Dispo) | ✅ Live |
| Process flow intervals (door-to-triage, door-to-physician, etc.) | ✅ Live |
| ED occupancy and queue analysis over time | ✅ Live |
| Volume patterns — hourly, daily, heatmap (hour × day) | ✅ Live |
| Performance benchmarks against targets | ✅ Live |
| Interactive filters (acuity, disposition, shift, psych, date) | ✅ Live |
| Export to Excel and PDF | ✅ Live |
| MIMIC-IV-ED integration (real research data) | ✅ Live |

### Planned
Simulation-based what-if analysis (discrete-event simulation of patient flow, track and bed redesign, staffing scenarios). See [ROADMAP.md](ROADMAP.md).

---

## Data Privacy

EDflow is designed for **de-identified operational data only** — no patient names, MRNs, or dates of birth. This type of EDIS export is outside HIPAA's individually identifiable information scope.

Uploaded files are processed **in-session only** — data is never stored, transmitted, or retained after the browser tab is closed.

On-premise deployment is available for organizations that require data to remain within their own network.

---

## Compatible EDIS Systems

- Epic (Reporting Workbench exports)
- Cerner
- Meditech
- Any CSV/Excel EDIS export

Column names are mapped automatically regardless of naming convention.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend / App | Streamlit |
| Data processing | Python, pandas, numpy |
| Fuzzy column mapping | RapidFuzz |
| Charts | Plotly |
| Research data | MIMIC-IV-ED (PhysioNet) |
| Hosting | Streamlit Cloud |

---

## Project Structure

```
edflow/
├── schema.py          # Canonical field definitions + aliases
├── mapper.py          # Intelligent fuzzy column name mapping
├── ingest.py          # Load → clean → standardize → derive
├── kpis.py            # KPI computation engine
├── occupancy.py       # Census, queue, and flow analysis
├── synthetic.py       # Realistic synthetic ED data generator
├── mimic_loader.py    # MIMIC-IV-ED data loader
└── context.py         # Neighbourhood context (OpenStreetMap, Statistics Canada API)

pages/
├── 1_Dashboard.py     # Interactive analytics dashboard
├── 2_Upload.py        # Data upload and column mapping UI
└── 3_Settings.py      # ED facility / location settings

Home.py                # Entry point
requirements.txt       # Python dependencies
```

---

## Roadmap

See [ROADMAP.md](ROADMAP.md) for the full planned feature list and milestone tracker.

---

## About

Built by **Farhood Rismanchian, Ph.D.** — [farhoodrisman.github.io](https://farhoodrisman.github.io/)

---

## Data Attribution

MIMIC-IV-ED demo data:
> Johnson, A., Bulgarelli, L., Pollard, T., Horng, S., Celi, L. A., & Mark, R. (2023).
> MIMIC-IV-ED (version 2.2). PhysioNet. https://doi.org/10.13026/5ntk-km72

The MIMIC-IV-ED demo database is made available under the [Open Database License (ODbL) v1.0](https://opendatacommons.org/licenses/odbl/1-0/); see `data/mimic_demo/physionet.org/files/mimic-iv-ed-demo/2.2/LICENSE.txt`.
