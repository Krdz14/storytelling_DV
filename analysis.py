"""
analysis.py — metric layer for the dashboard. Every percentage documents its denominator.

Conventions
-----------
* Unit of analysis: brand-model (MODELO_ID = "MARCA | MODELO"), or nameplate lineage when the
  user turns lineage on (e.g. KIA Río Sedan → K3 Sedán counted as one product line).
* Market share (national)  = model units in year / ALL units in year (all brands, current origin filter).
* Segment share            = model units in year / ALL units of that SEGMENTO in year.
* Brand contribution       = model units in year / units of that MARCA in year.
* Brand/segment FILTERS only choose which models are displayed; they never shrink a denominator.
* Growth (%)               = U_end / U_base - 1, only for models with ≥ MIN_BASE_MONTHS months of
  sales in the base year (avoids "infinite" growth from launches in the base year).
* CAGR                     = (U_end / U_base) ** (1 / (end - base)) - 1, same eligibility, U_end > 0.
* Consistency (CV)         = std / mean of monthly units in the end year (lower = steadier).
"""
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent / "data" / "processed"
MIN_BASE_MONTHS = 10

CHINESE_BRANDS = ["MG Motor", "JAC", "Chirey", "Omoda", "JETOUR", "Jetour Soueast", "Changan",
                  "Geely", "GAC", "Great Wall Motor", "MOTORNATION", "Foton"]

# Registry (panel) events visible in the data — used for chart annotations and coverage notes.
PANEL_EVENTS = [
    ("2023-10-01", "Great Wall joins registry"),
    ("2024-01-01", "GAC, Geely, Foton join (GAC back-filled)"),
    ("2025-01-01", "Changan joins"),
    ("2025-04-01", "Chirey, Omoda, JETOUR stop reporting"),
]


BRAND_SHORT = {"General Motors": "GM", "Ford Motor": "Ford", "Great Wall Motor": "GWM", "MG Motor": "MG",
               "Mercedes Benz": "Mercedes"}


def nice(model_id: str) -> str:
    """Readable label: 'KIA | KIA K3 Sedán' -> 'KIA K3 Sedán'; 'General Motors | Aveo' -> 'GM Aveo'."""
    if " | " not in model_id:
        return model_id
    brand, model = model_id.split(" | ", 1)
    b = BRAND_SHORT.get(brand, brand)
    if model.upper().startswith(b.upper()) or model.upper().startswith(brand.split()[0].upper()):
        return model
    return f"{b} {model}"


def load():
    mm = pd.read_csv(DATA / "ventas_modelo_mes_2021_2025.csv", parse_dates=["FECHA"])
    cat = pd.read_csv(DATA / "model_catalog.csv", parse_dates=["PRIMER_MES", "ULTIMO_MES"])
    ctx = pd.read_csv(DATA / "context_annual_2016_2020.csv")
    return mm, cat, ctx


def prepare(mm: pd.DataFrame, origin: str = "Todos", lineage: bool = False) -> pd.DataFrame:
    """Return a tidy monthly table with one unit column U for the chosen origin and identifier."""
    d = mm.copy()
    if origin == "Nacional":
        d["U"] = d.UNI_NACIONAL
    elif origin == "Importado":
        d["U"] = d.UNI_VEH - d.UNI_NACIONAL
    else:
        d["U"] = d.UNI_VEH
    d["ID"] = d.LINEA if lineage else d.MODELO_ID
    # one segment/tipo per ID (most recent with sales)
    seg = (d[d.U > 0].sort_values("FECHA").groupby("ID")[["SEGMENTO", "TIPO"]].last())
    d = d.drop(columns=["SEGMENTO", "TIPO"]).merge(seg, on="ID", how="left")
    d = d.dropna(subset=["SEGMENTO"])
    d["MES"] = d.FECHA.dt.month
    d["NOMBRE"] = d.ID.map(nice)
    return (d.groupby(["FECHA", "ANIO", "MES", "MARCA", "ID", "NOMBRE", "SEGMENTO", "TIPO"], as_index=False)
              .U.sum())


