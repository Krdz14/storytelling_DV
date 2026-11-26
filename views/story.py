"""The story: one idea, one chart, one 'so what' per step."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import analysis as A

INK, INK2, GRID, AXIS, LIGHT = "#0b0b0b", "#52514e", "#ebeae6", "#c9c7c1", "#dcdad4"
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


# story step -> (evidence section, chart to scroll to, button label)
MORE = {0: (1, "2", "See sales by segment"), 1: (1, "3", "See the full top 20"),
        2: (3, "9", "See every model against its segment"), 3: (3, "10", "See share changes inside the SUV segment"),
        4: (2, "new", "See every new model"), 5: (5, "13", "See the full strategy matrix"),
        6: (4, "12", "See how much each brand depends on its top models")}


def more(step, seg=None):
    sec, chart, label = MORE[step]
    if seg:
        label = f"See share changes inside {seg}"
    if st.button(f"{label} ↗", key=f"more{step}"):
        st.session_state.ev_sec, st.session_state.ev_focus, st.session_state.ev_from = sec, chart, step
        st.session_state.ev_scrolled = False
        st.session_state.ev_seg = seg
        st.switch_page("views/evidence.py")


def head(headline, sub):
    st.markdown(f"<div class='head'>{headline}</div><div class='sub'>{sub}</div>", unsafe_allow_html=True)


def so_what(so, caveat, step, seg=None):
    st.markdown(f"<div class='so'><b>So what?</b> {so}</div>", unsafe_allow_html=True)
    st.write("")
    more(step, seg)
    st.caption(f"Coverage: {caveat}")


def scene(headline, sub, fig, so, caveat, step):
    head(headline, sub)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    so_what(so, caveat, step)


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
    scene("Mexico's car market is recovering",
          "Vehicles sold in the previous 12 months, which removes seasonality. Dec 2015 to Oct 2026",
          fig, f"The market is only {(1-last.R12/peak.R12):.0%} below its {peak.FECHA:%B %Y} record. "
          "So the question is no longer whether people are buying. It is <b>whose models they buy</b>.",
          "BYD never reports. GAC, Geely and Foton start in 2024 and Changan in 2025; Chirey, Omoda and JETOUR stop after "
          "March 2025. Some movement comes from who reports. 2026 appears here only as context.", 0)


@st.cache_data
def ranks():
    _, _, dd, _ = data()
    u = dd.pivot_table(index="ID", columns="ANIO", values="U", aggfunc="sum").fillna(0)
    return u, u.where(u > 0).rank(ascending=False, method="min")


def rank_label(r):
    return "not on sale" if pd.isna(r) else f"#{r:.0f}"


def race(base):
    u, rk = ranks()
    ids = rk.index[(rk <= 10).any(axis=1)]
    years = list(u.columns)

    def bars(y):
        b = None if y == years[0] else (years[0] if base == "2021" else y - 1)
        out = []
        for i in ids:
            r = rk.at[i, y]
            here = pd.notna(r) and r <= 10
            col, was = GRAY, ""
            if b is not None:
                r0 = rk.at[i, b]
                col = BLUE if pd.isna(r0) or r < r0 else ORANGE if r > r0 else GRAY
                was = f"  ·  was {rank_label(r0)} in {b}"
            out.append(go.Bar(x=[u.at[i, y] if here else 0], y=[r if here else 13], orientation="h", width=.72, name=i,
                              marker_color=col, text=[f"<b>{A.nice(i)}</b>  {u.at[i, y]:,.0f}{was}" if here else ""],
                              textposition="outside", textfont=dict(size=13, color=INK), hoverinfo="skip"))
        return out

    fig = go.Figure(data=bars(years[0]), frames=[go.Frame(name=str(y), data=bars(y)) for y in years])
    move = dict(frame=dict(duration=1500, redraw=True), transition=dict(duration=700), mode="immediate")
    style(fig, 590)
    fig.update_layout(
        barmode="overlay", margin=dict(l=8, r=8, t=8, b=110),
        updatemenus=[dict(type="buttons", direction="left", x=0, y=-.1, xanchor="left", yanchor="top", showactive=False,
                          buttons=[dict(label="▶ Play", method="animate", args=[None, {**move, "fromcurrent": True}]),
                                   dict(label="Pause", method="animate",
                                        args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])])],
        sliders=[dict(active=0, x=.22, y=-.06, len=.76, currentvalue=dict(prefix="Year: ", font=dict(size=18)),
                      steps=[dict(label=str(y), method="animate", args=[[str(y)], {**move, "frame": dict(duration=0, redraw=True)}])
                             for y in years])])
    fig.update_xaxes(range=[0, u.max().max() * 1.75], visible=False)
    fig.update_yaxes(range=[10.6, .4], tickvals=list(range(1, 11)), ticktext=[f"#{k}" for k in range(1, 11)], showgrid=False)
    return fig


def top10():
    u, rk = ranks()
    a, b = set(rk.index[rk[2021] <= 10]), set(rk.index[rk[2025] <= 10])
    head(f"At first glance, little changed: {len(a & b)} of the top 10 are the same",
         "Move the year slider or press Play to watch each model gain or lose ground")
    base = st.segmented_control("Compare each place with", ["2021", "Previous year"], default="2021") or "2021"
    st.markdown(f"<span style='color:{BLUE}'>■</span> Moved up or new &nbsp; <span style='color:{ORANGE}'>■</span> Moved down "
                f"&nbsp; <span style='color:{GRAY}'>■</span> Same place", unsafe_allow_html=True)
    st.plotly_chart(race(base), width="stretch",
                    config={"displayModeBar": False}, key=f"rank-{base}")
    t = rk.loc[list(a | b)].dropna(subset=[2021, 2025])
    mv = (t[2021] - t[2025]).sort_values()
    up, dn = mv.index[-1], mv.index[0]
    so_what(f"{A.nice(up)} climbed most, from #{t.at[up, 2021]:.0f} to #{t.at[up, 2025]:.0f}; {A.nice(dn)} fell most, from "
            f"#{t.at[dn, 2021]:.0f} to #{t.at[dn, 2025]:.0f}. But a place in the ranking is not share: "
            "<b>a model can keep its place and still lose ground in its segment.</b>",
            "a model and its direct replacement count as one line (Río→K3, Forte→K4, Vento→Virtus). Ranks cover reporting brands only.", 1)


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
          f"a minority from any start year ({', '.join(checks)}). Segments are INEGI's.", 2)


def example():
    traps = big[big.GROUP == TRAP].sort_values("DSEG_PP").ID.tolist()
    pick = st.selectbox("Model to explain", traps, index=traps.index("Toyota | Rav4"), format_func=A.nice)
    r = M.set_index("ID").loc[pick]
    name, seg = r.NOMBRE, r.SEGMENTO
    tot = d[d.SEGMENTO == seg].groupby("ANIO").U.sum()
    own = d[d.ID == pick].groupby("ANIO").U.sum()
    need = tot * r.SEG0
    short = need[2025] - own[2025]
    head(f"{name} sold {own[2025]-own[2021]:,.0f} more cars, yet ended {short:,.0f} short of keeping its place",
         f"Why selling more is not gaining share: {name} against its segment ({seg}), 2021 to 2025")
    for c, (l, v, x) in zip(st.columns(3), [
            (f"{name} sales", f"{r.PCT:+.0%}", f"{own[2021]:,.0f} → {own[2025]:,.0f}"),
            (f"All {seg} sales", f"{r.SEG_PCT:+.0%}", f"{tot[2021]:,.0f} → {tot[2025]:,.0f}"),
            (f"{name} share of {seg}", f"{r.SEG1:.1%}", f"was {r.SEG0:.1%} in 2021")]):
        c.metric(l, v, x, delta_color="off", delta_arrow="off")
    st.markdown(f"**1. What happened: the segment grew faster than {name}**")
    fig = go.Figure()
    fig.add_bar(x=own.index, y=own, name=f"{name}: cars sold", marker_color=ORANGE, text=[f"{v:,.0f}" for v in own],
                textposition="inside", insidetextanchor="middle", textfont=dict(color=INK), hovertemplate="%{x}: %{y:,.0f} sold<extra></extra>")
    fig.add_scatter(x=need.index, y=need, name=f"Cars needed to keep its 2021 share ({r.SEG0:.1%})", mode="lines+markers",
                    line=dict(color=INK, width=2, dash="dot"), marker=dict(size=8), hovertemplate="%{x}: %{y:,.0f} needed<extra></extra>")
    fig.add_annotation(x=2025, y=need[2025], text=f"<b>{short:,.0f} short</b>", showarrow=False, yshift=16)
    style(fig, 360, True)
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(range=[0, max(need.max(), own.max()) * 1.18], tickformat=",", title="Vehicles per year")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    s = M[M.SEGMENTO == seg]
    rest = s[s.ID != pick]
    g = [("Models with no 2021 sales", rest[rest.U0 == 0].ABS.sum(), BLUE),
         ("Other models that sold more", rest[(rest.U0 > 0) & (rest.ABS > 0)].ABS.sum(), GRAY),
         (name, r.ABS, ORANGE),
         ("Models that sold less or ended", rest[(rest.U0 > 0) & (rest.ABS <= 0)].ABS.sum(), LIGHT)]
    grow = tot[2025] - tot[2021]
    st.markdown(f"**2. Where the segment's extra {grow:,.0f} cars went**")
    fig = go.Figure(go.Bar(y=[x[0] for x in g], x=[x[1] for x in g], orientation="h", marker_color=[x[2] for x in g],
                           text=[f"{x[1]:+,.0f}" for x in g], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:+,.0f}<extra></extra>"))
    fig.add_vline(x=0, line=dict(color=INK2, width=1))
    style(fig, 250)
    lo, hi = min(x[1] for x in g), max(x[1] for x in g)
    fig.update_xaxes(range=[min(lo * 1.5, 0), hi * 1.2], tickformat=",", title="Change in vehicles, 2021 to 2025")
    fig.update_yaxes(autorange="reversed", showgrid=False)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    so_what(f"A sales report says <b>{own[2025]-own[2021]:+,.0f} cars, a success</b>. The segment says {name} held {r.SEG0:.1%} of sales "
            f"but captured only <b>{r.ABS/grow:.1%} of the growth</b>. Share is the early warning: if the segment stops "
            "growing, a model that keeps losing share starts losing sales too.",
            "&quot;Short&quot; compares with keeping the 2021 share; those are not lost customers. Models with no 2021 sales include brands that began "
            "reporting later. The registry has no prices or supply, so it shows what happened, not why buyers chose.", 3, seg)


OLD, NEWB = "Brands already reporting in 2021", "Brands that began reporting later"


@st.cache_data
def new_models():
    """Model names with no 2021 sales: one row per model and year."""
    _, cat, dd, _ = data()
    raw, _, _, _ = data()
    m = metrics(2021, 2025)
    b21 = raw[raw.ANIO == 2021].groupby("MARCA").UNI_VEH.sum()
    old = set(b21[b21 > 0].index)
    u = dd.groupby(["ID", "ANIO"]).U.sum().reset_index()
    u = u[u.ID.isin(m[(m.U0 == 0)].ID) & (u.U > 0)]
    info = dd.groupby("ID")[["MARCA", "NOMBRE", "SEGMENTO"]].last()
    u = u.join(info, on="ID")
    u["GROUP"] = np.where(u.MARCA.isin(old), OLD, NEWB)
    mex = raw.assign(ID=raw.LINEA).groupby(["ID", "ANIO"]).UNI_NACIONAL.sum().rename("MEX")
    u = u.join(mex, on=["ID", "ANIO"])
    u["MEX"] = u.MEX / u.U
    return u


@st.dialog("What is inside this bar?", width="large")
def inside(year, group):
    n = new_models()
    n = n[(n.ANIO == year) & (n.GROUP == group)]
    total = d[d.ANIO == year].U.sum()
    st.markdown(f"### {group}, {year}")
    st.markdown(f"**{n.U.sum():,.0f} vehicles ({n.U.sum()/total:.1%} of all sales)** from {len(n)} models with no sales in 2021")
    b = n.groupby("MARCA").U.sum().sort_values(ascending=False)
    b12 = b.head(12)[::-1]
    fig = go.Figure(go.Bar(y=b12.index, x=b12, orientation="h", marker_color=BLUE if group == OLD else "#8a8880",
                           text=[f"{v:,.0f}" for v in b12], textposition="outside", cliponaxis=False, hoverinfo="skip"))
    style(fig, 70 + 28 * len(b12))
    fig.update_xaxes(visible=False, range=[0, b12.max() * 1.2])
    fig.update_yaxes(showgrid=False)
    st.markdown("**By brand**" + (f" (top 12 of {len(b)})" if len(b) > 12 else ""))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key="inside-fig")
    st.markdown("**Every model**")
    pick = st.multiselect("Show only these brands", list(b.index), placeholder="All brands", key="inside-brand")
    t = n[n.MARCA.isin(pick)] if pick else n
    st.dataframe(t.sort_values("U", ascending=False)[["MARCA", "NOMBRE", "SEGMENTO", "U", "MEX"]].rename(columns={
        "MARCA": "Brand", "NOMBRE": "Model", "SEGMENTO": "Segment", "U": f"Sold in {year}", "MEX": "Built in Mexico"}),
        hide_index=True, width="stretch", column_config={"Built in Mexico": st.column_config.NumberColumn(format="percent")})
    st.caption("General Motors includes Chevrolet, GMC, Cadillac and Buick. Chrysler includes Jeep, Dodge and RAM.")


def cause():
    n = new_models()
    tot = d.groupby("ANIO").U.sum()
    years = [2022, 2023, 2024, 2025]
    fig = go.Figure()
    for g, col in [(OLD, BLUE), (NEWB, GRAY)]:
        x = n[n.GROUP == g]
        ys = [x[x.ANIO == y].U.sum() / tot[y] for y in years]
        txt = []
        for y, v in zip(years, ys):
            top = x[x.ANIO == y].nlargest(3, "U").NOMBRE.tolist()
            txt.append("<br>".join(top) if v > .045 else "")
        fig.add_bar(x=years, y=ys, name=g, marker_color=col, marker_line=dict(color="white", width=2), text=txt,
                    textposition="inside", insidetextanchor="middle", textangle=0,
                    textfont=dict(size=12, color="white" if g == OLD else INK),
                    hovertemplate="%{x}: %{y:.1%} of all sales<br>Click to see the cars<extra>" + g + "</extra>")
    sh = {y: n[n.ANIO == y].U.sum() / tot[y] for y in years}
    for y in years:
        fig.add_annotation(x=y, y=sh[y], text=f"<b>{sh[y]:.0%}</b>", showarrow=False, yshift=12)
    style(fig, 470, True)
    fig.update_layout(barmode="stack")
    fig.update_xaxes(dtick=1)
    fig.update_yaxes(tickformat=".0%", range=[0, .22], title="Share of all vehicles sold")
    head(f"Where did the share go? Models with no 2021 sales are now {sh[2025]:.0%} of the market",
         "Each bar is the share of all sales that went to models with no recorded sales in 2021. The names are that year's best sellers.")
    st.markdown("👆 **Click any bar** to see which brands and cars are inside it, or use the buttons.")
    key = f"cause-{st.session_state.setdefault('cause_n', 0)}"

    def clicked():
        pts = st.session_state[key].selection.points
        if pts:
            st.session_state.cause_ask = (int(pts[0]["x"]), [OLD, NEWB][pts[0]["curve_number"]])
            st.session_state.cause_n += 1  # fresh chart, so the same bar can be clicked again

    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, on_select=clicked,
                    selection_mode="points", key=key)
    ask = st.session_state.pop("cause_ask", None)
    c1, c2 = st.columns(2)
    for c, g, lab in [(c1, OLD, "See cars: already here in 2021"), (c2, NEWB, "See cars: began reporting later")]:
        if c.button(lab, key=f"see-{lab}", width="stretch"):
            ask = (2025, g)
    if ask:
        inside(*ask)
    z = n[n.ANIO == 2025]
    e = z[z.GROUP == OLD]
    top = e.nlargest(3, "U")
    so_what(f"The surprise: <b>{e.U.sum()/z.U.sum():.0%} of those sales come from brands already here</b>, with launches such as "
            f"{', '.join(top.NOMBRE)}. Launches by known rivals are most of the measured pressure.",
            "BYD is missing, so new-brand pressure is understated. A brand can appear because it began reporting, not because it just arrived. "
            "A few names may be unlinked replacements (e.g. Nuevo Attitude).", 4)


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
    st.write("")
    more(5)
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
    st.write("")
    more(6)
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
