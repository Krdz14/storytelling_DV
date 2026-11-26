"""02_eda.py — Exploratory analysis on the cleaned RAIAVL model-month table (2021-2025)."""
from pathlib import Path
import numpy as np, pandas as pd
pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 200)
P = Path(__file__).resolve().parents[1] / "data" / "processed"
mm = pd.read_csv(P / "ventas_modelo_mes_2021_2025.csv", parse_dates=["FECHA"])
cat = pd.read_csv(P / "model_catalog.csv", parse_dates=["PRIMER_MES", "ULTIMO_MES"])
raw = pd.read_csv(P / "ventas_raw_2021_2025.csv")

print("== Segment/TIPO change =="); d = mm.groupby("MODELO_ID").SEGMENTO.nunique()
print(mm[mm.MODELO_ID.isin(d[d > 1].index)].groupby(["MODELO_ID", "ANIO", "SEGMENTO", "TIPO"]).UNI_VEH.sum())

yr = mm.groupby("ANIO").UNI_VEH.sum(); print("\n== Market by year ==\n", yr, "\nYoY %\n", (yr.pct_change()*100).round(1))
print("CAGR 21-25: %.1f%%" % ((yr[2025]/yr[2021])**(1/4)*100-100))
m = mm.groupby("FECHA").UNI_VEH.sum()
print("\nMin/Max month:", m.idxmin().date(), m.min(), "|", m.idxmax().date(), m.max())
seas = mm.assign(M=mm.FECHA.dt.month).groupby(["ANIO","M"]).UNI_VEH.sum().unstack()
idx = seas.div(seas.mean(axis=1), axis=0); print("\n== Seasonality index (month / year avg) ==\n", idx.round(2), "\nmean\n", idx.mean().round(3))

sy = mm.pivot_table(index="SEGMENTO", columns="ANIO", values="UNI_VEH", aggfunc="sum")
print("\n== Segment units ==\n", sy); print("Segment share %\n", (sy/sy.sum()*100).round(1))
print("Segment CAGR %\n", ((sy[2025]/sy[2021])**0.25*100-100).round(1))
print("TIPO share\n", (mm.pivot_table(index="TIPO", columns="ANIO", values="UNI_VEH", aggfunc="sum")/yr*100).round(1))

my = mm.pivot_table(index="MODELO_ID", columns="ANIO", values="UNI_VEH", aggfunc="sum").fillna(0)
for y in [2021, 2025]:
    t = my[y].sort_values(ascending=False)
    print(f"\n== Top 20 {y} ==")
    print(pd.DataFrame({"units": t.head(20), "share%": (t.head(20)/yr[y]*100).round(2), "rank": range(1, 21)}))
    print(f"Top10 share {t.head(10).sum()/yr[y]*100:.1f}%  Top20 {t.head(20).sum()/yr[y]*100:.1f}%  active models {(t>0).sum()}")
t21 = set(my[2021].nlargest(10).index); t25 = set(my[2025].nlargest(10).index)
print("\nIn top10 both:", sorted(t21 & t25)); print("Left:", sorted(t21 - t25)); print("Entered:", sorted(t25 - t21))
r = my.rank(ascending=False, method="min"); print("\nTop10 rank paths\n", r.loc[sorted(t21 | t25)].astype(int))
alwaysTop10 = [i for i in my.index if (r.loc[i] <= 10).all()]; print("Top10 all 5 years:", alwaysTop10)

print("\n== Cumulative 5y top 15 ==\n", my.sum(axis=1).nlargest(15))

base = cat.set_index("MODELO_ID")
g = my[(my[2021] >= 1000) & (my[2025] > 0)].copy()
g["abs"] = g[2025]-g[2021]; g["pct"] = (g[2025]/g[2021]-1)*100; g["cagr"] = ((g[2025]/g[2021])**0.25-1)*100
g["cov"] = base.loc[g.index, "COBERTURA"]
print("\n== Biggest absolute gains (2021>=1000) ==\n", g.nlargest(15, "abs")[[2021,2025,"abs","pct","cagr","cov"]].round(1))
print("\n== Biggest absolute losses (in 2021) ==\n", (my[2025]-my[2021]).nsmallest(15).to_frame("abs").join(my[[2021,2025]]).join(base.COBERTURA))
print("\n== Fastest % growth (2021>=1000, 2025>=5000) ==\n", g[g[2025] >= 5000].nlargest(15, "pct")[[2021,2025,"abs","pct","cagr","cov"]].round(1))
new = my[(my[2021] == 0) & (my[2025] > 0)][2025].nlargest(15); print("\n== New since 2021, biggest 2025 ==\n", new.to_frame().join(base[["PRIMER_MES"]]))