def replaced_models(cat: pd.DataFrame) -> dict:
    """Old nameplates replaced by a successor in the same lineage -> successor name."""
    out = {}
    for linea, g in cat[cat.LINEA != cat.MODELO_ID].groupby("LINEA"):
        g = g.sort_values("ULTIMO_MES")
        if len(g) > 1:
            out[g.iloc[0].MODELO_ID] = g.iloc[-1].MODELO
    return out


def model_metrics(d: pd.DataFrame, y0: int, y1: int, cat: pd.DataFrame) -> pd.DataFrame:
    yrs = list(range(y0, y1 + 1))
    w = d[d.ANIO.isin(yrs)]
    piv = w.pivot_table(index="ID", columns="ANIO", values="U", aggfunc="sum").reindex(columns=yrs).fillna(0)
    info = w.groupby("ID")[["MARCA", "NOMBRE", "SEGMENTO", "TIPO"]].first()
    m = info.join(piv)
    m["U0"], m["U1"] = m[y0], m[y1]
    m["CUM"] = piv.sum(axis=1)
    m["ABS"] = m.U1 - m.U0

    active = w[w.U > 0].groupby(["ID", "ANIO"]).MES.nunique().unstack().reindex(columns=yrs).fillna(0)
    m["MESES_BASE"] = active[y0].reindex(m.index).fillna(0)
    m["MESES_FIN"] = active[y1].reindex(m.index).fillna(0)
    m["ELEGIBLE"] = m.MESES_BASE >= MIN_BASE_MONTHS
    n = max(y1 - y0, 1)
    ok = m.ELEGIBLE & (m.U0 > 0)
    m["PCT"] = np.where(ok, m.U1 / m.U0.where(m.U0 > 0) - 1, np.nan)
    m["CAGR"] = np.where(ok & (m.U1 > 0), (m.U1 / m.U0.where(m.U0 > 0)) ** (1 / n) - 1, np.nan)

    tot = w.groupby("ANIO").U.sum()
    m["SH0"], m["SH1"] = m.U0 / tot[y0], m.U1 / tot[y1]
    seg = w.groupby(["SEGMENTO", "ANIO"]).U.sum().unstack()
    m["SEG0"] = m.U0 / m.SEGMENTO.map(seg[y0])
    m["SEG1"] = m.U1 / m.SEGMENTO.map(seg[y1])
    m["DSEG_PP"] = (m.SEG1 - m.SEG0) * 100
    m["SEG_PCT"] = m.SEGMENTO.map(seg[y1] / seg[y0] - 1)
    m["SEG_CAGR"] = m.SEGMENTO.map((seg[y1] / seg[y0]) ** (1 / n) - 1)
    m["VS_SEG_PP"] = (m.PCT - m.SEG_PCT) * 100

    brand = w.groupby(["MARCA", "ANIO"]).U.sum().unstack()
    m["BRAND_SH1"] = m.U1 / m.MARCA.map(brand[y1]).replace(0, np.nan)

    # sustained growth: share of year-on-year steps that were positive
    if len(yrs) > 1:
        steps = piv.diff(axis=1).iloc[:, 1:]
        m["UP_STEPS"] = (steps > 0).sum(axis=1).reindex(m.index)
        m["DOWN_STEPS"] = (steps < 0).sum(axis=1).reindex(m.index)
    else:
        m["UP_STEPS"] = m["DOWN_STEPS"] = 0
    m["N_STEPS"] = len(yrs) - 1

    end = w[w.ANIO == y1]
    cv = end.groupby(["ID", "MES"]).U.sum().unstack().reindex(columns=range(1, 13)).fillna(0)
    m["CV"] = (cv.std(axis=1) / cv.mean(axis=1).replace(0, np.nan)).reindex(m.index)
    peak = w.groupby(["ID", "FECHA"]).U.sum().groupby("ID").max()
    m["PEAK_SHARE"] = (peak / m.CUM.replace(0, np.nan)).reindex(m.index)

    rep = replaced_models(cat)
    last = cat.set_index("MODELO_ID").ULTIMO_MES
    m["ESTADO"] = "Active"
    stopped = m.index.map(lambda i: last.get(i, pd.Timestamp(f"{y1}-12-01")) < pd.Timestamp(f"{y1}-10-01"))
    m.loc[stopped & (m.U0 > 0), "ESTADO"] = "Stopped selling / reporting"
    for old, new in rep.items():
        if old in m.index:
            m.loc[old, "ESTADO"] = f"Replaced by {new}"
    m.loc[(m.U0 == 0) & (m.U1 > 0), "ESTADO"] = "New (no base year)"
    m.loc[(m.U0 > 0) & ~m.ELEGIBLE & (m.U1 > 0), "ESTADO"] = "Partial base year"
    m["RANK0"] = m.U0.rank(ascending=False, method="min")
    m["RANK1"] = m.U1.rank(ascending=False, method="min")
    return m.reset_index()


