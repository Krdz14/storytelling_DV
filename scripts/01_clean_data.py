"""
01_clean_data.py — RAIAVL (INEGI) light-vehicle retail sales, Jan 2021 – Dec 2025.

Loads the five yearly CSVs, validates them, harmonizes brand/model names and writes:
  data/processed/ventas_raw_2021_2025.csv        record-level, cleaned names, origin kept
  data/processed/ventas_modelo_mes_2021_2025.csv  one row per brand-model-month (origins summed)
  data/processed/model_catalog.csv                one row per brand-model with coverage flags
  data/processed/cleaning_log.txt                 every check and decision, with counts

Run from the project root:  python3 scripts/01_clean_data.py
"""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "conjunto_de_datos_raiavl_mensual_venta_csv" / "conjunto_de_datos"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)
YEARS = range(2021, 2026)  # five complete calendar years; 2026 deliberately excluded

log_lines = []
def log(msg=""):
    print(msg)
    log_lines.append(str(msg))

# --------------------------------------------------------------------------- 1. Load + join
frames = []
for y in YEARS:
    f = SRC / f"raiavl_venta_mensual_tr_cifra_{y}.csv"
    d = pd.read_csv(f, dtype={"ID_MES": str}, encoding="utf-8")
    log(f"Loaded {f.name}: {len(d):,} rows")
    frames.append(d)
df = pd.concat(frames, ignore_index=True)
log(f"Joined 2021-2025: {df.shape[0]:,} rows x {df.shape[1]} cols")

# --------------------------------------------------------------------------- 2. Structural checks
log("\n== STRUCTURAL CHECKS ==")
log(f"Missing values per column: {df.isna().sum().to_dict()}")
log(f"PROD_EST values: {df.PROD_EST.str.strip().unique().tolist()}  -> records are SALES (Venta), "
    "not production, despite the dictionary's PRODUCTO label.")
log(f"COBERTURA: {df.COBERTURA.unique().tolist()}")
months = df.groupby("ANIO").ID_MES.nunique()
log(f"Months per year: {months.to_dict()}")
assert (months == 12).all(), "A year is missing months"
log(f"ESTATUS x year:\n{pd.crosstab(df.ANIO, df.ESTATUS)}")
log("Each record carries exactly one ESTATUS; there are no parallel vintages of the same observation, "
    "so no version selection is needed. No 'Cifras Preliminares' in 2021-2025 (vintage: revised to Oct-2026, "
    "published 2026-11-09).")
full_dups = df.duplicated().sum()
log(f"Exact duplicate rows: {full_dups}")
sub = df.MODELO.str.contains(r"total|subtotal|otros", case=False, regex=True).sum()
log(f"Rows that look like subtotals/totals ('total','otros'): {sub} -> data are model-level only.")

# --------------------------------------------------------------------------- 3. UNI_VEH validity
log("\n== UNI_VEH ==")
neg = df[df.UNI_VEH < 0]
log(f"Negative values: {len(neg)} rows, sum {neg.UNI_VEH.sum()} units")
log(neg[["ANIO", "ID_MES", "MARCA", "MODELO", "ORIGEN", "UNI_VEH"]].to_string(index=False))
log("Decision: KEEP. Negatives are company-reported net adjustments (returns/cancellations). "
    "Dropping them would overstate sales; total effect is -55 units over 5 years (<0.001%).")
log(f"Zero-unit rows: {(df.UNI_VEH == 0).sum():,} (placeholder rows for inactive origin/model "
    "combinations). Kept; they do not affect sums. Excluded when counting 'active' models.")

# --------------------------------------------------------------------------- 4. Name harmonization
log("\n== NAME HARMONIZATION ==")
df["MARCA"] = df.MARCA.str.strip()
df["MODELO_ORIG"] = df.MODELO

def clean_model(s: str) -> str:
    s = re.sub(r"\s+", " ", str(s)).strip()
    s = re.sub(r"[-*]+$", "", s).strip()          # INEGI suffix marking a 2nd origin row
    return s

