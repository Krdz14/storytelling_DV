"""
The Models That Move the Market — Streamlit dashboard.
Run:  streamlit run app.py      (after: python3 scripts/01_clean_data.py)
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analysis as A

st.set_page_config(page_title="The Models That Move the Market", page_icon="🚗", layout="wide")

# ----------------------------------------------------------------------------- visual system
INK, INK2, MUTED, GRID, AXIS = "#0b0b0b", "#52514e", "#8a8880", "#ebeae6", "#c9c7c1"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100",
                                                           "#e87ba4", "#008300", "#6250d6", "#e34948")
SERIES = [BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED]
CONTEXT, LIGHT = "#b9b7b0", "#dcdad4"
SEG_EN = {"SUV's": "SUVs", "Subcompactos": "Subcompact", "Compactos": "Compact", "Pick Ups": "Pickups",
          "Minivans": "Minivans", "De Lujo": "Luxury", "Deportivos": "Sports"}
SEG_ORDER = ["SUVs", "Subcompact", "Compact", "Pickups", "Minivans", "Luxury", "Sports"]
SEG_COLOR = dict(zip(SEG_ORDER, SERIES))
CLASS_STYLE = {  # 3 validated hues + neutral ink; symbol is the secondary encoding
    "A · Prioritize": (BLUE, "circle"), "B · Protect": (AQUA, "square"),
    "C · Investigate": (INK2, "diamond"), "D · Review": (ORANGE, "triangle-down")}
CFG = {"displayModeBar": False}

st.markdown("""
<style>
  .block-container {padding-top: 1.6rem; max-width: 1250px;}
  h1 {font-size: 2.0rem !important; line-height: 1.15;}
  h4 {margin-bottom: 0.1rem !important;}
  .kicker {color:#52514e; font-size:0.95rem; margin-top:-0.4rem;}
  .note {border-left: 3px solid #eda100; background:#fdf8ec; padding:0.55rem 0.8rem; border-radius:4px;
         font-size:0.88rem; color:#3b3a37; margin:0.3rem 0 0.8rem 0;}
  .story {border-left: 3px solid #2a78d6; background:#f3f7fd; padding:0.7rem 0.9rem; border-radius:4px;
          margin:0.4rem 0 1rem 0;}
  div[data-testid="stMetricValue"] {font-size: 1.6rem;}
</style>""", unsafe_allow_html=True)


def style(fig, h=430, xt=None, yt=None, legend=True, xfmt=None, yfmt=None):
    fig.update_layout(
        height=h, font=dict(family="Inter, Segoe UI, Helvetica, Arial", size=13, color=INK),
        paper_bgcolor="white", plot_bgcolor="white", margin=dict(l=8, r=24, t=16, b=8),
        hoverlabel=dict(bgcolor="white", bordercolor=AXIS, font=dict(color=INK, size=12)),
        showlegend=legend, legend=dict(orientation="h", x=0, y=1.02, xanchor="left", yanchor="bottom",
                                       title=None, font=dict(color=INK2)),
        barcornerradius=4, bargap=0.28)
    fig.update_xaxes(title=xt, showgrid=False, linecolor=AXIS, tickfont=dict(color=INK2), zeroline=False,
                     title_font=dict(color=INK2), tickformat=xfmt, automargin=True)
    fig.update_yaxes(title=yt, gridcolor=GRID, linecolor=AXIS, tickfont=dict(color=INK2), zeroline=False,
                     title_font=dict(color=INK2), tickformat=yfmt, automargin=True)
    fig.update_layout(legend_traceorder="normal")
    return fig


def block(num, headline, subtitle, fig, finding, implication, what, why, takeaway, decision):
    st.markdown(f"#### {headline}")
    st.markdown(f"<div class='kicker'>Chart {num} · {subtitle}</div>", unsafe_allow_html=True)
    st.plotly_chart(fig, width="stretch", config=CFG)
    c1, c2 = st.columns(2)
    c1.markdown(f"**Finding.** {finding}")
    c2.markdown(f"**Business implication.** {implication}")
    with st.expander("How to read and use this chart"):
        st.markdown(f"- **What it shows:** {what}\n- **Why it matters:** {why}\n"
                    f"- **Takeaway for the audience:** {takeaway}\n- **Decision it supports:** {decision}")
    st.write("")


def note(text):
    st.markdown(f"<div class='note'>⚠️ {text}</div>", unsafe_allow_html=True)


def story(text):
    st.markdown(f"<div class='story'>{text}</div>", unsafe_allow_html=True)


fi, fp = A.fmt_int, A.fmt_pct


def spread(vals, gap):
    """Nudge label positions apart (same order) so no two are closer than `gap`."""
    order = np.argsort(vals); out = np.array(vals, dtype=float)
    for k in range(1, len(order)):
        a, b = order[k - 1], order[k]
        if out[b] - out[a] < gap:
            out[b] = out[a] + gap
    return out
short = A.nice


# ----------------------------------------------------------------------------- data
@st.cache_data
def load():
    mm, cat, ctx = A.load()
    mm["SEGMENTO"] = mm.SEGMENTO.map(SEG_EN).fillna(mm.SEGMENTO)
    cat["SEGMENTO"] = cat.SEGMENTO.map(SEG_EN).fillna(cat.SEGMENTO)
    return mm, cat, ctx


@st.cache_data
def prepared(origin, lineage):
    mm, cat, _ = load()
    return A.prepare(mm, origin, lineage)


@st.cache_data
def metrics(origin, lineage, y0, y1):
    _, cat, _ = load()
    return A.model_metrics(prepared(origin, lineage), y0, y1, cat)


mm, cat, ctx = load()

# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Filters")
    y0, y1 = st.select_slider("Comparison window (base → end year)", options=list(range(2021, 2026)),
                              value=(2021, 2025))
    if y0 == y1:
        st.warning("Choose two different years; using base = end − 1.")
        y0 = max(2021, y1 - 1) if y1 > 2021 else 2021
        y1 = 2022 if y1 == 2021 else y1
    segs = st.multiselect("Segment", SEG_ORDER, default=[], placeholder="All segments")
    brands_all = sorted(mm.MARCA.unique())
    brands = st.multiselect("Brand", brands_all, default=[], placeholder="All brands")
    origin = st.radio("Vehicle origin", ["Todos", "Nacional", "Importado"], horizontal=True,
                      format_func=lambda o: {"Todos": "All", "Nacional": "Built in Mexico",
                                             "Importado": "Imported"}[o])
    lineage = st.toggle("Count replaced nameplates as one line", value=False,
                        help="Joins KIA Río→K3, KIA Forte→K4 and VW Vento→Virtus into one product line.")
    with st.expander("Thresholds for rankings & classes"):
        min_vol = st.number_input("Minimum units (base year) to rank growth", 500, 20000, 1000, 500)
        min_end = st.number_input("Minimum units (end year) for growth rankings", 500, 30000, 5000, 500)
        high_vol = st.number_input("'High volume' threshold (end-year units)", 2000, 50000, 10000, 1000)
    st.divider()
    st.caption("**Coverage reminders**  \n• BYD and other non-AMIA brands never appear.  \n"
               "• Chirey, Omoda, JETOUR: no data after Mar-2025.  \n• GAC back-filled from Jan-2024.  \n"
               "• Vintage: INEGI RAIAVL, revised to Oct-2026 (published 9-Nov-2026).  \n"
               "• Shares always use the whole market as denominator; filters only choose what is shown.")

d = prepared(origin, lineage)
M = metrics(origin, lineage, y0, y1)
show = M.copy()
if segs:
    show = show[show.SEGMENTO.isin(segs)]
if brands:
    show = show[show.MARCA.isin(brands)]
dv = d.copy()
if segs:
    dv = dv[dv.SEGMENTO.isin(segs)]
if brands:
    dv = dv[dv.MARCA.isin(brands)]
tot = d.groupby("ANIO").U.sum()
mkt_cagr = (tot[y1] / tot[y0]) ** (1 / (y1 - y0)) - 1
C = A.classify(M, mkt_cagr, high_vol, 2000)
scope = ("all segments" if not segs else ", ".join(segs)) + " · " + ("all brands" if not brands else f"{len(brands)} brand(s)") \
    + " · " + {"Todos": "all origins", "Nacional": "built in Mexico", "Importado": "imported"}[origin]

# ----------------------------------------------------------------------------- header
st.title("The Models That Move the Market")
st.markdown("<div class='kicker'>Performance and competitive positioning of light-vehicle models in Mexico, "
            "2021–2025 · Source: INEGI, RAIAVL — retail sales (ventas al público)</div>", unsafe_allow_html=True)
st.write("")

tabs = st.tabs(["Introduction", "1 · The market", "2 · Winners & losers", "3 · Competitive positioning",
                "4 · Brand portfolios", "5 · Opportunities", "Recommendations", "Data & method"])

# ============================================================================= INTRO
with tabs[0]:
    full = metrics("Todos", False, 2021, 2025)
    t = prepared("Todos", False).groupby("ANIO").U.sum()
    top10_21 = set(full.nlargest(10, "U0").ID); top10_25 = set(full.nlargest(10, "U1").ID)
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Light vehicles sold, 2025", fi(t[2025]), f"{(t[2025]/t[2024]-1)*100:+.1f}% vs 2024")
    k2.metric("Annual growth 2021→2025 (CAGR)", fp((t[2025]/t[2021])**0.25-1))
    k3.metric("Models with sales, 2025", fi((full.U1 > 0).sum()), f"{int((full.U1>0).sum()-(full.U0>0).sum()):+d} vs 2021")
    k4.metric("2021 top-10 still top-10 in 2025", f"{len(top10_21 & top10_25)} of 10")

    st.subheader("The business problem")
    st.markdown(
        "Mexico's light-vehicle market grew from **1.01 million** units in 2021 to **1.53 million** in 2025 — "
        "but that growth did not lift every product. Behind the total, some nameplates captured most of the new "
        "demand, others lost ground inside booming segments, and more than a hundred new models (many from "
        "Chinese brands) arrived to compete. **For a manufacturer, the market total is the wrong unit of "
        "analysis: portfolio decisions are made model by model.**")
    st.markdown("**Audience.** Automakers in Mexico: brand managers, product strategists and commercial "
                "directors who decide which models to push, protect, re-position or watch.")
    st.markdown("**Central question.** *How has demand for individual models changed between 2021 and 2025, and "
                "what does it reveal about which models companies should prioritize, monitor or reconsider?*")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Hypotheses tested** (verdicts in the *Recommendations* tab)\n"
                    "- **H1** Leadership changes: 2021 leaders are not necessarily 2025 leaders.\n"
                    "- **H2** Sales are concentrated in a few models within certain segments.\n"
                    "- **H3** Models don't follow their segment: some beat it, some lose share inside growing ones.")
    with c2:
        st.markdown("**Why the *Ventas al público* table.** It is the only RAIAVL table with model-level demand "
                    "*inside Mexico*, for every brand reporting to AMIA, including imports. Production and exports "
                    "describe supply for foreign markets, not what Mexican buyers choose; the hybrid/EV table has "
                    "no model detail.")
    st.subheader("Executive summary (full market, 2021 vs 2025)")
    story(
        "1. **Growth has stalled at the top.** The market expanded 51% in four years, but only +1.6% in 2025 — "
        "future gains must be taken from competitors, not from a rising tide.<br>"
        "2. **Leadership is half stable, half up for grabs (H1 partly true).** Versa, Aveo, NP300, March and Sentra "
        "stayed in the top 10 every year; the other five places all changed hands (K3 Sedán, CX-30, Virtus, Creta, "
        "Kicks replaced Vento, Río, Forte, Seltos, Hilux).<br>"
        "3. **The market is fragmenting, not concentrating (H2 depends on segment).** The top-10 models' share fell "
        "from 30.7% to 26.9% while the number of models sold rose from 399 to 520. Compacts remain highly "
        "concentrated (Versa ≈ 35% of the segment); SUVs are the most fragmented segment.<br>"
        "4. **Growing with your segment is not enough (H3 supported).** NP300 sold 22% more units yet lost 7.8 "
        "points of pickup share; most large SUVs (Seltos, HR-V, CR-V, RAV4) grew slower than the SUV segment.<br>"
        "5. **The biggest 'losses' are mostly nameplate replacements** (Vento→Virtus, Río→K3, Forte→K4), not lost "
        "customers — a reminder to read declines in context before acting.")
    note("RAIAVL records what AMIA-affiliated companies report. BYD never appears; Chirey/Omoda/JETOUR stop after March 2025; GAC is back-filled from 2024. Totals can move "
         "because the reporting panel changed, not the market. Every chart below flags where this matters.")

# ============================================================================= CH1 MARKET
with tabs[1]:
    st.subheader("Chapter 1 — Understanding the market")
    st.markdown(f"<div class='kicker'>Current view: {scope}</div>", unsafe_allow_html=True)

    # ---- V1 monthly market
    mt = dv.groupby("FECHA").U.sum().reset_index()
    mt["R12"] = mt.U.rolling(12).mean()
    fig = go.Figure()
    fig.add_vrect(x0="2021-01-01", x1="2022-12-31", fillcolor="#f1efe9", line_width=0, layer="below")
    fig.add_annotation(x="2021-12-15", y=1, yref="paper", text="Chip shortage limits supply (2021–22)",
                       showarrow=False, font=dict(size=11, color=INK2), yanchor="top")
    fig.add_trace(go.Scatter(x=mt.FECHA, y=mt.U, name="Monthly sales", mode="lines",
                             line=dict(color=BLUE, width=2), hovertemplate="%{x|%b %Y}: %{y:,.0f} units<extra></extra>"))
    fig.add_trace(go.Scatter(x=mt.FECHA, y=mt.R12, name="12-month average", mode="lines",
                             line=dict(color=INK, width=2, dash="dot"),
                             hovertemplate="%{x|%b %Y} 12-mo avg: %{y:,.0f}<extra></extra>"))
    ymax = mt.U.max()
    for i, (dt, lab) in enumerate(A.PANEL_EVENTS):
        fig.add_shape(type="line", x0=dt, x1=dt, y0=0, y1=ymax * 1.02, line=dict(color=MUTED, width=1, dash="dot"))
        fig.add_annotation(x=dt, y=ymax * (0.62 - 0.09 * i), text=lab, showarrow=False, xanchor="left",
                           xshift=3, font=dict(size=10, color=INK2), bgcolor="rgba(255,255,255,0.85)")
    style(fig, 440, yt="Units sold per month", yfmt=",")
    fig.update_yaxes(rangemode="tozero")
    dec = mt[mt.FECHA.dt.month == 12].U.mean() / mt.U.mean() - 1
    yy = dv.groupby("ANIO").U.sum()
    block(1, f"The market grew {fp(yy[y1]/yy[2021]-1, 0)} since 2021 — but the climb flattened in 2025",
          f"Monthly retail units and 12-month moving average, Jan-2021 to Dec-2025 · {scope}", fig,
          f"Annual sales went {' → '.join(f'{v/1e6:.2f}M' for v in yy.values)} (2021→2025). The 12-month average "
          f"plateaus during 2025 (+{(yy[2025]/yy[2024]-1)*100:.1f}% YoY). December runs {dec*100:.0f}% above an "
          "average month in every year. 2025 is above pre-pandemic 2019 (1.32M) but still below 2016 (1.61M).",
          "Volume growth from the market itself is fading; the next gains have to come from share. Monthly targets "
          "must be compared year-on-year (same month), never month-to-month.",
          "Total units sold to the public each month (blue) and the 12-month moving average that removes seasonality (dotted).",
          "Sets the scale and the rhythm against which every model is judged.",
          "2021–2022 were supply-constrained years; part of 2023's +25% jump is recovery, not new demand.",
          "Setting realistic annual volume targets; reading YoY rather than MoM changes.")
    note("Vertical dotted lines mark changes in the reporting panel. Jumps there can be registry effects. "
         "The January-2026 tariff increase on vehicles from non-FTA countries (e.g. China) falls after this window.")

    # ---- V2 segments
    sy = dv.groupby(["ANIO", "SEGMENTO"]).U.sum().reset_index()
    sy["SH"] = sy.U / sy.groupby("ANIO").U.transform("sum")
    mode = st.radio("Show segments as", ["Units", "Share of market"], horizontal=True, key="segmode")
    fig = go.Figure()
    for s in [x for x in SEG_ORDER if x in sy.SEGMENTO.unique()]:
        g = sy[sy.SEGMENTO == s]
        fig.add_trace(go.Bar(x=g.ANIO, y=g.U if mode == "Units" else g.SH, name=s, marker_color=SEG_COLOR[s],
                             marker_line=dict(color="white", width=2), customdata=np.c_[g.U, g.SH],
                             hovertemplate=f"{s} %{{x}}: %{{customdata[0]:,.0f}} units · %{{customdata[1]:.1%}}<extra></extra>"))
    style(fig, 420, yt="Units sold" if mode == "Units" else "Share of annual sales",
          yfmt="," if mode == "Units" else ".0%")
    fig.update_layout(barmode="stack", bargap=0.35)
    fig.update_xaxes(dtick=1)
    seg_sh = sy.pivot(index="SEGMENTO", columns="ANIO", values="SH")
    lead = seg_sh[y1].idxmax() if not seg_sh.empty else "-"
    gain = (seg_sh[y1] - seg_sh[y0]).sort_values()
    block(2, f"{lead} lead the mix; {gain.index[-1]} gained the most share and {gain.index[0]} lost the most",
          f"Annual retail units by segment, {d.ANIO.min()}–{d.ANIO.max()} · {scope}", fig,
          f"{lead} hold {fp(seg_sh.loc[lead, y1])} of {y1} sales. Biggest share gain {y0}→{y1}: "
          f"{gain.index[-1]} ({(gain.iloc[-1])*100:+.1f} pp); biggest loss: {gain.index[0]} ({gain.iloc[0]*100:+.1f} pp). "
          "Light trucks (SUVs, pickups, minivans) went from 49% to 59% of the full market.",
          "Product pipelines weighted towards sedans/hatchbacks face a shrinking slice of the market even if the "
          "total grows. Segment mix, not just model quality, drives a brand's trajectory.",
          "How many units each segment sold per year; toggle to see each segment as a share of the year.",
          "Model performance only makes sense against the size and direction of its segment (Chapter 3).",
          "The SUV shift is structural and continuous across all five years, not a one-year spike.",
          "Where to allocate launches and marketing budget across body styles.")

    # ---- V2b origin
    o = dv.groupby(["ANIO", "SEGMENTO"]).U.sum()
    if origin == "Todos":
        mo = mm.copy()
        if segs: mo = mo[mo.SEGMENTO.isin(segs)]
        if brands: mo = mo[mo.MARCA.isin(brands)]
        on = mo[mo.ANIO.isin([y0, y1])].groupby(["SEGMENTO", "ANIO"])[["UNI_NACIONAL", "UNI_VEH"]].sum()
        on["SH"] = on.UNI_NACIONAL / on.UNI_VEH
        on = on.SH.unstack().reindex([s for s in SEG_ORDER if s in on.index.get_level_values(0)])
        fig = go.Figure()
        for yv, col in [(y0, CONTEXT), (y1, BLUE)]:
            fig.add_trace(go.Bar(y=on.index, x=on[yv], orientation="h", name=str(yv), marker_color=col,
                                 hovertemplate=f"%{{y}} {yv}: %{{x:.1%}} built in Mexico<extra></extra>"))
        style(fig, 340, xt="Share of segment sales built in Mexico", xfmt=".0%")
        fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.08)
        fig.update_yaxes(autorange="reversed", showgrid=False); fig.update_xaxes(showgrid=True, gridcolor=GRID)
        nat_tot = mo[mo.ANIO.isin([y0, y1])].groupby("ANIO")[["UNI_NACIONAL", "UNI_VEH"]].sum()
        nat_tot = nat_tot.UNI_NACIONAL / nat_tot.UNI_VEH
        block("1b", "Two of every three vehicles Mexicans buy are imported — and that barely moved",
              f"Share of retail units built in Mexico (ORIGEN = NACIONAL), by segment, {y0} vs {y1} · {scope}", fig,
              f"Built-in-Mexico share of sales: {fp(nat_tot[y0])} in {y0} vs {fp(nat_tot[y1])} in {y1}. Compacts "
              "(≈65%) and pickups (≈42%) depend most on local plants; SUVs are ≈77% imported and luxury, sports and "
              "minivans almost entirely imported.",
              "Imported-heavy segments (SUVs) are where tariff and exchange-rate shocks hit retail prices first; "
              "brands with local supply there have a cost-certainty advantage.",
              "For each segment, the share of units whose origin is NACIONAL.",
              "Origin is a supply-chain fact, not brand nationality: a Nissan imported from Asia counts as imported.",
              "Origin mix is stable; it does not explain the 2021–2025 winners on its own.",
              "Sourcing and pricing risk assessment by segment.")
    else:
        st.info("Origin chart 1b is available when the origin filter is set to *All*.")

    # ---- V3 top 10
    S = show[show.U1 > 0]
    t0 = show.nlargest(10, "U0").ID.tolist(); t1 = show.nlargest(10, "U1").ID.tolist()
    ids = list(dict.fromkeys(t1 + [i for i in t0 if i not in t1]))
    tt = show.set_index("ID").loc[ids].sort_values("U1")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=tt.NOMBRE, x=tt.U0, orientation="h", name=str(y0), marker_color=CONTEXT,
                         customdata=tt.RANK0, hovertemplate=f"%{{y}} {y0}: %{{x:,.0f}} (rank #%{{customdata:.0f}})<extra></extra>"))
    fig.add_trace(go.Bar(y=tt.NOMBRE, x=tt.U1, orientation="h", name=str(y1), marker_color=BLUE,
                         customdata=tt.RANK1, hovertemplate=f"%{{y}} {y1}: %{{x:,.0f}} (rank #%{{customdata:.0f}})<extra></extra>"))
    style(fig, 40 + 34 * len(tt) + 60, xt="Units sold in the year", xfmt=",")
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.05)
    fig.update_xaxes(showgrid=True, gridcolor=GRID); fig.update_yaxes(showgrid=False)
    kept = len(set(t0) & set(t1))
    block(3, f"{kept} of {y0}'s top-10 models are still top-10 in {y1}",
          f"Retail units of the models in the top 10 in {y0} or {y1}, sorted by {y1} units · {scope}", fig,
          f"Stayed: {', '.join(short(i) for i in t1 if i in t0) or 'none'}. Entered: "
          f"{', '.join(short(i) for i in t1 if i not in t0) or 'none'}. Left: "
          f"{', '.join(short(i) for i in t0 if i not in t1) or 'none'}. Top-10 share of market: "
          f"{fp(M.nlargest(10,'U0').U0.sum()/tot[y0])} → {fp(M.nlargest(10,'U1').U1.sum()/tot[y1])} (full market).",
          "A core of durable best-sellers exists, but half of the top 10 can be displaced within four years — "
          "leadership must be defended actively. Exits include nameplates replaced by successors (see Chapter 2).",
          "The models that led either year, with their sales in both years (gray = base, blue = end).",
          "Shows whether today's leaders are incumbents or newcomers.",
          "Leadership is partly persistent (H1 partly supported).",
          "Which competitors to benchmark and which incumbents are vulnerable.")

    st.markdown(f"##### Table · Top 20 models in {y1}")
    top20 = show.nlargest(20, "U1").copy()
    top20_t = pd.DataFrame({
        "Rank": top20.RANK1.astype(int), f"Rank {y0}": top20.RANK0.where(top20.U0 > 0).astype("Int64"),
        "Model": top20.NOMBRE, "Segment": top20.SEGMENTO, f"Units {y1}": top20.U1.astype(int),
        "Market share": top20.SH1, "Segment share": top20.SEG1,
        f"Growth vs {y0}": top20.PCT, "CAGR": top20.CAGR, "Status": top20.ESTADO})
    st.dataframe(top20_t, hide_index=True, width="stretch", column_config={
        "Market share": st.column_config.NumberColumn(format="percent"),
        "Segment share": st.column_config.NumberColumn(format="percent"),
        f"Growth vs {y0}": st.column_config.NumberColumn(format="percent"),
        "CAGR": st.column_config.NumberColumn(format="percent"),
        f"Units {y1}": st.column_config.NumberColumn(format="localized")})
    st.caption("Market share = model units / all units in the year. Segment share = model units / all units of its "
               "segment. Growth and CAGR are blank when the model lacked ≥10 months of sales in the base year.")

# ============================================================================= CH2 WINNERS / LOSERS
with tabs[2]:
    st.subheader("Chapter 2 — The winners and the losers")
    st.markdown(f"<div class='kicker'>Current view: {scope} · comparison {y0} vs {y1}</div>", unsafe_allow_html=True)
    elig = show[show.ELEGIBLE & (show.U0 >= min_vol) & (show.U1 >= min_end)]

    # ---- V4 fastest growth
    g4 = elig.nlargest(15, "PCT").sort_values("PCT")
    fig = go.Figure(go.Bar(y=g4.NOMBRE, x=g4.PCT, orientation="h", marker_color=BLUE,
                           text=[f"{p:+.0%} · {int(a):,} → {int(b):,}" for p, a, b in zip(g4.PCT, g4.U0, g4.U1)],
                           textposition="outside", textfont=dict(color=INK2, size=11), cliponaxis=False,
                           hovertemplate="%{y}: %{x:+.0%}<extra></extra>"))
    style(fig, 60 + 30 * max(len(g4), 1), xt=f"Sales growth {y0}→{y1}", xfmt=".0%", legend=False)
    fig.update_xaxes(showgrid=True, gridcolor=GRID, range=[0, (g4.PCT.max() if len(g4) else 1) * 1.45])
    fig.update_yaxes(showgrid=False)
    new = show[(show.U0 == 0) & (show.U1 > 0)].nlargest(6, "U1")
    if len(g4):
        top = g4.iloc[-1]
        block(4, f"{short(top.ID)} is the fastest-growing established model ({fp(top.PCT, 0, sign=True)})",
              f"Top models by % growth in units, {y0}→{y1}; only models with ≥{min_vol:,} units and ≥10 months of "
              f"sales in {y0} and ≥{min_end:,} units in {y1} · {scope}", fig,
              f"{short(top.ID)} grew {fp(top.PCT,0)} ({fi(top.U0)} → {fi(top.U1)}). "
              f"{(elig.PCT > (tot[y1]/tot[y0]-1)).sum()} of {len(elig)} qualifying models beat the market's "
              f"{fp(tot[y1]/tot[y0]-1,0)}. Not ranked because they had no {y0} base: "
              f"{', '.join(f'{short(r.ID)} ({r.U1/1000:.1f}k)' for r in new.itertuples()) or 'none'}.",
              "Emerging nameplates (Mazda, VW's Virtus/Taos/Jetta, Chevrolet's Groove & Tornado Van, RAM 700) are "
              "the competitors whose momentum incumbents must answer in price, trim or financing.",
              "Percentage change in units between the two years for models with a meaningful base.",
              "Percentages from tiny bases mislead; the volume floors keep this list commercially relevant.",
              "High percentage growth flags momentum, not size — check Chart 6 for volume contribution.",
              "Which competing models to monitor and which of your own deserve more support.")
    else:
        st.info("No model meets the thresholds under the current filters.")

    # ---- V5 declines
    dd = show[show.U0 > 0].nsmallest(15, "ABS").sort_values("ABS", ascending=False)
    cause = np.where(dd.ESTADO.str.startswith("Replaced"), "Replaced by a successor nameplate",
                     np.where(dd.ESTADO.str.startswith("Stopped"), "Stopped selling / reporting", "Still on sale — lost demand"))
    fig = go.Figure()
    for lab, col in [("Still on sale — lost demand", ORANGE), ("Replaced by a successor nameplate", CONTEXT),
                     ("Stopped selling / reporting", INK2)]:
        mk = cause == lab
        if mk.any():
            sub = dd[mk]
            fig.add_trace(go.Bar(y=sub.NOMBRE, x=sub.ABS, orientation="h", name=lab, marker_color=col,
                                 text=[f"{int(a):,} → {int(b):,}" + (f" · {e}" if e.startswith("Replaced") else "")
                                       for a, b, e in zip(sub.U0, sub.U1, sub.ESTADO)],
                                 textposition="outside", textfont=dict(size=11, color=INK2), cliponaxis=False,
                                 hovertemplate="%{y}: %{x:,.0f} units<extra></extra>"))
    style(fig, 80 + 30 * max(len(dd), 1), xt=f"Change in units {y0}→{y1}", xfmt=",")
    fig.update_xaxes(showgrid=True, gridcolor=GRID, range=[(dd.ABS.min() if len(dd) else -1) * 1.55, 0])
    fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=dd.NOMBRE.tolist(), side="right")
    real = dd[cause == "Still on sale — lost demand"]
    block(5, f"Of the {len(dd)} largest declines, only {len(real)} are models still on sale that lost buyers",
          f"Largest absolute declines in units, {y0}→{y1}, coloured by what happened to the model · {scope}", fig,
          f"Still-on-sale models with the biggest drop: "
          f"{', '.join(f'{short(r.ID)} ({int(r.ABS):,})' for r in real.head(4).itertuples()) or 'none'}. "
          "Replaced nameplates (Vento→Virtus, Río→K3, Forte→K4) and exits (Beat, Figo, Prius-C) explain the rest. "
          "Turn on *Count replaced nameplates as one line* to see the lines' true trajectory "
          "(e.g. Río→K3 grew; Vento→Virtus shrank).",
          "A falling nameplate is a signal for review, not automatic discontinuation: check whether a successor "
          "absorbed its buyers before cutting investment.",
          "Units lost between the two years; orange bars are models still sold in the end year.",
          "Absolute losses show where the most customers moved away — the volume at stake.",
          "Real demand losses are concentrated in legacy small cars and older SUVs of incumbent brands.",
          "Which models need a competitive review (pricing, refresh, trim) and which declines are planned transitions.")

    # ---- V6 % vs absolute
    e6 = elig.copy()
    e6["lab"] = ""
    lab_ids = set(e6.nlargest(6, "ABS").ID) | set(e6.nlargest(4, "PCT").ID) | set(e6.nsmallest(3, "ABS").ID)
    e6.loc[e6.ID.isin(lab_ids), "lab"] = e6.NOMBRE
    fig = go.Figure(go.Scatter(
        x=e6.PCT, y=e6.ABS, mode="markers+text", text=e6.lab, textposition="top center",
        textfont=dict(size=10, color=INK2),
        marker=dict(size=np.sqrt(e6.U1.clip(lower=1)) / 6 + 6, color=BLUE, opacity=0.6, line=dict(color="white", width=1)),
        customdata=np.c_[e6.U0, e6.U1], hovertext=e6.NOMBRE,
        hovertemplate="%{hovertext}<br>Growth %{x:+.0%} · Δ %{y:+,.0f} units<br>%{customdata[0]:,.0f} → %{customdata[1]:,.0f}<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=AXIS, width=1)); fig.add_vline(x=0, line=dict(color=AXIS, width=1))
    style(fig, 480, xt=f"% growth {y0}→{y1}", yt="Change in units", xfmt=".0%", yfmt=",", legend=False)
    fig.update_xaxes(showgrid=True, gridcolor=GRID)
    if len(e6):
        top_abs = e6.nlargest(5, "ABS"); share5 = top_abs.ABS.sum() / e6[e6.ABS > 0].ABS.sum()
        block(6, "Percentage growth and volume contribution are different stories",
              f"Each dot is a model (size = {y1} units); x = % growth, y = units added or lost, {y0}→{y1} · same "
              f"volume floors as Chart 4 · {scope}", fig,
              f"The five biggest volume contributors ({', '.join(short(i) for i in top_abs.ID)}) added "
              f"{fi(top_abs.ABS.sum())} units — {fp(share5,0)} of all units added by growing qualifying models. "
              "The steepest % risers sit far right but low: they add momentum, not much volume.",
              "Volume leaders with moderate growth (Versa, Aveo, NP300) still move the market's total; small fast "
              "risers are early-warning signals of where buyers are heading.",
              "Each model's relative growth (x) against its absolute contribution (y).",
              "Prevents confusing a fast-growing niche model with a volume driver.",
              "Read top-right as 'big and fast', bottom-left as 'shrinking and losing volume'.",
              "Balancing volume defence (top, moderate x) vs. bets on emerging nameplates (right).")

    # ---- V7 multi-line
    default_ids = show.nlargest(5, "U1").ID.tolist()
    pick = st.multiselect("Models to track (max 8)", options=show.sort_values("U1", ascending=False).ID.tolist(),
                          default=default_ids, max_selections=8, format_func=short, key="v7")
    ay = d[d.ID.isin(pick)].groupby(["ID", "ANIO"]).U.sum().reset_index()
    fig = go.Figure()
    ends = []
    for i, mid in enumerate(pick):
        g = ay[ay.ID == mid]
        fig.add_trace(go.Scatter(x=g.ANIO, y=g.U, name=short(mid), mode="lines+markers",
                                 line=dict(color=SERIES[i], width=2), marker=dict(size=8, line=dict(color="white", width=2)),
                                 hovertemplate=f"{short(mid)} %{{x}}: %{{y:,.0f}}<extra></extra>"))
        if len(g):
            ends.append((g.ANIO.iloc[-1], g.U.iloc[-1], short(mid)[:22]))
    if ends:
        ymax7 = max(e[1] for e in ends)
        for (xe, _, lab), ye in zip(ends, spread([e[1] for e in ends], ymax7 * 0.05)):
            fig.add_annotation(x=xe, y=ye, text=lab, xanchor="left", xshift=8, showarrow=False,
                               font=dict(size=11, color=INK2))
    style(fig, 440, yt="Units sold per year", yfmt=",")
    fig.update_xaxes(dtick=1, range=[2020.8, 2025.9])
    if pick:
        pm = M.set_index("ID").loc[[p for p in pick if p in M.ID.values]]
        steady = pm[pm.UP_STEPS == pm.N_STEPS].index.tolist()
        block(7, "Sustained climbers versus one-off jumps",
              "Annual retail units for the selected models, 2021–2025 · pick up to 8 models above", fig,
              (f"Rose every single year: {', '.join(short(s) for s in steady)}. " if steady else "No selected model rose every year. ")
              + "Across the 15 largest volume gainers, no single month exceeds 6% of the model's five-year sales — "
                "growth is broad-based, not driven by one exceptional month (see Data & method).",
              "Sustained multi-year growth is a stronger investment signal than one strong year, which can be a "
              "launch or fleet effect.",
              "Year-by-year sales lines for the models you choose (defaults: current top 5).",
              "Separates trends from volatility before committing budget.",
              "In the full market, Versa, Aveo and NP300 end 2025 well above 2021, while March and Sentra end below their 2021 level.",
              "Confirming whether a model's growth is durable enough to justify capacity or marketing increases.")

    with st.expander(f"Table · Fastest-growing and declining models ({y0}→{y1})"):
        cols = {"NOMBRE": "Model", "SEGMENTO": "Segment", "U0": f"Units {y0}", "U1": f"Units {y1}",
                "ABS": "Δ units", "PCT": "Growth", "CAGR": "CAGR", "DSEG_PP": "Δ segment share (pp)", "ESTADO": "Status"}
        cc = {"Growth": st.column_config.NumberColumn(format="percent"), "CAGR": st.column_config.NumberColumn(format="percent"),
              "Δ segment share (pp)": st.column_config.NumberColumn(format="%.2f")}
        st.markdown("**Fastest growing (by %, volume floors applied)**")
        st.dataframe(elig.nlargest(20, "PCT")[list(cols)].rename(columns=cols), hide_index=True, width="stretch", column_config=cc)
        st.markdown("**Largest absolute declines (all models with base-year sales)**")
        st.dataframe(show[show.U0 > 0].nsmallest(20, "ABS")[list(cols)].rename(columns=cols), hide_index=True, width="stretch", column_config=cc)

# ============================================================================= CH3 COMPETITIVE
with tabs[3]:
    st.subheader("Chapter 3 — Competitive positioning inside segments")
    seg_opts = [s for s in SEG_ORDER if s in M.SEGMENTO.unique()]
    seg_pick = st.selectbox("Segment to inspect (Charts 8 and 10)", seg_opts,
                            index=seg_opts.index(segs[0]) if segs else 0)
    sm = M[M.SEGMENTO == seg_pick]
    sm_show = sm[sm.MARCA.isin(brands)] if brands else sm

    # ---- V8 segment share
    s8 = sm_show.nlargest(10, "U1").sort_values("SEG1")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=s8.NOMBRE, x=s8.SEG1, orientation="h", name=f"{y1} share", marker_color=BLUE,
                         text=[f"{v:.1%}" for v in s8.SEG1], textposition="outside", cliponaxis=False,
                         textfont=dict(size=11, color=INK2), hovertemplate=f"%{{y}} {y1}: %{{x:.1%}}<extra></extra>"))
    fig.add_trace(go.Scatter(y=s8.NOMBRE, x=s8.SEG0, mode="markers", name=f"{y0} share",
                             marker=dict(symbol="line-ns", size=18, line=dict(color=INK, width=2.5)),
                             hovertemplate=f"%{{y}} {y0}: %{{x:.1%}}<extra></extra>"))
    style(fig, 80 + 32 * max(len(s8), 1), xt=f"Share of {seg_pick} sales", xfmt=".0%")
    fig.update_xaxes(showgrid=True, gridcolor=GRID, range=[0, max(s8.SEG1.max(), s8.SEG0.max()) * 1.2 if len(s8) else 1])
    fig.update_yaxes(showgrid=False)
    seg_y = d[d.SEGMENTO == seg_pick].groupby(["ANIO", "ID"]).U.sum()
    top3 = {y: (seg_y[y].nlargest(3).sum() / seg_y[y].sum()) for y in seg_y.index.get_level_values(0).unique()}
    if len(s8):
        lead8 = sm.nlargest(1, "U1").iloc[0]
        block(8, f"In {seg_pick}, {short(lead8.ID)} holds {fp(lead8.SEG1,0)} of the segment — the top 3 hold {fp(top3[y1],0)}",
              f"Share of {seg_pick} retail units, top 10 models in {y1} (bars) and their {y0} share (black tick)", fig,
              f"Top-3 share of {seg_pick}: {fp(top3[y0])} in {y0} → {fp(top3[y1])} in {y1}. "
              "Among the large segments, compacts are the most concentrated (Versa ≈ 35%) and SUVs the least (no SUV above ~5%).",
              f"In concentrated segments a challenger must displace an entrenched leader; in fragmented ones (SUVs) "
              "share is won by many small steps — trims, pricing and dealer reach matter more than one hero product.",
              "Each leading model's slice of its segment in the end year, with the base-year slice as a tick.",
              "Market share inside the segment is the fairest yardstick of competitive strength.",
              "H2 holds for compacts, subcompacts and pickups, not for SUVs.",
              "Choosing segments to enter (fragmented = easier entry) and leaders to benchmark.")

    # ---- V8b concentration by segment (H2)
    cs = []
    for s in seg_opts:
        sy_ = d[d.SEGMENTO == s].groupby(["ANIO", "ID"]).U.sum()
        for y in (y0, y1):
            v = sy_[y]
            cs.append({"SEG": s, "ANIO": y, "TOP3": v.nlargest(3).sum() / v.sum()})
    cs = pd.DataFrame(cs).pivot(index="SEG", columns="ANIO", values="TOP3").sort_values(y1)
    fig = go.Figure()
    for s in cs.index:
        fig.add_shape(type="line", y0=s, y1=s, x0=cs.loc[s, y0], x1=cs.loc[s, y1], line=dict(color=LIGHT, width=3))
    fig.add_trace(go.Scatter(y=cs.index, x=cs[y0], mode="markers", name=str(y0),
                             marker=dict(size=11, color=CONTEXT, line=dict(color="white", width=2)),
                             hovertemplate=f"%{{y}} {y0}: %{{x:.1%}}<extra></extra>"))
    fig.add_trace(go.Scatter(y=cs.index, x=cs[y1], mode="markers", name=str(y1),
                             marker=dict(size=11, color=BLUE, line=dict(color="white", width=2)),
                             hovertemplate=f"%{{y}} {y1}: %{{x:.1%}}<extra></extra>"))
    for s_ in cs.index:
        fig.add_annotation(y=s_, x=max(cs.loc[s_, y0], cs.loc[s_, y1]), text=f"{cs.loc[s_, y1]:.0%}", xanchor="left",
                           xshift=10, showarrow=False, font=dict(size=11, color=INK2))
    style(fig, 330, xt="Share of segment sales held by its top-3 models", xfmt=".0%")
    fig.update_xaxes(showgrid=True, gridcolor=GRID, range=[0, 1.05]); fig.update_yaxes(showgrid=False)
    block("8b", "Concentration is a segment story: minivans, sports cars and compacts are concentrated, SUVs are wide open",
          f"Top-3 models' share of each segment's units, {y0} (gray) vs {y1} (blue) · all brands", fig,
          f"Most concentrated in {y1}: {cs.index[-1]} ({fp(cs[y1].iloc[-1],0)}); least: {cs.index[0]} "
          f"({fp(cs[y1].iloc[0],0)}). Market-wide, the top-10 models' share fell from 30.7% (2021) to 26.9% (2025).",
          "H2 is segment-dependent. Portfolio risk sits where one model carries the segment (compacts).",
          "How much of each segment its three best-selling models capture.",
          "Tests H2 directly and shows where entry barriers are highest.",
          "Concentration rose in subcompacts and fell in pickups and minivans.",
          "Segment entry and defence priorities.")

    # ---- V9 model vs segment quadrant
    q = show[show.ELEGIBLE & (show.U0 >= min_vol) & (show.U1 >= 2000)].copy()
    q["OUT"] = np.where(q.PCT > q.SEG_PCT, "Grew faster than its segment", "Grew slower than its segment")
    fig = go.Figure()
    lim = [min(q.PCT.min(), -0.2) if len(q) else -1, min(max(q.PCT.max() if len(q) else 1, 1), 3.2)]
    xr = [(q.SEG_PCT.min() if len(q) else 0) - 0.15, (q.SEG_PCT.max() if len(q) else 1) + 0.25]
    fig.add_shape(type="line", x0=xr[0], y0=xr[0], x1=xr[1], y1=xr[1], line=dict(color=MUTED, dash="dot", width=1))
    fig.add_annotation(x=xr[1], y=xr[1], text="model grew = segment grew", showarrow=False, xanchor="right",
                       yanchor="bottom", font=dict(size=10, color=MUTED))
    for lab, col in [("Grew faster than its segment", BLUE), ("Grew slower than its segment", ORANGE)]:
        g = q[q.OUT == lab]
        fig.add_trace(go.Scatter(x=g.SEG_PCT, y=g.PCT.clip(upper=lim[1]), mode="markers", name=lab,
                                 marker=dict(size=np.sqrt(g.U1) / 7 + 6, color=col, opacity=0.65, line=dict(color="white", width=1)),
                                 hovertext=g.NOMBRE, customdata=np.c_[g.SEGMENTO, g.DSEG_PP, g.U1],
                                 hovertemplate="%{hovertext} (%{customdata[0]})<br>Model %{y:+.0%} vs segment %{x:+.0%}"
                                               "<br>Segment share Δ %{customdata[1]:+.2f} pp · %{customdata[2]:,.0f} units<extra></extra>"))
    for s in q.SEGMENTO.unique():
        fig.add_annotation(x=q[q.SEGMENTO == s].SEG_PCT.iloc[0], y=lim[0], text=s, showarrow=False, yshift=-2,
                           textangle=-90, xanchor="center", yanchor="top", font=dict(size=10, color=INK2))
    big_lag = q[(q.OUT.str.contains("slower")) & (q.PCT > 0)].nlargest(4, "U1").sort_values("PCT")
    for k, r in enumerate(big_lag.itertuples()):
        fig.add_annotation(x=r.SEG_PCT, y=r.PCT, text=short(r.ID), showarrow=True, arrowcolor=AXIS, arrowwidth=1,
                           ax=70, ay=[40, 15, -15, -40][k], font=dict(size=10, color=INK2), xanchor="left")
    style(fig, 520, xt=f"Segment growth {y0}→{y1}", yt=f"Model growth {y0}→{y1}", xfmt=".0%", yfmt=".0%")
    fig.update_xaxes(showgrid=True, gridcolor=GRID, range=xr)
    n_out = (q.OUT.str.contains("faster")).sum()
    lag_growing = q[(q.PCT > 0) & (q.DSEG_PP < 0)]
    block(9, f"Only {n_out} of {len(q)} established models grew faster than their segment",
          f"Model % growth vs its segment's % growth, {y0}→{y1}. Models with ≥{min_vol:,} units in {y0} and ≥2,000 in {y1}; "
          f"growth capped at {lim[1]:.0%} for readability · {scope}", fig,
          f"{len(lag_growing)} models sold more units yet lost segment share — e.g. "
          f"{', '.join(f'{short(r.ID)} ({r.PCT:+.0%} vs segment {r.SEG_PCT:+.0%})' for r in lag_growing.nlargest(3,'U0').itertuples())}. "
          "Each vertical column is one segment.",
          "Rising unit sales can hide a weakening competitive position. Judge models against their segment, not against "
          "last year — H3 is supported.",
          "Dots above the diagonal outperformed their segment; below it, they fell behind even if they grew.",
          "Separates genuine competitive gains from riding a rising segment.",
          "Most established SUVs grew, but slower than the booming SUV segment, which absorbed many new entrants.",
          "Where to defend share (below the line) vs where momentum can be amplified (above it).")

    # ---- V10 slope chart
    s10 = sm_show.assign(MX=np.maximum(sm_show.SEG0, sm_show.SEG1)).nlargest(8, "MX")
    fig = go.Figure()
    ymax10 = s10.MX.max() if len(s10) else 1
    s10 = s10.assign(L1=spread(s10.SEG1.values, ymax10 * 0.045) if len(s10) else [],
                     L0=spread(s10.SEG0.values, ymax10 * 0.045) if len(s10) else [])
    for r in s10.itertuples():
        col = BLUE if r.DSEG_PP > 0 else ORANGE
        fig.add_trace(go.Scatter(x=[0, 1], y=[r.SEG0, r.SEG1], mode="lines+markers", showlegend=False,
                                 line=dict(color=col, width=2), marker=dict(size=8, color=col, line=dict(color="white", width=2)),
                                 hovertemplate=f"{short(r.ID)}: %{{y:.1%}}<extra></extra>"))
        fig.add_annotation(x=1, y=r.L1, text=f"{short(r.ID)} {r.SEG1:.1%} ({r.DSEG_PP:+.1f} pp)", xanchor="left",
                           xshift=10, showarrow=False, font=dict(size=11, color=INK2))
        fig.add_annotation(x=0, y=r.L0, text=f"{r.SEG0:.1%}", xanchor="right", xshift=-10, showarrow=False,
                           font=dict(size=11, color=INK2))
    style(fig, 460, yt=f"Share of {seg_pick} sales", yfmt=".1%", legend=False)
    fig.update_xaxes(tickvals=[0, 1], ticktext=[str(y0), str(y1)], range=[-0.15, 1.05])
    fig.update_layout(margin=dict(l=50, r=290, t=16, b=8))
    if len(s10) >= 2:
        w_ = s10.nlargest(1, "DSEG_PP").iloc[0]; l_ = s10.nsmallest(1, "DSEG_PP").iloc[0]
        block(10, f"In {seg_pick}, {short(w_.ID)} gained the most position; {short(l_.ID)} lost the most",
              f"Segment share of the 8 largest {seg_pick} models, {y0} vs {y1} (blue = gained, orange = lost)", fig,
              f"{short(w_.ID)}: {fp(w_.SEG0)} → {fp(w_.SEG1)} ({w_.DSEG_PP:+.1f} pp). {short(l_.ID)}: "
              f"{fp(l_.SEG0)} → {fp(l_.SEG1)} ({l_.DSEG_PP:+.1f} pp). New entrants start at 0% in {y0}.",
              "Share shifts reveal who is taking whose customers — the basis for competitive response plans.",
              "Start-to-end movement of segment share for the segment's largest models.",
              "Makes winners and losers within one competitive arena visible at a glance.",
              "Share loss for incumbents often coincides with new nameplates entering the segment.",
              "Which rival's gains to respond to and which own model needs a repositioning.")
    else:
        st.info("Chart 10 needs at least two models in the selected segment and brands.")

# ============================================================================= CH4 BRAND
with tabs[4]:
    st.subheader("Chapter 4 — How dependent are brands on a few models?")
    bc1 = A.brand_concentration(d, y1); bc0 = A.brand_concentration(d, y0)
    bmin = st.slider("Show brands with at least this many units in the end year", 1000, 50000, 15000, 1000)
    sel = bc1[bc1.TOTAL >= bmin]
    if brands:
        sel = bc1[bc1.MARCA.isin(brands)]
    sel = sel.sort_values("TOP3")

    # ---- V11 stacked portfolio
    rows = []
    for b in sel.MARCA:
        g = d[(d.ANIO == y1) & (d.MARCA == b)].groupby("ID").U.sum().sort_values(ascending=False)
        t = g.sum()
        for i in range(3):
            if i < len(g):
                rows.append((b, f"#{i+1} model", g.iloc[i] / t, g.index[i].split(" | ")[-1]))
        rows.append((b, "All other models", g.iloc[3:].sum() / t, f"{max(len(g)-3,0)} models"))
    pr = pd.DataFrame(rows, columns=["MARCA", "R", "SH", "LAB"])
    fig = go.Figure()
    for r_, col in [("#1 model", "#184f95"), ("#2 model", BLUE), ("#3 model", "#86b6ef"), ("All other models", LIGHT)]:
        g = pr[pr.R == r_]
        fig.add_trace(go.Bar(y=g.MARCA, x=g.SH, orientation="h", name=r_, marker_color=col,
                             marker_line=dict(color="white", width=2),
                             text=[l if s >= 0.12 else "" for l, s in zip(g.LAB, g.SH)], textposition="inside",
                             insidetextanchor="middle", textfont=dict(size=10, color="white" if r_ in ("#1 model", "#2 model") else INK),
                             customdata=g.LAB, hovertemplate="%{y} · %{customdata}: %{x:.1%} of brand sales<extra></extra>"))
    style(fig, 80 + 30 * max(len(sel), 1), xt=f"Share of the brand's {y1} units", xfmt=".0%")
    fig.update_layout(barmode="stack", bargap=0.25, barcornerradius=0)
    fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=sel.MARCA.tolist())
    if len(sel):
        hi = sel.nlargest(1, "TOP1").iloc[0]
        block(11, f"For {hi.MARCA}, one model ({hi.LIDER}) is {fp(hi.TOP1,0)} of the brand",
              f"Contribution of each brand's three best-selling models to its {y1} units (brands ≥{bmin:,} units)", fig,
              f"Brands where the #1 model alone exceeds 40% of sales: "
              f"{', '.join(f'{r.MARCA} ({r.LIDER}, {r.TOP1:.0%})' for r in sel[sel.TOP1 > 0.4].itertuples()) or 'none'}.",
              "A brand whose leader carries 40–55% of volume is one refresh cycle, recall or tariff away from a large "
              "volume shock. Broad portfolios (Toyota, VW, GM) absorb single-model setbacks.",
              "How each brand's sales split between its top three models and the rest of its line-up.",
              "Portfolio dependence is a risk measure that market share alone hides.",
              "Many challenger brands live on one or two nameplates.",
              "Whether to broaden the line-up or protect the hero model at all costs.")

    # ---- V12 top-3 ranking
    m12 = sel.merge(bc0[["MARCA", "TOP3"]].rename(columns={"TOP3": "TOP3_0"}), on="MARCA", how="left").sort_values("TOP3")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=m12.MARCA, x=m12.TOP3, orientation="h", name=f"{y1}",
                         marker_color=[ORANGE if v >= 0.75 else BLUE for v in m12.TOP3],
                         text=[f"{v:.0%}" for v in m12.TOP3], textposition="outside", cliponaxis=False,
                         textfont=dict(size=11, color=INK2), customdata=m12.N_MODELOS,
                         hovertemplate=f"%{{y}} {y1}: top-3 = %{{x:.1%}} of sales · %{{customdata}} models sold<extra></extra>"))
    fig.add_trace(go.Scatter(y=m12.MARCA, x=m12.TOP3_0, mode="markers", name=f"{y0}",
                             marker=dict(symbol="line-ns", size=16, line=dict(color=INK, width=2.5)),
                             hovertemplate=f"%{{y}} {y0}: %{{x:.1%}}<extra></extra>"))
    fig.add_vline(x=0.75, line=dict(color=MUTED, dash="dot", width=1))
    fig.add_annotation(x=0.75, y=1, yref="paper", text="75% = high dependence", showarrow=False, xanchor="left",
                       xshift=4, yanchor="bottom", font=dict(size=10, color=MUTED))
    style(fig, 80 + 30 * max(len(m12), 1), xt="Share of brand sales from its top-3 models", xfmt=".0%")
    fig.update_xaxes(showgrid=True, gridcolor=GRID, range=[0, 1.1]); fig.update_yaxes(showgrid=False)
    hd = m12[m12.TOP3 >= 0.75]
    block(12, f"{len(hd)} brand(s) earn ≥75% of sales from three models",
          f"Top-3 model concentration by brand, {y1} (bar; orange ≥ 75%) and {y0} (black tick)", fig,
          f"High dependence: {', '.join(f'{r.MARCA} {r.TOP3:.0%}' for r in hd.sort_values('TOP3', ascending=False).itertuples()) or 'none'}. "
          f"Most diversified: {', '.join(m12.nsmallest(3,'TOP3').MARCA)}. MG went from 98% to 73% by widening its range "
          "(4 → 18 models, 2021→2025).",
          "Concentrated brands should treat their top nameplate like critical infrastructure (supply, refresh timing, "
          "pricing). Diversified brands should prune: long tails dilute marketing spend.",
          "The share of each brand's sales produced by its three best-selling models, now and in the base year.",
          "Turns 'portfolio concentration' into one comparable number per brand.",
          "Concentration ≠ weakness: Mitsubishi and Hyundai are concentrated but growing; the risk is fragility.",
          "Portfolio-breadth strategy and risk monitoring.")
    with st.expander("Table · Brand market share and portfolio metrics"):
        bt = bc1.merge(bc0[["MARCA", "TOTAL", "TOP3"]], on="MARCA", how="outer", suffixes=("", "_0"))
        num = bt.select_dtypes("number").columns
        bt[num] = bt[num].fillna(0); bt["LIDER"] = bt.LIDER.fillna("—")
        bt["SH1"] = bt.TOTAL / tot[y1]; bt["SH0"] = bt.TOTAL_0 / tot[y0]
        bt = bt.sort_values("TOTAL", ascending=False)
        st.dataframe(bt[["MARCA", "TOTAL_0", "TOTAL", "SH0", "SH1", "N_MODELOS", "TOP3_0", "TOP3", "LIDER"]].rename(columns={
            "MARCA": "Brand", "TOTAL_0": f"Units {y0}", "TOTAL": f"Units {y1}", "SH0": f"Market share {y0}",
            "SH1": f"Market share {y1}", "N_MODELOS": f"Models sold {y1}", "TOP3_0": f"Top-3 share {y0}",
            "TOP3": f"Top-3 share {y1}", "LIDER": f"Leading model {y1}"}), hide_index=True, width="stretch",
            column_config={c: st.column_config.NumberColumn(format="percent") for c in
                           [f"Market share {y0}", f"Market share {y1}", f"Top-3 share {y0}", f"Top-3 share {y1}"]})
        st.caption("Brand market share = brand units / all units in the year. Top-3 share = units of the brand's 3 best "
                   "sellers / brand units. Brand = MARCA as reported (Chrysler includes Jeep, Dodge and RAM).")
    note("Chirey, Omoda and JETOUR stopped reporting after March 2025, so their 2025 portfolios are incomplete; "
         "BYD is absent. Brand rankings among Chinese entrants are therefore not reliable for 2025.")

# ============================================================================= CH5 OPPORTUNITIES
with tabs[5]:
    st.subheader("Chapter 5 — Opportunities and competitive risks")
    with st.expander("How the strategic classes are defined", expanded=False):
        st.markdown(
            f"Only models with ≥10 months of sales in {y0} are classified (others: *insufficient history*). "
            f"Market CAGR {y0}→{y1} = **{fp(mkt_cagr)}**; high volume = ≥{high_vol:,} units in {y1}.\n\n"
            "- **A · Prioritize** — high volume, CAGR above market, segment share up, and growth in at least half of the years.\n"
            "- **B · Protect** — high volume and not shrinking (CAGR ≥ 0), but not meeting all A criteria.\n"
            "- **C · Investigate** — 2,000 units up to the high-volume line, CAGR above market and segment share up.\n"
            "- **D · Review** — ≥2,000 units in the base year, negative CAGR, segment share down and declines in at least half of the years. "
            "Replaced nameplates are excluded (they are transitions).\n- Everything else: *Monitor* / *Marginal volume*.")
    cs_ = C.copy()
    if segs: cs_ = cs_[cs_.SEGMENTO.isin(segs)]
    if brands: cs_ = cs_[cs_.MARCA.isin(brands)]
    bub = cs_[cs_.CLASE.isin(CLASS_STYLE) | (cs_.CLASE == "Monitor")]
    fig = go.Figure()
    g = bub[bub.CLASE == "Monitor"]
    fig.add_trace(go.Scatter(x=g.CAGR, y=g.DSEG_PP, mode="markers", name="Monitor", hovertext=g.NOMBRE,
                             marker=dict(size=np.sqrt(g.U1) / 6 + 5, color=LIGHT, line=dict(color="white", width=1)),
                             hovertemplate="%{hovertext}: CAGR %{x:+.1%}, Δ segment share %{y:+.2f} pp<extra></extra>"))
    for cl, (col, sym) in CLASS_STYLE.items():
        g = bub[bub.CLASE == cl]
        fig.add_trace(go.Scatter(x=g.CAGR, y=g.DSEG_PP, mode="markers", name=cl, hovertext=g.NOMBRE,
                                 marker=dict(size=np.sqrt(g.U1) / 6 + 6, color=col, symbol=sym, opacity=0.85,
                                             line=dict(color="white", width=1.5)),
                                 customdata=np.c_[g.U1, g.SEGMENTO],
                                 hovertemplate="%{hovertext} (%{customdata[1]})<br>CAGR %{x:+.1%} · Δ segment share %{y:+.2f} pp"
                                               "<br>%{customdata[0]:,.0f} units<extra>" + cl + "</extra>"))
    lab13 = pd.concat([bub[bub.CLASE == c_].nlargest(2, "U1") for c_ in CLASS_STYLE])
    for k, r in enumerate(lab13.itertuples()):
        fig.add_annotation(x=r.CAGR, y=r.DSEG_PP, text=short(r.ID), showarrow=True, arrowcolor=AXIS, arrowwidth=1,
                           ax=[55, -55][k % 2], ay=[-28, 28][(k // 2) % 2], font=dict(size=10, color=INK2))
    fig.add_vline(x=mkt_cagr, line=dict(color=MUTED, dash="dot", width=1))
    fig.add_annotation(x=mkt_cagr, y=0, yref="paper", text=f"market CAGR {mkt_cagr:.1%}", showarrow=False, xanchor="left",
                       xshift=4, yanchor="bottom", font=dict(size=10, color=MUTED))
    fig.add_hline(y=0, line=dict(color=AXIS, width=1))
    style(fig, 540, xt=f"Sales CAGR {y0}→{y1}", yt="Change in segment share (pp)", xfmt=".0%", yfmt="+.1f")
    fig.update_xaxes(showgrid=True, gridcolor=GRID, range=[max(bub.CAGR.min() - 0.05, -0.6) if len(bub) else -0.5,
                                                          min(bub.CAGR.max() + 0.05, 1.0) if len(bub) else 1])
    fig.update_yaxes(range=[max(bub.DSEG_PP.min() - 1, -12) if len(bub) else -5, min(bub.DSEG_PP.max() + 1, 12) if len(bub) else 5])
    counts = cs_.CLASE.value_counts()
    block(13, "The strategic model portfolio: who to push, protect, test and review",
          f"Each model: CAGR {y0}→{y1} (x), change in segment share (y), size = {y1} units; colour/shape = strategic class · "
          f"axes clipped at ±12 pp for readability · {scope}", fig,
          f"{counts.get('A · Prioritize',0)} models to prioritize, {counts.get('B · Protect',0)} to protect, "
          f"{counts.get('C · Investigate',0)} to investigate, {counts.get('D · Review',0)} to review. In the full market "
          "2021→2025, the top-right holds the winners (Aveo, CX-30, Virtus, Mazda 2), while large models in the lower "
          "half (NP300, Hilux, Seltos) are growing but ceding share.",
          "One view to triage a portfolio: invest behind A, defend B, run controlled tests on C, and open a "
          "competitive review (not automatic discontinuation) for D.",
          "Each model positioned by its growth and competitive momentum; bubble size is current volume.",
          "Combines volume, growth and positioning so decisions are not made on one metric.",
          "The upper-right quadrant is dominated by Mazda, VW and GM nameplates.",
          "Budget, marketing and product-refresh allocation across the model line-up.")
    st.markdown("##### Table · Strategic portfolio classification")
    cls_pick = st.multiselect("Classes", list(CLASS_STYLE) + ["Monitor", "Replaced (see successor)"],
                              default=list(CLASS_STYLE), key="clspick")
    ct = cs_[cs_.CLASE.isin(cls_pick)].sort_values(["CLASE", "U1"], ascending=[True, False])
    st.dataframe(pd.DataFrame({
        "Class": ct.CLASE, "Model": ct.NOMBRE, "Segment": ct.SEGMENTO, f"Units {y1}": ct.U1.astype(int),
        "CAGR": ct.CAGR, "Δ seg. share (pp)": ct.DSEG_PP.round(2), "Years up": ct.UP_STEPS.astype(int).astype(str) + f"/{y1-y0}",
        "Monthly CV": ct.CV.round(2), "Share of brand": ct.BRAND_SH1}), hide_index=True, width="stretch",
        column_config={"CAGR": st.column_config.NumberColumn(format="percent"),
                       "Share of brand": st.column_config.NumberColumn(format="percent"),
                       f"Units {y1}": st.column_config.NumberColumn(format="localized")})
    st.caption("Monthly CV = standard deviation / mean of the model's monthly units in the end year (lower = steadier "
               "demand). Share of brand = model units / brand units in the end year.")

    # ---- V14 seasonality
    hm_mode = st.radio("Heatmap view", ["Seasonal profile of top models", "One model, month by month"], horizontal=True)
    MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    if hm_mode.startswith("Seasonal"):
        ids14 = show.nlargest(15, "U1").ID.tolist()
        si = A.seasonality_index(d, ids14, 2021, 2025)
        mk = d.groupby(["ANIO", "MES"]).U.sum().reset_index()
        mk["IDX"] = mk.U / mk.groupby("ANIO").U.transform("mean")
        mrow = mk.groupby("MES").IDX.mean().rename("◆ Whole market")
        si = pd.concat([mrow.to_frame().T, si.loc[[i for i in ids14 if i in si.index]]])
        si.index = [short(i) for i in si.index]
        z = si.values
        fig = go.Figure(go.Heatmap(z=z, x=MONTHS, y=si.index, zmid=1.0, zmin=0.6, zmax=1.4,
                                   colorscale=[[0, ORANGE], [0.5, "#f4f3f0"], [1, "#184f95"]],
                                   text=np.round(z, 2), texttemplate="%{text:.2f}", textfont=dict(size=10),
                                   xgap=2, ygap=2, colorbar=dict(title="Index", thickness=10),
                                   hovertemplate="%{y} · %{x}: %{z:.2f}× an average month<extra></extra>"))
        style(fig, 90 + 28 * len(si), legend=False)
        fig.update_yaxes(autorange="reversed", showgrid=False); fig.update_xaxes(side="top")
        mrow_v = mrow.values
        block(14, "December is the market's biggest month; January, February and April are the weakest",
              "Seasonal index = month's units ÷ that year's average month, averaged over 2021–2025 (years with sales in all 12 months). "
              "1.00 = an average month; blue = above, orange = below", fig,
              f"Market: December {mrow_v[11]:.2f}×, November {mrow_v[10]:.2f}×, March {mrow_v[2]:.2f}×; January {mrow_v[0]:.2f}×, "
              f"April {mrow_v[3]:.2f}×. Models with the flattest profile (lowest monthly CV) include Versa, Kicks and the K3 Sedán; "
              "some models show their own peaks (fleet deliveries, launch months).",
              "Plan inventory, incentives and campaigns around the Nov–Dec peak and support Q1/April, when demand is "
              "weakest and a share gain is cheapest.",
              "For each leading model, how much each calendar month sells relative to its average month.",
              "Commercial calendars should follow real demand rhythm, model by model.",
              "The year-end peak is shared by almost every model; mid-year profiles differ.",
              "Monthly allocation of stock, incentives and advertising.")
    else:
        one = st.selectbox("Model", show.sort_values("U1", ascending=False).ID.tolist(), format_func=short, key="hm1")
        h = d[d.ID == one].groupby(["ANIO", "MES"]).U.sum().unstack().reindex(columns=range(1, 13))
        fig = go.Figure(go.Heatmap(z=h.values, x=MONTHS, y=[str(y) for y in h.index],
                                   colorscale=[[0, "#eef4fc"], [1, "#104281"]], xgap=2, ygap=2,
                                   text=h.values, texttemplate="%{text:,.0f}", textfont=dict(size=10),
                                   colorbar=dict(title="Units", thickness=10),
                                   hovertemplate="%{y} %{x}: %{z:,.0f} units<extra></extra>"))
        style(fig, 300, legend=False); fig.update_yaxes(autorange="reversed"); fig.update_xaxes(side="top")
        best = h.stack().idxmax()
        block(14, f"{short(one)}: monthly sales across five years",
              "Retail units per month (darker = more units); blank = no sales reported", fig,
              f"Best month: {MONTHS[best[1]-1]} {best[0]} ({fi(h.stack().max())} units).",
              "Reveals model-specific rhythms (launches, fleet deals, supply gaps) that the annual totals hide.",
              "Units sold each month of each year for the selected model.",
              "Lets commercial teams check whether a model follows the market calendar.",
              "Look for repeated columns (seasonality) vs isolated cells (one-off events).",
              "Model-specific monthly planning.")

# ============================================================================= RECOMMENDATIONS
with tabs[6]:
    st.subheader("What the evidence says — hypotheses")
    st.dataframe(pd.DataFrame({
        "Hypothesis": ["H1 · Leadership changes over time", "H2 · Sales are concentrated in a few models",
                       "H3 · Models don't follow their segment"],
        "Verdict": ["Partly supported", "Supported only in some segments", "Supported"],
        "Evidence (full market, 2021 vs 2025)": [
            "5 of the 2021 top 10 stayed (Versa, Aveo, NP300, March, Sentra); 5 were displaced — 3 of them by nameplate replacements.",
            "Market-wide concentration fell (top-10 share 30.7% → 26.9%; models sold 399 → 520). Top-3 share: compacts ~52%, "
            "subcompacts 42%, pickups 37%, SUVs 13%.",
            "Only 30 of 83 established models (≥1,000 units in 2021, ≥2,000 in 2025) beat their segment; NP300 grew 22% while pickups grew 65%."]}),
        hide_index=True, width="stretch")

    st.subheader("Five evidence-based recommendations")
    recs = [
        ("1 · Put SUV and small-car momentum behind the 'Prioritize' models",
         "Aveo, CX-30, Virtus, Mazda 2 Sedán, Creta, Taos, Nuevo Jetta, RAM 700 and MG5 combine ≥10k units, above-market CAGR "
         "and rising segment share (Chart 13).",
         "These nameplates are taking share now; supply and marketing constraints are the main limit to further gains.",
         "Capacity/allocation requests, marketing budget weighting, trim and financing offers.",
         "Classification uses retail units only — no margins, prices or inventory. CAGR depends on the 2021 base, which was chip-constrained."),
        ("2 · Defend the volume leaders that are growing but losing share",
         "NP300 (+22% units, −7.8 pp pickup share), Hilux (−2.9 pp), Seltos (−1.8 pp), RAV4 (−1.1 pp) — 'Protect' class (Charts 9, 10).",
         "They are still among the biggest profit pools by volume; share erosion inside booming segments is an early warning.",
         "Mid-cycle refresh timing, price positioning versus new entrants (S10, RAM 700/1200, Magnite).",
         "Share loss may partly reflect supply limits, which the registry cannot show."),
        ("3 · Open competitive reviews — not automatic exits — for the 'Review' models",
         "March (−10% units, −2.7 pp), Sentra (−2.6 pp), Tracker (−39% units), SPORTAGE (−39%), Polo (−34%) and CR-V lost both units and segment share, with declines in at least half of the years.",
         "Persistent declines in growing segments signal a product, price or positioning gap.",
         "Root-cause review (pricing, generation age, competitor launches), refresh or successor planning.",
         "A decline can reflect a planned run-out before a new generation or a sourcing change not visible in RAIAVL."),
        ("4 · Concentrated brands should de-risk their hero model",
         "Great Wall, Mitsubishi, Hyundai, Geely and SEAT get ≥75% of sales from three models; for Renault (Kwid 55%) and Geely "
         "(Emgrand 54%) one model is half the brand (Charts 11, 12).",
         "A single recall, tariff change (Jan-2026 on non-FTA imports) or supply disruption would hit most of their volume.",
         "Line-up breadth, multi-sourcing of the hero model, launch sequencing.",
         "Concentration is measured in units; profitability concentration may differ."),
        ("5 · Use fragmented segments for entry and the seasonal calendar for timing",
         "SUVs are the largest (39%) and least concentrated segment (top-3 share 13%); December runs ~23% above an average month "
         "and Jan/Feb/Apr ~9% below (Charts 8b, 14).",
         "Share is easier to win where no model dominates; incentives buy more share when the market is slow.",
         "Segment-entry choices for new nameplates; monthly incentive and stock planning.",
         "Seasonality is averaged over five years that include supply shocks; non-reporting brands (BYD) compete in the same SUV space."),
    ]
    for t_, ev, rel, dec, lim in recs:
        with st.container(border=True):
            st.markdown(f"**{t_}**")
            st.markdown(f"- **Evidence:** {ev}\n- **Why it matters:** {rel}\n- **Decision it informs:** {dec}\n- **Limitations:** {lim}")

    st.subheader("Answer to the central question")
    story("Between 2021 and 2025, demand in Mexico shifted towards SUVs and a set of mid-priced nameplates — Chevrolet Aveo, "
          "Mazda CX-30 and Mazda 2, VW Virtus/Taos/Jetta, KIA K3, Hyundai Creta, RAM 700 — while the historical leaders "
          "(Versa, NP300) kept their volume but not always their position. Half of the top 10 changed, the market became "
          "<b>less</b> concentrated, and most established models grew more slowly than their own segments. "
          "<b>For automakers, the lesson is that growing is no longer the same as winning:</b> each model must be judged by its "
          "segment share, its sustained growth and its weight in the brand. Companies should prioritize the share-gaining "
          "nameplates, defend leaders that are quietly losing share, review — not abandon — declining models, and reduce "
          "dependence on single hero products in a market where new (often Chinese) brands keep arriving.")
    st.subheader("Limitations of the data")
    st.markdown(
        "- **Non-reporting brands:** BYD and other non-AMIA importers never appear; Chirey/Omoda/JETOUR stop after Mar-2025. "
        "Market totals and Chinese-brand shares are understated in 2025.\n"
        "- **Panel changes:** GAC (back-filled to Jan-2024), Geely, Foton, Changan and Great Wall enter mid-period; part of 2024–25 "
        "growth is new reporters.\n"
        "- **Sales ≠ preference:** retail units reflect supply, prices, financing and fleet deals, not consumer preference alone. "
        "2021–22 sales were constrained by the chip shortage.\n"
        "- **What the registry cannot see:** prices and margins, inventory, trim mix, the country of origin of imports, plant-level "
        "output, and sales by state.\n"
        "- **Naming:** INEGI reports some body styles separately (e.g. GM Silverado by cab type) and renames nameplates; "
        "lineage was only joined where the replacement is visible in the data.\n"
        "- **Correlation, not causation:** none of the patterns here prove why buyers moved.")

# ============================================================================= DATA & METHOD
with tabs[7]:
    st.subheader("Dataset and cleaning methodology")
    st.markdown(
        "**Source.** INEGI, *Registro Administrativo de la Industria Automotriz de Vehículos Ligeros (RAIAVL)* — "
        "*Venta de vehículos ligeros*, monthly, 2005–2026 open-data release (revised figures up to Oct-2026, published "
        "9-Nov-2026). Five yearly CSVs (2021–2025) were joined in code (`scripts/01_clean_data.py`); 2026 is excluded "
        "because it is incomplete.\n\n"
        "**Measure.** `UNI_VEH` = units sold to the public (domestic + imported). The dictionary's *PRODUCTO* label says "
        "'Producción', but every record's `PROD_EST` reads *Venta de vehículos*, confirming these are sales.")
    st.markdown("| Check | Result | Decision / effect |\n|---|---|---|\n"
                "| Rows / months | 30,548 rows; 12 months in each year | — |\n"
                "| Missing values, exact duplicates | 0 / 0 | — |\n"
                "| Subtotals or totals | none | no double counting risk |\n"
                "| `ESTATUS` | one status per record (Definitivas 2021–23, Revisadas 2023–25), no preliminary | no version selection needed |\n"
                "| Negative `UNI_VEH` | 6 rows, −55 units | kept as net adjustments (<0.001%) |\n"
                "| Zero rows | 8,057 placeholder rows | kept; excluded when counting active models |\n"
                "| Duplicate keys | 88 rows of GM *Silverado Cabina Regular*; one of each pair is always 0 | summed, no double count |\n"
                "| Name variants | 760 → 735 brand-models | trailing `-`/`*` = second-origin row of the same model; merged |\n"
                "| Segment changes | Audi Q3 (3 months of 2021 as *De Lujo*) | latest segment applied to all months |\n"
                "| `No Especificado` | not present in 2021–2025 | — |\n"
                "| `ID_PAIS_ORIGEN` | defined as export destination in the dictionary | not used |\n"
                "| Nameplate replacements | KIA Río→K3, Forte→K4, VW Vento→Virtus | names kept; optional lineage toggle |")
    st.markdown("**Reconciliation with INEGI published totals**")
    rec = pd.DataFrame({"Year": [2021, 2022, 2023, 2024, 2025],
                        "Dataset units": prepared("Todos", False).groupby("ANIO").U.sum().astype(int).tolist(),
                        "Published (INEGI bulletin)": ["—", "—", "1,363,714", "1,504,322", "1,524,638 (prelim.)"],
                        "Difference explained by": ["—", "—", "exact match", "GAC back-fill (+3,883)", "GAC (+7,813) and revisions"]})
    st.dataframe(rec, hide_index=True, width="stretch")
    st.markdown("**Pre-2021 context (justified exception).** Annual totals only, to place 2021–2025 against the pandemic:")
    st.dataframe(ctx.rename(columns={"ANIO": "Year", "UNI_VEH": "Units"}), hide_index=True)
    st.markdown("**Metric definitions**")
    st.markdown(
        "- *Market share* = model units ÷ all units in the year (all brands, chosen origin).\n"
        "- *Segment share* = model units ÷ all units of its segment in the year; *Δ segment share* in percentage points.\n"
        "- *Growth* = units end ÷ units base − 1; *CAGR* = (end ÷ base)^(1/years) − 1 — only for models with ≥10 months of sales in the base year.\n"
        "- *Brand share*, *Top-3 concentration* = brand's 3 best sellers ÷ brand units; *HHI* available in the brand table code.\n"
        "- *Consistency* = coefficient of variation of monthly units in the end year; *Years up* = number of YoY increases.\n"
        "- *Seasonal index* = month's units ÷ that year's average month.\n"
        "- Filters on brand/segment never change denominators.")
    st.markdown("**Is growth driven by one exceptional month?** Largest single month as % of the five-year total, top volume gainers:")
    gains = metrics("Todos", False, 2021, 2025).nlargest(15, "ABS")[["NOMBRE", "ABS", "PEAK_SHARE"]]
    st.dataframe(gains.rename(columns={"NOMBRE": "Model", "ABS": "Units added 2021→2025", "PEAK_SHARE": "Peak month / 5-yr total"}),
                 hide_index=True, column_config={"Peak month / 5-yr total": st.column_config.NumberColumn(format="percent")})
    st.caption("An even spread would be 1.7% per month (1/60). Values of 2.6–5.8% mean no single month drives the result.")
    st.download_button("Download the cleaned model-month table (CSV)", d.to_csv(index=False).encode("utf-8"),
                       "ventas_modelo_mes_2021_2025.csv", "text/csv")
