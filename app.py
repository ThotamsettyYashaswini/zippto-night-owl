"""Zippto Night Owl dashboard (Streamlit). Run: streamlit run app.py"""
import pandas as pd, numpy as np, streamlit as st, plotly.express as px

st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    o = pd.read_csv("data/orders_clean.csv.gz", parse_dates=["ts_ist", "date", "week_start"])
    o = o[o.since_launch].copy()                       # everything on this page is "since launch"
    o["week"] = ((o.date - pd.Timestamp("2026-09-28")).dt.days // 7 + 1)
    o["hour_band"] = pd.cut(o.hour, [-1, 3, 11, 17, 21, 23],
                            labels=["00-04 Night", "04-12 Morning", "12-18 Afternoon", "18-22 Evening", "22-24 Late"]).astype(str)
    o["experiment_group"] = o.experiment_group.fillna("unassigned")
    o["net_gmv"] = o.gmv - o.refund_gmv
    return o

o = load()
st.title("Zippto Night Owl: are late-night orders making or losing money?")
st.caption("Delivered, cleaned orders since launch (28 Sep to 22 Nov 2026, IST). Night = 00:00-04:00 IST. Margin = 22% x (GMV - discount) + delivery fee - rider - packaging - night store cost.")

with st.sidebar:
    st.header("Filters")
    cities = st.multiselect("City", sorted(o.city.unique()), default=sorted(o.city.unique()))
    bands = st.multiselect("Hour band", ["00-04 Night", "04-12 Morning", "12-18 Afternoon", "18-22 Evening", "22-24 Late"],
                           default=["00-04 Night", "04-12 Morning", "12-18 Afternoon", "18-22 Evening", "22-24 Late"])
    weeks = st.slider("Week since launch", 1, 8, (1, 8))
    groups = st.multiselect("Experiment group", sorted(o.experiment_group.unique()), default=sorted(o.experiment_group.unique()))

f = o[o.city.isin(cities) & o.hour_band.isin(bands) & o.week.between(*weeks) & o.experiment_group.isin(groups)]
if f.empty:
    st.warning("No orders match these filters."); st.stop()

def repeat_rate(d):
    c = d.groupby("customer_id").size()
    return 100 * (c >= 2).mean() if len(c) else np.nan

k = st.columns(6)
k[0].metric("Orders", f"{len(f):,}")
k[1].metric("GMV (Rs M)", f"{f.gmv.sum()/1e6:,.2f}")
k[2].metric("AOV (Rs)", f"{f.gmv.mean():,.0f}")
k[3].metric("Margin / order (Rs)", f"{f.contribution.mean():,.1f}")
k[4].metric("Repeat rate (2+ orders)", f"{repeat_rate(f):.1f}%")
k[5].metric("On-time %", f"{100*f.on_time.mean():.1f}%")

tab1, tab2, tab3, tab4 = st.tabs(["Night vs day", "By city and store (drill-down)", "Weekly trend", "Experiment"])

with tab1:
    g = f.groupby("band").agg(orders=("order_id", "size"), aov=("gmv", "mean"), margin=("contribution", "mean"),
                              on_time=("on_time", "mean"), refund=("refund_gmv", "sum"), gmv=("gmv", "sum")).reset_index()
    g["refund_rate_%"] = 100 * g.refund / g.gmv; g["on_time"] = 100 * g.on_time
    st.dataframe(g.drop(columns=["refund", "gmv"]).round(2), hide_index=True, width='stretch')
    c1, c2 = st.columns(2)
    wf = f.groupby("band")[["net_revenue", "rider_cost", "packaging_cost", "night_store_cost", "contribution"]].mean().reset_index().melt("band")
    c1.plotly_chart(px.bar(wf, x="variable", y="value", color="band", barmode="group", title="Per-order build-up (Rs)"), width='stretch')
    hb = f.groupby("hour").contribution.mean().reset_index()
    c2.plotly_chart(px.bar(hb, x="hour", y="contribution", title="Margin per order by hour (IST)"), width='stretch')

with tab2:
    cm = f.groupby("city").agg(orders=("order_id", "size"), net_gmv=("net_gmv", "sum"), aov=("gmv", "mean"),
                               margin=("contribution", "mean"), on_time=("on_time", "mean")).reset_index().sort_values("net_gmv", ascending=False)
    cm["on_time"] = 100 * cm.on_time
    st.dataframe(cm.round(2), hide_index=True, width='stretch')
    pick = st.selectbox("Drill into a city", sorted(f.city.unique()))
    sd = f[f.city == pick].groupby(["store_id", "band"]).agg(orders=("order_id", "size"), margin=("contribution", "mean")).reset_index()
    st.plotly_chart(px.bar(sd, x="store_id", y="margin", color="band", barmode="group", title=f"{pick}: margin per order by store (Rs)"), width='stretch')
    st.dataframe(sd.round(2), hide_index=True, width='stretch')

with tab3:
    wk = f.groupby(["week", "band"]).agg(orders=("order_id", "size"), margin=("contribution", "mean"), aov=("gmv", "mean")).reset_index()
    a, b = st.columns(2)
    a.plotly_chart(px.line(wk, x="week", y="orders", color="band", markers=True, title="Orders per week"), width='stretch')
    b.plotly_chart(px.line(wk, x="week", y="margin", color="band", markers=True, title="Margin per order (Rs)"), width='stretch')

with tab4:
    n = f[f.is_night & (f.experiment_group != "unassigned")]
    st.write("Night orders per week, free delivery vs control (all assigned users, unfiltered by group).")
    ng = o[o.is_night & o.experiment_group.isin(["free_delivery", "control"])]
    size = pd.read_csv("data/experiment_assignment.csv").experiment_group.value_counts().to_dict()  # assigned users per group
    w = ng.groupby(["week", "experiment_group"]).size().reset_index(name="n")
    w["orders_per_user"] = w.apply(lambda r: r.n / size[r.experiment_group], axis=1)
    st.plotly_chart(px.line(w, x="week", y="orders_per_user", color="experiment_group", markers=True,
                            title="Night orders per assigned user, by week (novelty effect: the gap closes)"), width='stretch')
    m = n.groupby("experiment_group").agg(orders=("order_id", "size"), aov=("gmv", "mean"), margin=("contribution", "mean"),
                                           fee=("delivery_fee", "mean")).reset_index()
    st.dataframe(m.round(2), hide_index=True, width='stretch')