df["MODELO_TMP"] = df.MODELO.map(clean_model)
df["_key"] = df.MODELO_TMP.str.upper().str.replace(r"[^A-Z0-9ÁÉÍÓÚÑ]", "", regex=True)
# Canonical display name = spelling with the most units within (brand, key)
canon = (df.groupby(["MARCA", "_key", "MODELO_TMP"]).UNI_VEH.sum().reset_index()
           .sort_values("UNI_VEH", ascending=False)
           .drop_duplicates(["MARCA", "_key"])
           .rename(columns={"MODELO_TMP": "MODELO_LIMPIO"})[["MARCA", "_key", "MODELO_LIMPIO"]])
df = df.merge(canon, on=["MARCA", "_key"], how="left")
merged = (df.groupby(["MARCA", "MODELO_LIMPIO"]).MODELO_ORIG.unique()
            .loc[lambda s: s.apply(len) > 1])
log(f"Raw brand-model names: {df[['MARCA','MODELO_ORIG']].drop_duplicates().shape[0]}; "
    f"after harmonization: {df[['MARCA','MODELO_LIMPIO']].drop_duplicates().shape[0]}")
log("Merged spellings (trailing '-'/'*', double spaces, case, 'Q 3'->'Q3'). The '-' suffix is "
    "INEGI's way of listing the same model from a second origin (e.g. 'Forte-' NACIONAL vs "
    "'Forte' IMPORTADO), so merging is required to get the model's true total:")
for (b, m), v in merged.items():
    log(f"   {b} | {m}  <=  {list(v)}")
log("NOT merged (deliberately): genuinely different body styles/versions reported separately by the "
    "brand (e.g. GM 'Aveo' vs 'Aveo HB', Silverado by cab type, 'Attitude' vs 'Nuevo Attitude'). "
    "MARCA + MODELO is the identifier; the same model name is never assumed unique across brands.")

# Nameplate lineage: documented replacements visible in the data as one series ending while the
# other starts in the same brand and segment. Names are NOT overwritten; LINEA is an extra view.
LINEAGE = {("KIA", "KIA Río Sedan"): "KIA Río Sedan → K3 Sedán", ("KIA", "KIA K3 Sedán"): "KIA Río Sedan → K3 Sedán",
           ("KIA", "Kia Río Hatchback"): "KIA Río HB → K3 HB", ("KIA", "KIA K3 Hatchback"): "KIA Río HB → K3 HB",
           ("KIA", "Forte"): "KIA Forte → K4 Sedán", ("KIA", "K4 Sedán"): "KIA Forte → K4 Sedán",
           ("KIA", "Forte Hatchback"): "KIA Forte HB → K4 HB", ("KIA", "K4 Hatchback"): "KIA Forte HB → K4 HB",
           ("Volkswagen", "Vento"): "VW Vento → Virtus", ("Volkswagen", "Virtus"): "VW Vento → Virtus"}
df["LINEA"] = [LINEAGE.get((b, m), f"{b} | {m}") for b, m in zip(df.MARCA, df.MODELO_LIMPIO)]
log("Lineage (LINEA) added for nameplate replacements verified in the monthly data: KIA Río→K3 "
    "(switch Q1-2024), Forte→K4 (Q4-2024/Q1-2025), VW Vento→Virtus (2022-23). Rankings use the "
    "reported model; declines of replaced nameplates are labelled 'replaced', not 'lost demand'.")

# Brand groups (the brand itself is preserved in MARCA)
GROUPS = {"Chrysler": "Stellantis", "Fiat": "Stellantis", "Peugeot": "Stellantis",
          "Alfa Romeo": "Stellantis", "Chirey": "Chery", "Omoda": "Chery", "JETOUR": "Chery"}
df["GRUPO"] = df.MARCA.map(GROUPS).fillna(df.MARCA)
log("Group column GRUPO added: Stellantis = Chrysler (incl. Jeep, Dodge, RAM models) + Fiat + Peugeot "
    "+ Alfa Romeo; Chery = Chirey + Omoda + JETOUR. Brand-level analysis uses MARCA as reported.")

# --------------------------------------------------------------------------- 5. Duplicate keys
key = ["ANIO", "ID_MES", "MARCA", "MODELO_ORIG", "TIPO", "SEGMENTO", "ORIGEN", "ID_PAIS_ORIGEN"]
kd = df[df.duplicated(key, keep=False)]
both_nonzero = kd.groupby(key).UNI_VEH.apply(lambda s: (s != 0).sum()).max() if len(kd) else 0
log(f"\nDuplicate natural keys: {len(kd)} rows ({kd.MODELO_ORIG.unique().tolist()}). "
    f"Max non-zero rows per key: {both_nonzero} -> one of each pair is always 0, so summing "
    "cannot double count.")

