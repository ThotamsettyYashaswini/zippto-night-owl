"""Zippto Night Owl dashboard (Streamlit). Run: python -m streamlit run app.py"""
import json
import numpy as np, pandas as pd, streamlit as st
import plotly.express as px, plotly.graph_objects as go

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")

NAVY, DAY, AMBER, RED, GREEN, INK = "#1F3A5F", "#A9B4C2", "#F2A93B", "#C0392B", "#2E8B57", "#1B2430"
BAND_COLORS = {"Night": NAVY, "Day": DAY}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
.block-container { padding-top: 1.6rem; max-width: 1280px; }
h1, h2, h3 { letter-spacing: -0.02em; color: #1B2430; }
.hero { background: linear-gradient(120deg, #14233B 0%, #1F3A5F 60%, #2B4F7E 100%); color: #fff; border-radius: 18px; padding: 26px 30px; margin-bottom: 18px; }
.hero .eyebrow { font-size: 12px; letter-spacing: .14em; text-transform: uppercase; color: #F2A93B; font-weight: 700; }
.hero h1 { color: #fff; font-size: 30px; margin: 6px 0 8px 0; font-weight: 800; }
.hero p { color: #D6DFEB; font-size: 15px; margin: 0; line-height: 1.55; }
.hero b { color: #fff; }
.kpi { background: #fff; border: 1px solid #E4E9F0; border-radius: 14px; padding: 14px 16px; box-shadow: 0 1px 2px rgba(20,35,59,.04); }
.kpi .l { font-size: 11px; letter-spacing: .08em; text-transform: uppercase; color: #6B7686; font-weight: 600; }
.kpi .v { font-size: 19px; white-space: nowrap; font-weight: 800; color: #14233B; margin-top: 2px; }.kpi .v.neg { color: #C0392B; } .kpi .v.pos { color: #2E8B57; }
.kpi .s { font-size: 12px; color: #6B7686; margin-top: 1px; }
.card { background: #fff; border: 1px solid #E4E9F0; border-radius: 14px; padding: 16px 18px; margin-bottom: 12px; }
.pill { display:inline-block; padding: 2px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; }
.pill.red { background:#FBE9E7; color:#B03024; } .pill.green { background:#E3F4EA; color:#1F7A47; } .pill.amber { background:#FDF1DC; color:#9A6410; }
table.qa { width: 100%; border-collapse: collapse; font-size: 13.5px; background:#fff; border:1px solid #E4E9F0; border-radius: 12px; overflow: hidden; }
table.qa th { background: #1F3A5F; color:#fff; text-align:left; padding: 9px 12px; font-weight: 600; }
table.qa td { padding: 9px 12px; border-top: 1px solid #EDF1F6; vertical-align: top; }
table.qa td.n { font-weight: 700; color:#1F3A5F; width: 34px; }
table.qa td.a { font-weight: 700; color:#14233B; }
table.qa code { font-size: 11.5px; color:#46546A; background:#F1F4F9; padding: 2px 5px; border-radius: 5px; white-space: normal; }
div[data-testid="stTabs"] button { font-weight: 600; }
</style>
""", unsafe_allow_html=True)

LAYOUT = dict(template="plotly_white", font=dict(family="Inter, sans-serif", size=13, color=INK),
              margin=dict(l=10, r=10, t=50, b=10), legend=dict(orientation="h", y=-0.18, title=None))

@st.cache_data
def load():
    o = pd.read_csv("data/orders_clean.csv.gz", parse_dates=["ts_ist", "date", "week_start"])
    o = o[o.since_launch].copy()
    o["week"] = ((o.date - pd.Timestamp("2026-09-28")).dt.days // 7 + 1)
    o["hour_band"] = pd.cut(o.hour, [-1, 3, 11, 17, 21, 23],
                            labels=["00-04 Night", "04-12 Morning", "12-18 Afternoon", "18-22 Evening", "22-24 Late"]).astype(str)
    o["experiment_group"] = o.experiment_group.fillna("unassigned")
    o["net_gmv"] = o.gmv - o.refund_gmv
    return o

@st.cache_data
def load_json():
    return {k: json.load(open(f"data/{k}.json")) for k in ["answers", "cleaning_log", "experiment", "margin"]}

o, J = load(), load_json()
A, CL, EX, MG = J["answers"], J["cleaning_log"], J["experiment"], J["margin"]
bn, bd = MG["buildup"]["Night"], MG["buildup"]["Day"]; be = MG["breakeven"]

# ---------------------------------------------------------------- hero
st.markdown(f"""
<div class="hero">
  <div class="eyebrow">Zippto · Night Owl · 28 Sep to 22 Nov 2026</div>
  <h1>Are late-night orders making or losing money?</h1>
  <p>Night orders <b>lose Rs {-bn['contribution']:.1f} each</b> (day orders earn <b>Rs {bd['contribution']:.1f}</b>). Before the fixed Rs 2,300 store-night cost a night order earns
  <b>+Rs {be['variable_margin_per_night_order']:.1f}</b>, so it is a volume-per-store problem: a store needs about <b>{be['breakeven_orders_per_store_night']:.0f} orders a night</b> to break even.
  Free delivery lifts night orders <b>{EX['frequency_per_assigned_user']['rel_lift_pct']:.1f}%</b>, but the lift fades to about 0% by week 8.</p>
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------- filters
with st.sidebar:
    st.markdown("### Filters")
    st.caption("Apply to the KPI cards and the Night vs day, Cities and Weekly tabs.")
    cities = st.multiselect("City", sorted(o.city.unique()), default=sorted(o.city.unique()))
    all_bands = ["00-04 Night", "04-12 Morning", "12-18 Afternoon", "18-22 Evening", "22-24 Late"]
    bands = st.multiselect("Hour band (IST)", all_bands, default=all_bands)
    weeks = st.slider("Week since launch", 1, 8, (1, 8))
    groups = st.multiselect("Experiment group", sorted(o.experiment_group.unique()), default=sorted(o.experiment_group.unique()))
    st.markdown("---")
    st.caption("Margin = 22% x (GMV - discount) + delivery fee - rider - packaging - night store cost. Night = 00:00-04:00 IST.")

f = o[o.city.isin(cities) & o.hour_band.isin(bands) & o.week.between(*weeks) & o.experiment_group.isin(groups)]
if f.empty:
    st.warning("No orders match these filters. Widen them in the sidebar."); st.stop()

def repeat_rate(d):
    c = d.groupby("customer_id").size()
    return 100 * (c >= 2).mean() if len(c) else float("nan")

def kpi(col, label, value, sub="", cls=""):
    col.markdown(f'<div class="kpi"><div class="l">{label}</div><div class="v {cls}">{value}</div><div class="s">{sub}</div></div>', unsafe_allow_html=True)

mg = f.contribution.mean()
k = st.columns(6)
kpi(k[0], "Orders", f"{len(f):,}", f"{100*f.is_night.mean():.1f}% at night")
kpi(k[1], "GMV", f"Rs {f.gmv.sum()/1e6:,.1f}M", f"net of refunds Rs {f.net_gmv.sum()/1e6:,.1f}M")
kpi(k[2], "AOV", f"Rs {f.gmv.mean():,.0f}", "GMV per order")
kpi(k[3], "Margin / order", f"Rs {mg:,.1f}", "after rider, packaging, store", "neg" if mg < 0 else "pos")
kpi(k[4], "Repeat rate", f"{repeat_rate(f):.1f}%", "customers with 2+ orders")
kpi(k[5], "On-time", f"{100*f.on_time.mean():.1f}%", "within promised minutes")
st.write("")

tabs = st.tabs(["The 12 answers", "Night vs day", "Cities and stores", "Weekly trend", "Experiment", "Data quality"])

# ---------------------------------------------------------------- 12 answers
with tabs[0]:
    st.markdown("#### The 12 business questions, answered")
    st.caption("Cleaned, delivered orders. Night = 00:00-04:00 IST. Since launch = on or after 28 Sep 2026. These figures do not change with the sidebar filters. Full SQL is in the repository (sql/02_answers.sql).")
    q2 = " &nbsp;|&nbsp; ".join(f"{i+1}. {c} Rs {v/1e6:,.2f}M" for i, (c, v) in enumerate(A["Q2"].items()))
    q7 = ", ".join(f"{c} {v:.2f}" for c, v in A["Q7_table"].items())
    rows = [
        (1, "Delivered orders after cleaning (all 16 weeks)", f"{A['Q1']:,}", "SELECT count(*) FROM fact"),
        (2, "Net GMV by city since launch, ranked", q2, "SELECT city, sum(gmv - refund_gmv) FROM fact WHERE since_launch GROUP BY city ORDER BY 2 DESC"),
        (3, "Night share of orders since launch", f"{A['Q3']:.2f}%", "SELECT avg(is_night::int) FROM fact WHERE since_launch"),
        (4, "Average order value, night and day", f"Night Rs {A['Q4']['Night']:.2f} &nbsp;|&nbsp; Day Rs {A['Q4']['Day']:.2f}", "SELECT band, avg(gmv) FROM fact WHERE since_launch GROUP BY band"),
        (5, "On-time %, night and day", f"Night {A['Q5']['Night']:.2f}% &nbsp;|&nbsp; Day {A['Q5']['Day']:.2f}%", "SELECT band, avg(delivered_minutes <= promised_minutes) FROM fact WHERE since_launch GROUP BY band"),
        (6, "Contribution margin per order, night and day", f"Night Rs {A['Q6']['Night']:.2f} &nbsp;|&nbsp; Day Rs {A['Q6']['Day']:.2f}", "SELECT band, avg(net_revenue - rider_cost - packaging_cost - night_store_cost) FROM fact WHERE since_launch GROUP BY band"),
        (7, "City with the most negative night margin per order", f"{A['Q7']} (Rs {A['Q7_table'][A['Q7']]:.2f}). All: {q7}", "SELECT city, avg(contribution) FROM fact WHERE since_launch AND is_night GROUP BY city ORDER BY 2"),
        (8, "Night repeat rate (2+ night orders)", f"{A['Q8']:.2f}% of {A['Q8_customers']:,} night customers", "SELECT avg((n >= 2)::int) FROM (SELECT customer_id, count(*) n FROM fact WHERE since_launch AND is_night GROUP BY 1)"),
        (9, "Refund rate (refunded GMV / GMV)", f"Night {A['Q9']['Night']:.2f}% &nbsp;|&nbsp; Day {A['Q9']['Day']:.2f}%", "SELECT band, sum(refund_gmv) / sum(gmv) FROM fact WHERE since_launch GROUP BY band"),
        (10, "Duplicate order rows removed", f"{A['Q10']:,}", "raw rows - rows after dedupe on order_id"),
        (11, "Raw rows with UTC timestamps", f"{A['Q11']:,}", "SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z'"),
        (12, "Night orders per assigned user, free delivery vs control, and % lift",
         f"Free {A['Q12']['per_user']['free_delivery']:.4f} &nbsp;|&nbsp; Control {A['Q12']['per_user']['control']:.4f} &nbsp;|&nbsp; <b>Lift {A['Q12']['lift_pct']:.2f}%</b>",
         "night orders by experiment_group / assigned users by group"),
    ]
    html = '<table class="qa"><tr><th>#</th><th>Question</th><th>Answer</th><th>Query</th></tr>'
    for n, q, a, sql in rows:
        html += f'<tr><td class="n">{n}</td><td>{q}</td><td class="a">{a}</td><td><code>{sql}</code></td></tr>'
    st.markdown(html + "</table>", unsafe_allow_html=True)

# ---------------------------------------------------------------- night vs day
with tabs[1]:
    g = f.groupby("band").agg(orders=("order_id", "size"), aov=("gmv", "mean"), margin=("contribution", "mean"),
                              on_time=("on_time", "mean"), refund=("refund_gmv", "sum"), gmv=("gmv", "sum")).reset_index()
    g["Refund rate %"] = 100 * g.refund / g.gmv; g["On-time %"] = 100 * g.on_time
    g = g.rename(columns={"band": "Band", "orders": "Orders", "aov": "AOV (Rs)", "margin": "Margin / order (Rs)"})
    st.dataframe(g[["Band", "Orders", "AOV (Rs)", "Margin / order (Rs)", "On-time %", "Refund rate %"]].round(2), hide_index=True, width="stretch")
    c1, c2 = st.columns(2)
    wf = f.groupby("band")[["net_revenue", "rider_cost", "packaging_cost", "night_store_cost", "contribution"]].mean().reset_index().melt("band")
    wf["variable"] = wf.variable.map({"net_revenue": "Net revenue", "rider_cost": "Rider", "packaging_cost": "Packaging", "night_store_cost": "Night store", "contribution": "Margin"})
    wf.loc[wf.variable.isin(["Rider", "Packaging", "Night store"]), "value"] *= -1
    fig = px.bar(wf, x="variable", y="value", color="band", barmode="group", color_discrete_map=BAND_COLORS, title="Where the money goes, per order (Rs)")
    fig.update_layout(**LAYOUT, xaxis_title=None, yaxis_title=None); c1.plotly_chart(fig, width="stretch")
    hb = f.groupby("hour").contribution.mean().reset_index()
    fig = px.bar(hb, x="hour", y="contribution", title="Margin per order by hour of day (IST)")
    fig.update_traces(marker_color=[NAVY if h < 4 else DAY for h in hb.hour]); fig.update_layout(**LAYOUT, xaxis_title="Hour", yaxis_title="Rs")
    c2.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- cities
with tabs[2]:
    cm = f.groupby("city").agg(orders=("order_id", "size"), net_gmv=("net_gmv", "sum"), aov=("gmv", "mean"),
                               margin=("contribution", "mean"), on_time=("on_time", "mean")).reset_index().sort_values("net_gmv", ascending=False)
    cm["net_gmv"] = cm.net_gmv / 1e6; cm["on_time"] *= 100
    cm.columns = ["City", "Orders", "Net GMV (Rs M)", "AOV (Rs)", "Margin / order (Rs)", "On-time %"]
    st.dataframe(cm.round(2), hide_index=True, width="stretch")
    nm = f[f.is_night].groupby("city").contribution.mean().reset_index()
    c1, c2 = st.columns(2)
    if not nm.empty:
        fig = px.bar(nm.sort_values("contribution"), x="contribution", y="city", orientation="h", title="Margin per night order by city (Rs)")
        fig.update_traces(marker_color=[RED if v < 0 else GREEN for v in nm.sort_values("contribution").contribution]); fig.update_layout(**LAYOUT, xaxis_title=None, yaxis_title=None)
        c1.plotly_chart(fig, width="stretch")
        sp = f[f.is_night].groupby(["city", "store_id", "date"]).size().reset_index(name="k").groupby("city").k.mean().reset_index()
        fig = px.bar(sp, x="city", y="k", title=f"Night orders per store-night (break-even about {be['breakeven_orders_per_store_night']:.0f})")
        fig.add_hline(y=be["breakeven_orders_per_store_night"], line_dash="dash", line_color=INK); fig.update_traces(marker_color=AMBER)
        fig.update_layout(**LAYOUT, xaxis_title=None, yaxis_title=None); c2.plotly_chart(fig, width="stretch")
    st.markdown("##### Drill down: city, then store, then hour")
    d1, d2 = st.columns(2)
    pick = d1.selectbox("City", sorted(f.city.unique()))
    sd = f[f.city == pick].groupby(["store_id", "band"]).agg(orders=("order_id", "size"), margin=("contribution", "mean")).reset_index()
    fig = px.bar(sd, x="store_id", y="margin", color="band", barmode="group", color_discrete_map=BAND_COLORS, title=f"{pick}: margin per order by store (Rs)")
    fig.update_layout(**LAYOUT, xaxis_title=None, yaxis_title=None); st.plotly_chart(fig, width="stretch")
    store = d2.selectbox("Store", sorted(f[f.city == pick].store_id.unique()))
    sh = f[f.store_id == store].groupby("hour").agg(orders=("order_id", "size"), margin=("contribution", "mean")).reset_index()
    fig = px.bar(sh, x="hour", y="orders", title=f"{store}: orders by hour (IST)"); fig.update_traces(marker_color=[NAVY if h < 4 else DAY for h in sh.hour])
    fig.update_layout(**LAYOUT, xaxis_title="Hour", yaxis_title=None); st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- weekly
with tabs[3]:
    wk = f.groupby(["week", "band"]).agg(orders=("order_id", "size"), margin=("contribution", "mean"), aov=("gmv", "mean")).reset_index()
    c1, c2 = st.columns(2)
    fig = px.line(wk, x="week", y="orders", color="band", markers=True, color_discrete_map=BAND_COLORS, title="Orders per week")
    fig.update_layout(**LAYOUT, xaxis_title="Week since launch", yaxis_title=None); c1.plotly_chart(fig, width="stretch")
    fig = px.line(wk, x="week", y="margin", color="band", markers=True, color_discrete_map=BAND_COLORS, title="Margin per order (Rs)")
    fig.update_layout(**LAYOUT, xaxis_title="Week since launch", yaxis_title=None); c2.plotly_chart(fig, width="stretch")
    wn = MG["weekly_night_orders"]; fw = MG["forecast_weeks"]
    xs = [int(k) for k in wn] + [int(k) for k in fw]
    fig = go.Figure()
    fig.add_bar(x=[int(k) for k in wn], y=list(wn.values()), name="Actual night orders", marker_color=NAVY)
    fig.add_bar(x=[int(k) for k in fw], y=[v["forecast"] for v in fw.values()], name="Forecast", marker_color=AMBER,
                error_y=dict(type="data", symmetric=False, array=[v["high"] - v["forecast"] for v in fw.values()], arrayminus=[v["forecast"] - v["low"] for v in fw.values()]))
    fig.update_layout(**LAYOUT, title="Night orders per week with 4-week forecast (weeks 9-12)", xaxis_title="Week since launch", yaxis_title=None)
    st.plotly_chart(fig, width="stretch")
    st.caption("Forecast: average of the last 4 weeks, flat because recent weeks show no trend. Backtest error about 5.5%.")

# ---------------------------------------------------------------- experiment
with tabs[4]:
    fq, cv, ad = EX["frequency_per_assigned_user"], EX["conversion"], EX["adjusted_effect"]
    vm = MG["exp_variable_margin"]
    e = st.columns(4)
    kpi(e[0], "Night orders per user", f"+{fq['rel_lift_pct']:.1f}%", f"CI {fq['rel_lift_ci'][0]:.1f}% to {fq['rel_lift_ci'][1]:.1f}%", "pos")
    kpi(e[1], "Users who order at night", f"{cv['diff_pp']:+.2f} pp", f"p = {cv['p']:.2f}, not significant")
    kpi(e[2], "Variable margin / user", f"Rs {vm['free_delivery']['var_per_user'] - vm['control']['var_per_user']:+.1f}", "free delivery vs control", "neg")
    kpi(e[3], "Week 8 lift", f"{EX['weekly'][-1]['lift_pct']:.1f}%", f"from +{EX['weekly'][0]['lift_pct']:.0f}% in week 1", "neg")
    st.write("")
    w = pd.DataFrame(EX["weekly"])
    c1, c2 = st.columns(2)
    fig = go.Figure()
    fig.add_scatter(x=w.wk, y=w.control, name="Control", mode="lines+markers", line=dict(color=DAY, width=3))
    fig.add_scatter(x=w.wk, y=w.free_delivery, name="Free delivery", mode="lines+markers", line=dict(color=NAVY, width=3))
    fig.update_layout(**LAYOUT, title="Night orders per assigned user, by week", xaxis_title="Week since launch", yaxis_title=None); c1.plotly_chart(fig, width="stretch")
    fig = px.bar(w, x="wk", y="lift_pct", title="Free-delivery lift by week (%): the novelty effect fades")
    fig.update_traces(marker_color=[GREEN if v > 5 else AMBER if v > 0 else RED for v in w.lift_pct]); fig.update_layout(**LAYOUT, xaxis_title="Week since launch", yaxis_title=None)
    c2.plotly_chart(fig, width="stretch")
    t = pd.DataFrame([
        ["Conversion (share with 1+ night order)", f"{100*cv['free']:.2f}%", f"{100*cv['control']:.2f}%", f"{cv['diff_pp']:+.2f} pp ({cv['ci_pp'][0]:+.2f} to {cv['ci_pp'][1]:+.2f})", f"{cv['p']:.2f}"],
        ["Frequency (night orders per user)", f"{fq['free']:.4f}", f"{fq['control']:.4f}", f"{fq['diff']:+.4f} ({fq['ci'][0]:+.4f} to {fq['ci'][1]:+.4f})", "<0.001"],
        ["AOV per night order (Rs)", f"{EX['aov']['free']:.1f}", f"{EX['aov']['control']:.1f}", f"{EX['aov']['diff']:+.2f} ({EX['aov']['ci'][0]:+.1f} to {EX['aov']['ci'][1]:+.1f})", f"{EX['aov']['p']:.2f}"],
        ["Margin per night order (Rs)", f"{EX['margin_per_order']['free']:.1f}", f"{EX['margin_per_order']['control']:.1f}", f"{EX['margin_per_order']['diff']:+.1f} ({EX['margin_per_order']['ci'][0]:+.1f} to {EX['margin_per_order']['ci'][1]:+.1f})", "<0.001"],
    ], columns=["Metric", "Free delivery", "Control", "Difference (95% CI)", "p-value"])
    st.dataframe(t, hide_index=True, width="stretch")
    st.markdown(f'<div class="card"><b>Randomisation:</b> group sizes {EX["group_sizes"]["free_delivery"]:,} vs {EX["group_sizes"]["control"]:,} (p = {EX["srm_p"]:.2f}), city mix balanced (p = {EX["city_balance_chi2_p"]:.2f}), pre-launch orders balanced (p = {EX["pre_orders_p"]:.2f}). '
                f'Account age differs by about 3 days (p = {EX["tenure_diff_p"]:.3f}); adjusting for it changes the effect from {ad["unadjusted_diff"]:+.4f} to {ad["free_delivery_coef"]:+.4f} orders per user, so it does not drive the result.</div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- data quality
with tabs[5]:
    st.markdown("#### From 340,249 raw rows to 316,981 clean delivered orders")
    steps = [("Raw rows", CL["raw_rows"]), ("Duplicates", -CL["duplicate_rows_removed"]), ("Test orders", -CL["test_rows_in_deduped"]),
             ("Refund rows (folded into orders)", -CL["refund_rows"]), ("Cancelled", -CL["cancelled_rows_removed"]), ("Clean delivered", CL["delivered_orders_clean"])]
    fig = go.Figure(go.Waterfall(x=[s[0] for s in steps], y=[s[1] for s in steps], measure=["absolute", "relative", "relative", "relative", "relative", "total"],
                                 text=[f"{s[1]:,}" for s in steps], textposition="outside", connector=dict(line=dict(color=DAY)),
                                 increasing=dict(marker=dict(color=GREEN)), decreasing=dict(marker=dict(color=RED)), totals=dict(marker=dict(color=NAVY))))
    fig.update_layout(**LAYOUT, showlegend=False, yaxis_title=None); st.plotly_chart(fig, width="stretch")
    issues = pd.DataFrame([
        ["Duplicate orders (same order_id twice)", f"{CL['duplicate_rows_removed']:,}", "Keep one row per order_id"],
        ["UTC timestamps mixed with IST (legacy_pos rows end in Z)", f"{CL['raw_rows_utc']:,}", "Add 5h30m; 17,710 rows change night/day bucket"],
        ["City spellings (Bombay, BLR, Gurgaon, Hyd ...)", f"{CL['city_rows_changed']:,}", f"{CL['city_spellings_before']} spellings mapped to {CL['city_spellings_after']} cities"],
        ["Test orders (C_TEST_QA)", f"{CL['test_rows_raw']}", "Dropped"],
        ["Refunds stored as negative -R rows", f"{CL['refund_rows']:,}", "Attached to the original order, so night refunds stay night"],
        ["Cancelled orders", f"{CL['cancelled_rows_removed']:,}", "Excluded (delivered only)"]], columns=["Issue", "Rows", "Fix"])
    st.dataframe(issues, hide_index=True, width="stretch")
