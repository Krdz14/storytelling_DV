# The Models That Move the Market

Performance and competitive positioning of light-vehicle models in Mexico, 2021–2025.
Streamlit + Plotly dashboard built on INEGI's RAIAVL (*Venta de vehículos ligeros*, retail sales).

**Audience:** automakers in Mexico (brand managers, product strategists, commercial directors).
**Central question:** which models are capturing demand, how is their competitive position changing, and what
should companies prioritize, protect, investigate or review?

## Repository

| Path | What it is |
|---|---|
| `conjunto_de_datos_raiavl_mensual_venta_csv/` | Raw INEGI open-data download (2005–2026, revised to Oct-2026, published 9-Nov-2026), with dictionary and catalogs |
| `scripts/01_clean_data.py` | Pipeline: joins 2021–2025, validates, harmonizes names, flags coverage, reconciles totals → `data/processed/` |
| `scripts/02_eda.py` | Exploratory analysis printed to the console |
| `data/processed/cleaning_log.txt` | Every check and cleaning decision, with counts |
| `analysis.py` | Metric layer (shares, growth, CAGR, concentration, seasonality, strategic classes) |
| `app.py` | Entry point: two pages |
| `views/story.py` | The story: 7 steps, one idea each |
| `views/evidence.py` | All detailed charts, filters, tables and method |
| `archive/` | First version, superseded |
| `docs/storytelling_script.md` | Presentation script |

## Run locally

```bash
pip install -r requirements.txt
python3 scripts/01_clean_data.py   # rebuilds data/processed from the raw INEGI CSVs
streamlit run app.py
```

## Deploy (Streamlit Community Cloud)

Push this folder to a GitHub repository (including `data/processed/`), then on share.streamlit.io choose
*New app → repo → `app.py`*. The app reads only `data/processed/`, so the cloud build does not need to rerun the pipeline.

## Key data decisions (details in the app's *Data & method* tab)

- Trailing `-`/`*` in `MODELO` mark a second-origin row of the same model → merged (760 → 735 brand-models).
- One `ESTATUS` per record, no preliminary figures in 2021–2025 → no vintage mixing.
- 6 negative rows (−55 units) kept as net adjustments.
- Nameplate replacements (KIA Río→K3, Forte→K4, VW Vento→Virtus) kept separate, with an optional lineage view.
- Totals reconcile with INEGI bulletins; 2024–25 differences equal GAC's back-filled units.
- Coverage gaps shown on screen: BYD never reports; Chirey/Omoda/JETOUR stop after Mar-2025.