def classify(m: pd.DataFrame, market_cagr: float, high_vol: int, min_vol: int) -> pd.DataFrame:
    """Strategic portfolio classes (Section 10). Only models with a full base year are classified."""
    m = m.copy()
    m["CLASE"] = "Insufficient history"
    e = m.ELEGIBLE & (m.U0 > 0)
    big = m.U1 >= high_vol
    small = (m.U1 >= min_vol) & ~big
    grow = m.CAGR > market_cagr
    gain = m.DSEG_PP > 0
    sustained_up = m.UP_STEPS >= np.ceil(m.N_STEPS * 0.5)
    sustained_down = m.DOWN_STEPS >= np.ceil(m.N_STEPS * 0.5)
    replaced = m.ESTADO.str.startswith("Replaced")

    m.loc[e, "CLASE"] = "Monitor"
    m.loc[e & (m.U1 < min_vol) & ~replaced, "CLASE"] = "Marginal volume"
    m.loc[e & small & grow & gain, "CLASE"] = "C · Investigate"
    m.loc[e & big & ~(m.CAGR < 0), "CLASE"] = "B · Protect"
    m.loc[e & big & grow & gain & sustained_up, "CLASE"] = "A · Prioritize"
    review = e & (m.U0 >= min_vol) & ((m.CAGR < 0) | (m.U1 <= 0)) & (m.DSEG_PP < 0) & sustained_down & ~replaced
    m.loc[review, "CLASE"] = "D · Review"
    m.loc[e & replaced, "CLASE"] = "Replaced (see successor)"
    return m


def brand_concentration(d: pd.DataFrame, year: int) -> pd.DataFrame:
    w = d[d.ANIO == year].groupby(["MARCA", "ID", "NOMBRE"]).U.sum().reset_index()
    w = w[w.U > 0]
    rows = []
    for b, g in w.groupby("MARCA"):
        g = g.sort_values("U", ascending=False)
        t = g.U.sum()
        s = g.U / t
        rows.append({"MARCA": b, "ANIO": year, "TOTAL": t, "N_MODELOS": len(g), "TOP1": s.iloc[0],
                     "TOP3": s.head(3).sum(), "HHI": float((s * 100).pow(2).sum()),
                     "LIDER": g.ID.iloc[0].split(" | ")[-1]})
    return pd.DataFrame(rows)


def seasonality_index(d: pd.DataFrame, ids, y0: int, y1: int) -> pd.DataFrame:
    """Month-of-year index = units in month / average monthly units of that model in that year,
    averaged over years where the model sold in all 12 months. 1.00 = an average month."""
    w = d[d.ID.isin(ids) & d.ANIO.between(y0, y1)].groupby(["ID", "ANIO", "MES"]).U.sum().reset_index()
    full = w[w.U > 0].groupby(["ID", "ANIO"]).MES.nunique()
    full = full[full == 12].reset_index()[["ID", "ANIO"]]
    w = w.merge(full, on=["ID", "ANIO"])
    w["IDX"] = w.U / w.groupby(["ID", "ANIO"]).U.transform("mean")
    return w.groupby(["ID", "MES"]).IDX.mean().unstack()


def fmt_int(x):
    return f"{x:,.0f}"


def fmt_pct(x, d=1, sign=False):
    if pd.isna(x):
        return "n/d"
    return f"{x*100:+.{d}f}%" if sign else f"{x*100:.{d}f}%"
