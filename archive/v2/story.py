"""The story: one idea, one chart, one 'so what' per step."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analysis as A

INK, INK2, GRID, AXIS = "#0b0b0b", "#52514e", "#ebeae6", "#c9c7c1"
BLUE, ORANGE, GRAY = "#2a78d6", "#eb6834", "#b9b7b0"
SEG = {"SUV's": "SUVs", "Subcompactos": "Subcompact", "Compactos": "Compact", "Pick Ups": "Pickups",
       "Minivans": "Minivans", "De Lujo": "Luxury", "Deportivos": "Sports"}
STEPS = ["Market", "Top 10", "The twist", "Example", "The cause", "Decisions", "Your brand"]
WIN, TRAP, LOSE = "Sold more, gained share", "Sold more, lost share", "Sold less, lost share"
COLOR = {WIN: BLUE, TRAP: ORANGE, LOSE: GRAY}

st.markdown("""<style>
.block-container{max-width:1050px;padding-top:3.5rem}
.head{font-size:2rem;font-weight:700;line-height:1.2;margin:.6rem 0 .2rem}
.sub{color:#52514e;margin-bottom:.4rem}
.so{border-left:4px solid #2a78d6;background:#f3f7fd;padding:.7rem 1rem;border-radius:4px;font-size:1.08rem}
</style>""", unsafe_allow_html=True)


@st.cache_data
def data():
    mm, cat, _ = A.load()
    mm["SEGMENTO"] = mm.SEGMENTO.map(SEG).fillna(mm.SEGMENTO)
    # replaced nameplates count as one line (Río→K3, Forte→K4, Vento→Virtus)
    d = A.prepare(mm, lineage=True)
    ctx = pd.read_csv(A.DATA / "context_monthly_2015_2026.csv", parse_dates=["FECHA"])
    return mm, cat, d, ctx


@st.cache_data
def metrics(y0, y1):
    _, cat, d, _ = data()
    m = A.model_metrics(d, y0, y1, cat)
    m["GROUP"] = np.select([(m.ABS > 0) & (m.DSEG_PP > 0), (m.ABS > 0) & (m.DSEG_PP <= 0), m.DSEG_PP <= 0],
                           [WIN, TRAP, LOSE], "Sold less, gained share")
    return m


mm, cat, d, ctx = data()
M = metrics(2021, 2025)
big = M[M.U0 >= 10000]


def style(fig, h=430, legend=False):
    fig.update_layout(height=h, paper_bgcolor="white", plot_bgcolor="white", showlegend=legend,
                      font=dict(family="Inter, Helvetica, Arial", size=14, color=INK),
                      margin=dict(l=8, r=24, t=16, b=8), barcornerradius=4, bargap=.28,
                      legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", traceorder="normal"))
    fig.update_xaxes(automargin=True, showgrid=False, zeroline=False, linecolor=AXIS, tickfont=dict(color=INK2))
    fig.update_yaxes(automargin=True, gridcolor=GRID, zeroline=False, linecolor=AXIS, tickfont=dict(color=INK2))
    return fig


def scene(headline, sub, fig, so, caveat):
    st.markdown(f"<div class='head'>{headline}</div><div class='sub'>{sub}</div>", unsafe_allow_html=True)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.markdown(f"<div class='so'><b>So what?</b> {so}</div>", unsafe_allow_html=True)
    st.caption(f"Coverage: {caveat}")


def market():
    last, peak = ctx.iloc[-1], ctx.loc[ctx.R12.idxmax()]
    fig = go.Figure(go.Scatter(x=ctx.FECHA, y=ctx.R12, mode="lines", line=dict(color=BLUE, width=3),
                               hovertemplate="12 months to %{x|%b %Y}: %{y:,.0f}<extra></extra>"))
    fig.add_vrect(x0="2021-01-01", x1="2025-12-31", fillcolor="#f1efe9", line_width=0, layer="below")
    for x, y, t in [("2023-07-01", 1.72e6, "Our study: 2021–2025"), ("2020-09-01", 1.33e6, "Pandemic"),
                    ("2022-03-01", .88e6, "Chip shortage")]:
        fig.add_annotation(x=x, y=y, text=t, showarrow=False, xanchor="center", font=dict(size=13, color=INK2))
    fig.add_shape(type="line", x0="2026-01-01", x1="2026-01-01", y0=0, y1=1.75e6,
                  line=dict(color=INK2, width=1, dash="dot"))
    fig.add_annotation(x="2026-01-01", y=.45e6, text="Jan 2026<br>tariff", showarrow=False, xanchor="left", xshift=4,
                       font=dict(size=13, color=INK2))
    fig.add_annotation(x=last.FECHA, y=last.R12, text=f"<b>{last.R12/1e6:.2f}M</b>", showarrow=False, yshift=16)
    style(fig)
    fig.update_yaxes(range=[0, 1.8e6], tickformat=",", title="Vehicles sold, last 12 months")
    fig.update_xaxes(range=["2015-12-01", "2027-01-01"])
    scene("Mexico's car market is back",
          "Vehicles sold in the previous 12 months, which removes seasonality. Dec 2015 to Oct 2026",
          fig, f"The market is only {(1-last.R12/peak.R12):.0%} below its {peak.FECHA:%B %Y} record. "
          "So the question is no longer whether people are buying. It is <b>whose models they buy</b>.",
          "BYD never reports. GAC, Geely and Foton start in 2024 and Changan in 2025; Chirey, Omoda and JETOUR stop after "
          "March 2025. Some movement comes from who reports. 2026 appears here only as context.")


def top10():
    a, b = M.nlargest(10, "U0"), M.nlargest(10, "U1")
    t = b.sort_values("U1")
    stay = t.ID.isin(a.ID)
    fig = go.Figure()
    for flag, name, col in [(True, "Already top 10 in 2021", GRAY), (False, "New to the top 10", BLUE)]:
        g = t[stay == flag]
        fig.add_bar(y=g.NOMBRE, x=g.U1, orientation="h", name=name, marker_color=col,
                    text=[f"{u:,.0f}  (was #{r:.0f})" for u, r in zip(g.U1, g.RANK0)], textposition="outside",
                    cliponaxis=False, hovertemplate="%{y}: %{x:,.0f}<extra></extra>")
    style(fig, 460, True)
    fig.update_xaxes(range=[0, t.U1.max() * 1.22], showticklabels=False, title="Vehicles sold in 2025")
    fig.update_yaxes(categoryorder="array", categoryarray=t.NOMBRE.tolist(), showgrid=False)
    scene(f"At first glance, little changed: {stay.sum()} of the top 10 are the same",
          "Ten best-selling model lines of 2025, with their 2021 rank",
          fig, "A sales ranking makes the market look safe for the leaders. <b>It hides who is losing ground.</b>",
          "a model and its direct replacement count as one line (Río→K3, Forte→K4, Vento→Virtus).")


def twist():
    t = big.sort_values("DSEG_PP")
    fig = go.Figure()
    for g in (WIN, TRAP, LOSE):
        x = t[t.GROUP == g]
        fig.add_bar(y=x.NOMBRE, x=x.DSEG_PP, orientation="h", name=f"{g} ({len(x)})", marker_color=COLOR[g],
                    customdata=np.c_[x.U0, x.U1],
                    hovertemplate="%{y}: %{x:+.1f} points<br>%{customdata[0]:,.0f} → %{customdata[1]:,.0f} sold<extra></extra>")
    fig.add_vline(x=0, line=dict(color=INK2, width=1))
    style(fig, 620, True)
    fig.update_xaxes(title="Change in share of its segment, percentage points", showgrid=True, gridcolor=GRID, tickformat="+d")
    fig.update_yaxes(categoryorder="array", categoryarray=t.NOMBRE.tolist(), showgrid=False)
    n, up, win = len(t), (t.ABS > 0).sum(), (t.GROUP == WIN).sum()
    checks = []
    for y in (2022, 2023):
        q = metrics(y, 2025); q = q[q.U0 >= 10000]
        checks.append(f"{(q.DSEG_PP > 0).sum()} of {len(q)} from {y}")
    scene(f"Selling more is not winning: {up} of {n} big models grew, but only {win} gained share",
          "Every model line that sold at least 10,000 vehicles in 2021; share change 2021 to 2025", fig,
          f"The {up-win} orange models are <b>the share trap</b>: their sales reports look good while rivals grow faster.",
          f"2021 was a chip-shortage year, so the exact list depends on the start year. The pattern holds: share gainers are "
          f"a minority from any start year ({', '.join(checks)}). Segments are INEGI's.")


def example():
    s = d[d.SEGMENTO == "SUVs"]
    tot = s.groupby("ANIO").U.sum()
    fig = go.Figure()
    for i, col in [("Mazda | CX-30", BLUE), ("Toyota | Rav4", ORANGE)]:
        y = s[s.ID == i].groupby("ANIO").U.sum() / tot
        fig.add_scatter(x=y.index, y=y, mode="lines+markers", line=dict(color=col, width=3), marker=dict(size=9),
                        hovertemplate="%{x}: %{y:.1%}<extra></extra>")
        fig.add_annotation(x=2025, y=y[2025], text=f"<b>{A.nice(i)}</b> {y[2025]:.1%}", showarrow=False, xanchor="left", xshift=12)
        fig.add_annotation(x=2021, y=y[2021], text=f"{y[2021]:.1%}", showarrow=False, xanchor="right", xshift=-12)
    style(fig)
    fig.update_xaxes(dtick=1, range=[2020.6, 2026.1], tickvals=list(range(2021, 2026)))
    fig.update_yaxes(tickformat=".0%", range=[0, .06], title="Share of SUV sales")
    r = M.set_index("ID").loc["Toyota | Rav4"]
    scene(f"The share trap in action: RAV4 sold {r.PCT:.0%} more and lost share every year",
          "Share of all SUV sales, 2021 to 2025", fig,
          f"SUV sales grew {r.SEG_PCT:.0%}, so growing {r.PCT:.0%} meant <b>falling behind</b>. Mazda's CX-30 went the other way.",
          "two models chosen to illustrate the pattern. RAV4's supply, price and hybrid mix are not in the registry, so this "
          "shows what happened, not why.")


def cause():
    new = M[(M.U0 == 0) & (M.U1 > 0)]
    b21 = mm[mm.ANIO == 2021].groupby("MARCA").UNI_VEH.sum()
    old = set(b21[b21 > 0].index)
    x = d[d.ID.isin(new.ID)].assign(G=lambda z: np.where(z.MARCA.isin(old), "Brands already reporting in 2021", "Brands not reporting in 2021"))
    tot = d.groupby("ANIO").U.sum()
    p = x.groupby(["G", "ANIO"]).U.sum().unstack(fill_value=0)
    fig = go.Figure()
    for g, col in [("Brands already reporting in 2021", BLUE), ("Brands not reporting in 2021", GRAY)]:
        fig.add_bar(x=p.columns, y=p.loc[g] / tot[p.columns], name=g, marker_color=col,
                    marker_line=dict(color="white", width=2), hovertemplate="%{x}: %{y:.1%}<extra>" + g + "</extra>")
    sh = p.sum() / tot[p.columns]
    for y, v in sh.items():
        fig.add_annotation(x=y, y=v, text=f"<b>{v:.0%}</b>", showarrow=False, yshift=12)
    style(fig, 420, True)
    fig.update_layout(barmode="stack")
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(tickformat=".0%", range=[0, .23], title="Share of all sales")
    inc = p.loc["Brands already reporting in 2021", 2025] / p[2025].sum()
    scene(f"Where did the share go? Models with no 2021 sales now make up {sh[2025]:.0%}",
          "Share of sales from model names with no sales in 2021", fig,
          f"The surprise: <b>{inc:.0%} of those sales come from brands that were already here</b>. Rivals' new launches, "
          "more than newly reporting brands, are where most of the measured pressure comes from.",
          "BYD is missing, so new-brand pressure is understated. A brand can appear because it began reporting. "
          "A few names may be unlinked replacements (e.g. Nuevo Attitude).")


def decisions():
    st.markdown("<div class='head'>Judge each model by share, then choose one of three plays</div>"
                "<div class='sub'>The same 22 models from the twist, sorted into decisions</div>", unsafe_allow_html=True)
    plays = [(WIN, "Back it", "Give it supply and marketing first."),
             (TRAP, "Reposition it", "Check price, trims and refresh before sales turn down."),
             (LOSE, "Review it", "Find the cause. Declining sales alone do not mean dropping it.")]
    for c, (g, name, act) in zip(st.columns(3), plays):
        x = big[big.GROUP == g].sort_values("U0", ascending=False)
        with c.container(border=True):
            st.markdown(f"### {name}\n**{g}**\n\n{act}\n\n" + "\n".join(
                f"- {n}" + (" *(ended)*" if u == 0 else "") for n, u in zip(x.NOMBRE, x.U1)))
    st.markdown("<div class='so'><b>The answer.</b> Demand is moving to a small group of share winners and to newly launched "
                "models. Automakers should manage <b>segment share</b>, not just sales, and keep launching.</div>", unsafe_allow_html=True)
    st.caption("Limits: the registry has no prices, margins, inventory or plant-level output, and BYD is absent. Groups compare "
               "2021 with 2025 and can change with another start year; test that in the next step.")


def yours():
    st.markdown("<div class='head'>Now look at your brand</div><div class='sub'>Which of your models are winning, "
                "and which are in the share trap?</div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns([1, 1, 1.3])
    bl = sorted(M[M.U1 > 0].MARCA.unique())
    brand = c1.selectbox("Brand", bl, index=bl.index("Nissan"))
    seg = c2.selectbox("Segment", ["All"] + sorted(M[(M.MARCA == brand)].SEGMENTO.unique()))
    y0, y1 = c3.select_slider("Compare years", list(range(2021, 2026)), value=(2021, 2025))
    if y0 == y1:
        st.info("Choose two different years.")
        return
    m = metrics(y0, y1)
    m = m[(m.MARCA == brand) & ((m.U0 >= 500) | (m.U1 >= 500))]
    if seg != "All":
        m = m[m.SEGMENTO == seg]
    if m.empty:
        st.info("No models above 500 vehicles for this choice.")
        return
    m = m.assign(GROUP=np.where(m.U0 == 0, "New since start year", m.GROUP)).nlargest(12, "U1").sort_values("DSEG_PP")
    fig = go.Figure()
    for g, col in {**COLOR, "Sold less, gained share": "#1baf7a", "New since start year": "#86b6ef"}.items():
        x = m[m.GROUP == g]
        if len(x):
            fig.add_bar(y=x.NOMBRE, x=x.DSEG_PP, orientation="h", name=f"{g} ({len(x)})", marker_color=col,
                        customdata=np.c_[x.U0, x.U1, x.SEGMENTO],
                        hovertemplate="%{y} (%{customdata[2]}): %{x:+.1f} points<br>%{customdata[0]:,.0f} → %{customdata[1]:,.0f} sold<extra></extra>")
    fig.add_vline(x=0, line=dict(color=INK2, width=1))
    style(fig, 130 + 32 * len(m), True)
    fig.update_xaxes(title=f"Change in segment share {y0} to {y1}, percentage points", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(categoryorder="array", categoryarray=m.NOMBRE.tolist(), showgrid=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.markdown(f"<div class='so'><b>{brand}:</b> {(m.GROUP == WIN).sum()} winning, {(m.GROUP == TRAP).sum()} in the share trap, "
                f"{(m.GROUP == LOSE).sum()} losing both, {(m.GROUP == 'New since start year').sum()} new.</div>", unsafe_allow_html=True)
    st.caption("Up to 12 models with at least 500 vehicles in either year. Share = model sales / all sales in its segment. "
               "Chirey, Omoda and JETOUR are incomplete in 2025.")


if "step" not in st.session_state:
    st.session_state.step = 0


def go_to(k):
    st.session_state.step = k


i = st.session_state.step
if i == 0:
    st.caption("**The Models That Move the Market** · A market analyst's briefing for automakers' brand managers and product "
               "strategists, who must decide which models to back, reposition or review. Source: INEGI RAIAVL retail sales, "
               "revised to Oct 2026. Retail sales by model were used because they show what is bought inside Mexico.")
for k, (c, s) in enumerate(zip(st.columns(len(STEPS)), STEPS)):
    c.button(f"{k+1}. {s}", key=f"nav{k}", on_click=go_to, args=(k,), width="stretch",
             type="primary" if k == i else "secondary")
[market, top10, twist, example, cause, decisions, yours][i]()
st.write("")
l, _, r = st.columns([1, 3, 1])
if i > 0:
    l.button("← Back", key="back", on_click=go_to, args=(i - 1,), width="stretch")
if i < len(STEPS) - 1:
    r.button("Next →", key="next", on_click=go_to, args=(i + 1,), width="stretch", type="primary")