# segment share for top models
seg = mm.groupby(["ANIO","SEGMENTO"]).UNI_VEH.sum()
ms = mm.groupby(["MODELO_ID","SEGMENTO","ANIO"]).UNI_VEH.sum().reset_index()
ms["seg_share"] = ms.UNI_VEH / ms.set_index(["ANIO","SEGMENTO"]).index.map(seg)
for s in ["SUV's","Subcompactos","Pick Ups","Compactos"]:
    x = ms[(ms.SEGMENTO == s)&(ms.ANIO.isin([2021,2025]))].pivot_table(index="MODELO_ID", columns="ANIO", values="seg_share").fillna(0)
    x = x.sort_values(2025, ascending=False).head(8)*100
    print(f"\n== {s} share% top8 2025 ==\n", x.round(1))
    top3 = [ms[(ms.SEGMENTO==s)&(ms.ANIO==y)].seg_share.nlargest(3).sum()*100 for y in range(2021,2026)]
    print("top3 share by year", np.round(top3,1))

# HHI by segment
print("\n== HHI (model level) by segment ==")
print(ms.assign(s2=(ms.seg_share*100)**2).groupby(["SEGMENTO","ANIO"]).s2.sum().unstack().round(0))

# brand
by = mm.pivot_table(index="MARCA", columns="ANIO", values="UNI_VEH", aggfunc="sum").fillna(0)
print("\n== Brand share % ==\n", (by/by.sum()*100).round(2).sort_values(2025, ascending=False).head(20))
bm = mm.groupby(["MARCA","ANIO","MODELO_ID"]).UNI_VEH.sum().reset_index()
def top3(grp): s = grp.UNI_VEH.sort_values(ascending=False); return pd.Series({"top3": s.head(3).sum()/s.sum()*100, "n": (s>0).sum(), "top1": s.iloc[0]/s.sum()*100, "lead": grp.loc[s.index[0],"MODELO_ID"].split(" | ")[1]})
c = bm[bm.ANIO.isin([2021,2025])].groupby(["MARCA","ANIO"]).apply(top3, include_groups=False).unstack("ANIO")
big = by[by[2025] >= 15000].index
print("\n== Brand concentration (brands >=15k in 2025) ==\n", c.loc[big].round(1).sort_values(("top3",2025), ascending=False))

# origin
o = raw.pivot_table(index="ANIO", columns="ORIGEN", values="UNI_VEH", aggfunc="sum"); print("\n== Origin share% ==\n", (o.div(o.sum(axis=1), axis=0)*100).round(1))

# consistency: CV of monthly sales 2025 for top models
top = my[2025].nlargest(20).index
cv = mm[mm.MODELO_ID.isin(top)&(mm.ANIO==2025)].groupby("MODELO_ID").UNI_VEH.agg(lambda s: s.std()/s.mean()).sort_values()
print("\n== CV monthly 2025 top20 ==\n", cv.round(2))
# exceptional month dependency: max month share of 5y for big gainers
pk = mm[mm.MODELO_ID.isin(g.nlargest(15,"abs").index)].groupby("MODELO_ID").UNI_VEH.agg(lambda s: s.max()/s.sum()*100)
print("\nPeak month as % of 5y total (gainers)\n", pk.round(1))
# Chinese brands share
cn = ["MG Motor","JAC","Chirey","Omoda","JETOUR","Jetour Soueast","Changan","Geely","GAC","Great Wall Motor","MOTORNATION","Foton"]
print("\nChinese-brand reported share %:", (by.loc[by.index.isin(cn)].sum()/by.sum()*100).round(1).to_dict())