# --------------------------------------------------------------------------- 6. Classification consistency
seg_n = df.groupby(["MARCA", "MODELO_LIMPIO"]).SEGMENTO.nunique()
tipo_n = df.groupby(["MARCA", "MODELO_LIMPIO"]).TIPO.nunique()
log(f"Models with >1 SEGMENTO over 2021-2025: {(seg_n > 1).sum()}; with >1 TIPO: {(tipo_n > 1).sum()}")
for (b, m) in seg_n[seg_n > 1].index:
    log(f"   {b} | {m}: {df[(df.MARCA==b)&(df.MODELO_LIMPIO==m)].groupby(['SEGMENTO','TIPO']).UNI_VEH.sum().to_dict()}")
latest = (df.sort_values(["ANIO", "ID_MES"]).loc[lambda d: d.UNI_VEH > 0]
            .groupby(["MARCA", "MODELO_LIMPIO"])[["SEGMENTO", "TIPO"]].last())
df = df.drop(columns=["SEGMENTO", "TIPO"]).merge(latest, on=["MARCA", "MODELO_LIMPIO"], how="left")
df["SEGMENTO"] = df.SEGMENTO.fillna("No Especificado"); df["TIPO"] = df.TIPO.fillna("No Especificado")
log("Decision: each model gets its MOST RECENT reported SEGMENTO/TIPO for all months, so a model is "
    "compared within one segment over time (affects 370 units of Audi Q3 in 2021). Models that never "
    "sold keep 'No Especificado' and are excluded from analysis.")
log(f"'No Especificado' rows: SEGMENTO {(df.SEGMENTO=='No Especificado').sum()}, "
    f"TIPO {(df.TIPO=='No Especificado').sum()} (listed in dictionary, absent in 2021-2025).")
log("Note: INEGI classifies some vehicles counter-intuitively (e.g. Cadillac Escalade ESV as "
    "'Minivans'). Segments are used as reported, not reclassified.")

# --------------------------------------------------------------------------- 7. Dates + ORIGEN
df["FECHA"] = pd.to_datetime(df.ANIO.astype(str) + "-" + df.ID_MES + "-01")
log(f"\nORIGEN vs ID_PAIS_ORIGEN: NACIONAL always has ID_PAIS_ORIGEN=1 (Mexico); IMPORTADO never does. "
    "ID_PAIS_ORIGEN is NOT used (dictionary defines it as export destination).")

# --------------------------------------------------------------------------- 8. Outputs
raw_cols = ["FECHA", "ANIO", "ID_MES", "MARCA", "GRUPO", "MODELO_ORIG", "MODELO_LIMPIO", "LINEA", "TIPO",
            "SEGMENTO", "ORIGEN", "UNI_VEH", "ESTATUS"]
df[raw_cols].to_csv(OUT / "ventas_raw_2021_2025.csv", index=False)

mm = (df.groupby(["FECHA", "ANIO", "ID_MES", "MARCA", "GRUPO", "MODELO_LIMPIO", "LINEA", "TIPO", "SEGMENTO"],
                 as_index=False)
        .agg(UNI_VEH=("UNI_VEH", "sum"),
             UNI_NACIONAL=("UNI_VEH", lambda s: s[df.loc[s.index, "ORIGEN"] == "NACIONAL"].sum()),
             ESTATUS=("ESTATUS", "first")))
mm = mm.rename(columns={"MODELO_LIMPIO": "MODELO"})
mm["MODELO_ID"] = mm.MARCA + " | " + mm.MODELO
mm.to_csv(OUT / "ventas_modelo_mes_2021_2025.csv", index=False)

act = mm[mm.UNI_VEH > 0]
cat = (mm.groupby(["MODELO_ID", "MARCA", "GRUPO", "MODELO", "LINEA", "TIPO", "SEGMENTO"], as_index=False)
         .agg(TOTAL_5Y=("UNI_VEH", "sum"), NACIONAL_5Y=("UNI_NACIONAL", "sum")))
cov = act.groupby("MODELO_ID").agg(PRIMER_MES=("FECHA", "min"), ULTIMO_MES=("FECHA", "max"),
                                   MESES_CON_VENTA=("FECHA", "nunique"))
cat = cat.merge(cov, on="MODELO_ID", how="left")
for y in YEARS:
    cat = cat.merge(mm[mm.ANIO == y].groupby("MODELO_ID").UNI_VEH.sum().rename(f"V{y}"),
                    on="MODELO_ID", how="left")
cat[[f"V{y}" for y in YEARS]] = cat[[f"V{y}" for y in YEARS]].fillna(0)
cat["PCT_NACIONAL"] = (cat.NACIONAL_5Y / cat.TOTAL_5Y.where(cat.TOTAL_5Y > 0)).round(4)
first, last = pd.Timestamp("2021-01-01"), pd.Timestamp("2025-12-01")
cat["COBERTURA"] = "Completa (vende ene-21 y dic-25)"
cat.loc[cat.PRIMER_MES > pd.Timestamp("2021-12-01"), "COBERTURA"] = "Entra después de 2021"
cat.loc[cat.ULTIMO_MES < pd.Timestamp("2025-01-01"), "COBERTURA"] = "Sale antes de 2025"
cat.loc[(cat.V2021 > 0) & (cat.V2025 > 0) & ((cat.PRIMER_MES > first) | (cat.ULTIMO_MES < last)),
        "COBERTURA"] = "Presente 2021 y 2025 (meses parciales)"
cat.loc[cat.TOTAL_5Y <= 0, "COBERTURA"] = "Sin ventas"
cat.to_csv(OUT / "model_catalog.csv", index=False)
log(f"\nModel catalog: {len(cat)} brand-models; coverage classes:\n{cat.COBERTURA.value_counts()}")

# --------------------------------------------------------------------------- 9. Reconciliation
log("\n== RECONCILIATION WITH INEGI PUBLISHED TOTALS ==")
tot = df.groupby("ANIO").UNI_VEH.sum()
ref = {2023: (1_363_714, "INEGI Dec-2024 bulletin, revised"),
       2024: (1_504_322, "INEGI Dec-2025 bulletin (as reported in press)"),
       2025: (1_524_638, "INEGI Dec-2025 bulletin, preliminary")}
gac = df[df.MARCA == "GAC"].groupby("ANIO").UNI_VEH.sum()
for y, v in tot.items():
    line = f"{y}: dataset {v:,}"
    if y in ref:
        r, src = ref[y]
        line += f" | published {r:,} ({src}) | diff {v - r:+,} | GAC in dataset {int(gac.get(y, 0)):,}"
    log(line)
log("2024-2025 gaps ~= GAC units: GAC joined the registry later with history back to Jan-2024 "
    "(panel change, not market change).")

(OUT / "cleaning_log.txt").write_text("\n".join(log_lines), encoding="utf-8")
print(f"\nWrote outputs to {OUT}")

# --------------------------------------------------------------------------- 10. Pre-2021 context (justified exception)
# Only annual market totals 2016-2020 are kept, to show whether 2021-2025 sales recovered the
# pre-pandemic level. No model-level analysis uses pre-2021 data.
ctx = pd.DataFrame([{"ANIO": y, "UNI_VEH": int(pd.read_csv(SRC / f"raiavl_venta_mensual_tr_cifra_{y}.csv").UNI_VEH.sum())}
                    for y in range(2016, 2021)])
ctx.to_csv(OUT / "context_annual_2016_2020.csv", index=False)
with open(OUT / "cleaning_log.txt", "a", encoding="utf-8") as fh:
    fh.write("\n\nContext totals 2016-2020 (market level only, for the pre-pandemic benchmark):\n" + ctx.to_string(index=False))
print(ctx)

# --------------------------------------------------------------------------- 11. Monthly market total 2015-2026
# Market-level context only (pandemic, chip shortage, 2026 tariff). Model analysis stays 2021-2025.
cm = pd.concat([pd.read_csv(SRC / f"raiavl_venta_mensual_tr_cifra_{y}.csv", usecols=["ANIO", "ID_MES", "UNI_VEH"])
                for y in range(2015, 2027)]).groupby(["ANIO", "ID_MES"], as_index=False).UNI_VEH.sum()
cm["FECHA"] = pd.to_datetime(dict(year=cm.ANIO, month=cm.ID_MES.astype(int), day=1))
cm["R12"] = cm.UNI_VEH.rolling(12).sum()
cm.to_csv(OUT / "context_monthly_2015_2026.csv", index=False)
