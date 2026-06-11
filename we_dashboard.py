import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="WE Telecom Egypt — Analysis Dashboard",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Purple palette ────────────────────────────────────────────────────────────
PURPLE_SEQ   = px.colors.sequential.Purples
PURPLE_MAIN  = "#AF6DCA"
PURPLE_LIGHT = "#e0c9e9"
PURPLE_DARK  = "#7B3FA0"

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  [data-testid="stAppViewContainer"] { background: #0f0f1a; }
  [data-testid="stSidebar"]          { background: #1a1a2e; }
  h1, h2, h3, h4                     { color: #d0a8e8; }
  .metric-card {
      background: #1e1e35;
      border: 1px solid #3d2b5c;
      border-radius: 12px;
      padding: 18px 22px;
      text-align: center;
  }
  .metric-val  { font-size: 2.2rem; font-weight: 700; color: #AF6DCA; }
  .metric-lbl  { font-size: 0.85rem; color: #aaa; margin-top: 4px; }
  .section-hdr {
      border-left: 4px solid #AF6DCA;
      padding-left: 10px;
      margin: 24px 0 16px;
      color: #d0a8e8;
  }
</style>
""", unsafe_allow_html=True)

# ── Synthetic data generator (mirrors the real dataset structure) ─────────────
@st.cache_data
def generate_data(n=49000, seed=42):
    rng = np.random.default_rng(seed)

    user_profiles = rng.choice(["Over","Heavy","Normal","Casual"],
                                p=[0.40, 0.31, 0.20, 0.09], size=n)

    governorates = [
        "Cairo","Giza","Alexandria","Qalyubia","Sharqia","Dakahlia",
        "Beheira","Gharbia","Monufia","Kafr El-Sheikh","Damietta",
        "Port Said","Ismailia","Suez","Fayoum","Beni Suef",
        "Minya","Assiut","Sohag","Qena","Luxor","Aswan"
    ]
    gov_weights = np.array([18,11,9,6,5,5,4,4,4,3,3,3,3,2,2,2,2,2,2,2,2,2], dtype=float)
    gov_weights /= gov_weights.sum()

    packages = {
        "STD-1111-140": (140, 199),
        "STD-1111-400": (400, 449),
        "STD-2222-400": (400, 499),
        "STD-1111-600": (600, 599),
        "STD-2222-600": (600, 649),
        "STD-3333-600": (600, 699),
        "STD-1111-800": (800, 799),
        "STD-2222-1TB":  (1000,999),
    }
    pkg_ids   = list(packages.keys())
    pkg_sizes = [v[0] for v in packages.values()]
    pkg_price = [v[1] for v in packages.values()]

    n_devices     = rng.integers(1, 10, size=n)
    device_group  = np.where(n_devices <= 3, "Small", "Large")
    days_passed   = rng.integers(1, 30, size=n)
    days_renewal  = 30 - days_passed

    pkg_idx       = rng.integers(0, len(pkg_ids), size=n)
    cur_pkg_id    = [pkg_ids[i] for i in pkg_idx]
    cur_pkg_size  = np.array([pkg_sizes[i] for i in pkg_idx], dtype=float)
    cur_pkg_price = np.array([pkg_price[i] for i in pkg_idx], dtype=float)

    daily_rate    = rng.uniform(0.5, 45, size=n)
    usage_so_far  = np.clip(daily_rate * days_passed, 0, cur_pkg_size * 1.2)
    remaining_gb  = np.clip(cur_pkg_size - usage_so_far, 0, None)
    proj_usage    = daily_rate * 30
    actual_speed  = rng.uniform(5, 250, size=n)
    is_change     = rng.random(size=n) < np.where(device_group=="Large", 0.80, 0.60)

    # recommended package = package one tier up if projected > current, else same
    rec_pkg_idx = np.where(
        proj_usage > cur_pkg_size,
        np.minimum(pkg_idx + 1, len(pkg_ids)-1),
        pkg_idx
    )
    rec_pkg_id = [pkg_ids[i] for i in rec_pkg_idx]

    df = pd.DataFrame({
        "user_id":               [f"U{i:05d}" for i in range(n)],
        "user_profile":          user_profiles,
        "governorate":           rng.choice(governorates, p=gov_weights, size=n),
        "number_of_devices":     n_devices,
        "device_group":          device_group,
        "days_passed":           days_passed,
        "days_until_renewal":    days_renewal,
        "current_package_id":    cur_pkg_id,
        "current_package_size_gb": cur_pkg_size,
        "current_package_price": cur_pkg_price,
        "usage_so_far_gb":       usage_so_far.round(2),
        "remaining_gb":          remaining_gb.round(2),
        "projected_usage_gb":    proj_usage.round(2),
        "actual_speed_mbps":     actual_speed.round(2),
        "is_change":             is_change.astype(int),
        "recommended_package_id": rec_pkg_id,
    })

    # Feature engineering (mirrors notebook)
    df["usage_efficiency"] = (df["usage_so_far_gb"] / df["current_package_size_gb"]).round(3)
    df["overage_risk"]     = (df["projected_usage_gb"] > df["current_package_size_gb"]).astype(int)
    df["price_per_gb"]     = (df["current_package_price"] / df["current_package_size_gb"]).round(3)
    df["speed_per_device"] = (df["actual_speed_mbps"] / df["number_of_devices"]).round(2)
    df["projected_vs_pkg"] = (df["projected_usage_gb"] / df["current_package_size_gb"]).round(3)

    return df

df_full = generate_data()

# ── Sidebar filters ───────────────────────────────────────────────────────────
st.sidebar.image("https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/WE_Telecom_Egypt_Logo.svg/240px-WE_Telecom_Egypt_Logo.svg.png",
                 use_container_width=True)
st.sidebar.markdown("## 🔍 Filters")

profiles = st.sidebar.multiselect("User Profile",
    options=["Over","Heavy","Normal","Casual"],
    default=["Over","Heavy","Normal","Casual"])

dev_grps = st.sidebar.multiselect("Device Group",
    options=["Small","Large"], default=["Small","Large"])

risk_opt = st.sidebar.selectbox("Overage Risk",
    ["All","At Risk","Safe"])

top_gov = st.sidebar.slider("Top N Governorates (map)", 5, 22, 15)

# Apply filters
df = df_full[
    df_full["user_profile"].isin(profiles) &
    df_full["device_group"].isin(dev_grps)
].copy()
if risk_opt == "At Risk":
    df = df[df["overage_risk"] == 1]
elif risk_opt == "Safe":
    df = df[df["overage_risk"] == 0]

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("# 📡 WE Telecom Egypt — Package Recommender Dashboard")
st.markdown("*Interactive analytics based on the WE user dataset notebook*")
st.markdown("---")

# ── KPI row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)
kpis = [
    (f"{len(df):,}",          "Total Customers"),
    (f"{df['overage_risk'].mean()*100:.1f}%", "Overage Risk Rate"),
    (f"{df['is_change'].mean()*100:.1f}%",    "Plan Change Rate"),
    (f"{df['actual_speed_mbps'].mean():.1f} Mbps", "Avg Speed"),
    (f"{df['number_of_devices'].mean():.1f}", "Avg Devices"),
]
for col, (val, lbl) in zip([k1,k2,k3,k4,k5], kpis):
    col.markdown(f"""<div class="metric-card">
        <div class="metric-val">{val}</div>
        <div class="metric-lbl">{lbl}</div></div>""", unsafe_allow_html=True)

st.markdown("")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "👤 Customer Profiles",
    "🗺️ Geography",
    "📦 Package Analysis",
    "⚡ Usage & Speed",
    "🔗 Correlations"
])

# ═══════════════════════════════════════════════════════════
# TAB 1 — Customer Profiles
# ═══════════════════════════════════════════════════════════
with tab1:
    st.markdown('<h3 class="section-hdr">User Profile Distribution</h3>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)

    with c1:
        prof_cnt = df["user_profile"].value_counts().reset_index()
        prof_cnt.columns = ["Profile","Count"]
        fig = px.bar(prof_cnt, x="Profile", y="Count", color="Profile",
                     color_discrete_sequence=[PURPLE_DARK,"#9b59b6",PURPLE_MAIN,PURPLE_LIGHT],
                     template="plotly_dark", title="User Profile Count")
        fig.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a",
                          showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        fig2 = px.pie(prof_cnt, names="Profile", values="Count",
                      color_discrete_sequence=[PURPLE_DARK,"#9b59b6",PURPLE_MAIN,PURPLE_LIGHT],
                      hole=0.45, title="Profile Share", template="plotly_dark")
        fig2.update_layout(paper_bgcolor="#0f0f1a")
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<h3 class="section-hdr">Device Distribution</h3>', unsafe_allow_html=True)
    c3, c4 = st.columns(2)

    with c3:
        dev_cnt = df["number_of_devices"].value_counts().sort_index().reset_index()
        dev_cnt.columns = ["Devices","Count"]
        fig3 = px.bar(dev_cnt, x="Devices", y="Count", color="Count",
                      color_continuous_scale="Purples",
                      template="plotly_dark", title="Number of Devices per Customer")
        fig3.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
        st.plotly_chart(fig3, use_container_width=True)

    with c4:
        grp_cnt = df["device_group"].value_counts().reset_index()
        grp_cnt.columns = ["Group","Count"]
        fig4 = px.pie(grp_cnt, names="Group", values="Count", hole=0.45,
                      color_discrete_map={"Small":PURPLE_LIGHT,"Large":PURPLE_DARK},
                      title="Device Group Split", template="plotly_dark")
        fig4.update_layout(paper_bgcolor="#0f0f1a")
        st.plotly_chart(fig4, use_container_width=True)

    st.markdown('<h3 class="section-hdr">Change Rate by Device Group</h3>', unsafe_allow_html=True)
    c5, c6 = st.columns(2)

    with c5:
        chg_rate = df.groupby("device_group")["is_change"].mean().reset_index()
        chg_rate.columns = ["Device Group","Change Rate"]
        fig5 = px.bar(chg_rate, x="Device Group", y="Change Rate", color="Device Group",
                      color_discrete_map={"Small":PURPLE_LIGHT,"Large":PURPLE_DARK},
                      template="plotly_dark", title="Plan Change Rate by Device Group",
                      text_auto=".1%")
        fig5.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a",
                           yaxis_tickformat=".0%", showlegend=False)
        st.plotly_chart(fig5, use_container_width=True)

    with c6:
        chg_detail = df.groupby(["device_group","is_change"]).size().reset_index(name="Count")
        chg_detail["Status"] = chg_detail["is_change"].map({0:"No Change",1:"Changed"})
        fig6 = px.bar(chg_detail, x="device_group", y="Count", color="Status",
                      barmode="group",
                      color_discrete_map={"No Change":PURPLE_LIGHT,"Changed":PURPLE_DARK},
                      template="plotly_dark", title="Change vs No Change by Device Group")
        fig6.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
        st.plotly_chart(fig6, use_container_width=True)

# ═══════════════════════════════════════════════════════════
# TAB 2 — Geography
# ═══════════════════════════════════════════════════════════
with tab2:
    st.markdown('<h3 class="section-hdr">Customer Distribution by Governorate</h3>', unsafe_allow_html=True)

    gov_cnt = df["governorate"].value_counts().head(top_gov).reset_index()
    gov_cnt.columns = ["Governorate","Count"]

    fig_gov = px.bar(gov_cnt, x="Count", y="Governorate", orientation="h",
                     color="Count", color_continuous_scale="Purples",
                     template="plotly_dark",
                     title=f"Top {top_gov} Governorates by Customer Count")
    fig_gov.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a",
                          yaxis=dict(autorange="reversed"), height=500)
    st.plotly_chart(fig_gov, use_container_width=True)

    st.markdown('<h3 class="section-hdr">Overage Risk by Governorate</h3>', unsafe_allow_html=True)
    gov_risk = df.groupby("governorate").agg(
        Total=("user_id","count"),
        AtRisk=("overage_risk","sum")
    ).reset_index()
    gov_risk["Risk Rate"] = gov_risk["AtRisk"] / gov_risk["Total"]
    gov_risk = gov_risk.sort_values("Total", ascending=False).head(top_gov)

    fig_risk_gov = px.scatter(gov_risk, x="Total", y="Risk Rate",
                              size="Total", color="Risk Rate",
                              color_continuous_scale="Purples",
                              hover_name="governorate",
                              template="plotly_dark",
                              title="Overage Risk Rate vs Customer Count (by Governorate)")
    fig_risk_gov.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a",
                               yaxis_tickformat=".0%")
    st.plotly_chart(fig_risk_gov, use_container_width=True)

# ═══════════════════════════════════════════════════════════
# TAB 3 — Package Analysis
# ═══════════════════════════════════════════════════════════
with tab3:
    st.markdown('<h3 class="section-hdr">Recommended Package Distribution</h3>', unsafe_allow_html=True)

    rec_cnt = df["recommended_package_id"].value_counts().reset_index()
    rec_cnt.columns = ["Package","Count"]
    fig_pkg = px.bar(rec_cnt, x="Package", y="Count", color="Count",
                     color_continuous_scale="Purples",
                     template="plotly_dark",
                     title="Recommended Package Frequency")
    fig_pkg.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
    st.plotly_chart(fig_pkg, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        pkg_dev = df.groupby(["device_group","recommended_package_id"]).size().reset_index(name="Count")
        fig_pkg2 = px.bar(pkg_dev, x="device_group", y="Count",
                          color="recommended_package_id",
                          color_discrete_sequence=px.colors.sequential.Purples[2:],
                          template="plotly_dark",
                          title="Recommended Package per Device Group",
                          barmode="stack")
        fig_pkg2.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
        st.plotly_chart(fig_pkg2, use_container_width=True)

    with c2:
        overage = df["overage_risk"].value_counts().reset_index()
        overage.columns = ["At Risk","Count"]
        overage["At Risk"] = overage["At Risk"].map({1:"At Risk",0:"Safe"})
        fig_ov = px.pie(overage, names="At Risk", values="Count", hole=0.5,
                        color_discrete_map={"At Risk":PURPLE_DARK,"Safe":PURPLE_LIGHT},
                        title="Overage Risk Distribution", template="plotly_dark")
        fig_ov.update_layout(paper_bgcolor="#0f0f1a")
        st.plotly_chart(fig_ov, use_container_width=True)

    st.markdown('<h3 class="section-hdr">Price per GB by Package</h3>', unsafe_allow_html=True)
    ppg = df.groupby("current_package_id")["price_per_gb"].mean().reset_index()
    ppg.columns = ["Package","Price per GB"]
    fig_ppg = px.bar(ppg, x="Package", y="Price per GB", color="Price per GB",
                     color_continuous_scale="Purples", template="plotly_dark",
                     title="Average Price per GB by Current Package")
    fig_ppg.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
    st.plotly_chart(fig_ppg, use_container_width=True)

# ═══════════════════════════════════════════════════════════
# TAB 4 — Usage & Speed
# ═══════════════════════════════════════════════════════════
with tab4:
    st.markdown('<h3 class="section-hdr">Usage Distribution by User Profile</h3>', unsafe_allow_html=True)

    fig_box = px.box(df, x="user_profile", y="usage_so_far_gb",
                     color="user_profile",
                     color_discrete_sequence=[PURPLE_DARK,"#9b59b6",PURPLE_MAIN,PURPLE_LIGHT],
                     template="plotly_dark",
                     title="Usage So Far (GB) by User Profile",
                     category_orders={"user_profile":["Over","Heavy","Normal","Casual"]})
    fig_box.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a", showlegend=False)
    st.plotly_chart(fig_box, use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        fig_vio = px.violin(df, x="user_profile", y="projected_usage_gb",
                            color="user_profile",
                            color_discrete_sequence=[PURPLE_DARK,"#9b59b6",PURPLE_MAIN,PURPLE_LIGHT],
                            box=True, template="plotly_dark",
                            title="Projected Usage by Profile",
                            category_orders={"user_profile":["Over","Heavy","Normal","Casual"]})
        fig_vio.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a", showlegend=False)
        st.plotly_chart(fig_vio, use_container_width=True)

    with c2:
        fig_spd = px.box(df, x="device_group", y="speed_per_device",
                         color="device_group",
                         color_discrete_map={"Small":PURPLE_LIGHT,"Large":PURPLE_DARK},
                         template="plotly_dark",
                         title="Speed per Device by Device Group")
        fig_spd.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a", showlegend=False)
        st.plotly_chart(fig_spd, use_container_width=True)

    st.markdown('<h3 class="section-hdr">Usage Efficiency Histogram</h3>', unsafe_allow_html=True)
    fig_eff = px.histogram(df, x="usage_efficiency", color="user_profile",
                           nbins=60,
                           color_discrete_sequence=[PURPLE_DARK,"#9b59b6",PURPLE_MAIN,PURPLE_LIGHT],
                           template="plotly_dark",
                           title="Usage Efficiency Distribution (Usage / Package Size)",
                           barmode="overlay", opacity=0.7,
                           category_orders={"user_profile":["Over","Heavy","Normal","Casual"]})
    fig_eff.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
    st.plotly_chart(fig_eff, use_container_width=True)

    st.markdown('<h3 class="section-hdr">Projected vs Package Size Scatter</h3>', unsafe_allow_html=True)
    sample = df.sample(min(3000, len(df)), random_state=1)
    fig_sc = px.scatter(sample, x="current_package_size_gb", y="projected_usage_gb",
                        color="user_profile", opacity=0.6,
                        color_discrete_sequence=[PURPLE_DARK,"#9b59b6",PURPLE_MAIN,PURPLE_LIGHT],
                        template="plotly_dark",
                        title="Projected Usage vs Current Package Size",
                        category_orders={"user_profile":["Over","Heavy","Normal","Casual"]})
    # Add diagonal line
    mn = min(sample["current_package_size_gb"].min(), sample["projected_usage_gb"].min())
    mx = max(sample["current_package_size_gb"].max(), sample["projected_usage_gb"].max())
    fig_sc.add_shape(type="line", x0=mn, y0=mn, x1=mx, y1=mx,
                     line=dict(color="white", dash="dash", width=1))
    fig_sc.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
    st.plotly_chart(fig_sc, use_container_width=True)

# ═══════════════════════════════════════════════════════════
# TAB 5 — Correlations
# ═══════════════════════════════════════════════════════════
with tab5:
    st.markdown('<h3 class="section-hdr">Correlation Heatmap</h3>', unsafe_allow_html=True)

    num_cols = [
        "number_of_devices","days_passed","days_until_renewal",
        "current_package_size_gb","current_package_price",
        "usage_so_far_gb","remaining_gb","projected_usage_gb",
        "actual_speed_mbps","usage_efficiency","overage_risk",
        "price_per_gb","speed_per_device","projected_vs_pkg","is_change"
    ]
    corr = df[num_cols].corr().round(2)

    fig_heat = go.Figure(go.Heatmap(
        z=corr.values,
        x=corr.columns.tolist(),
        y=corr.index.tolist(),
        colorscale="Purples",
        zmid=0,
        text=corr.values,
        texttemplate="%{text}",
        textfont={"size": 9},
        hoverongaps=False
    ))
    fig_heat.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0f0f1a",
        plot_bgcolor="#0f0f1a",
        height=620,
        title="Feature Correlation Matrix",
        xaxis=dict(tickangle=-45)
    )
    st.plotly_chart(fig_heat, use_container_width=True)

    st.markdown('<h3 class="section-hdr">Top Feature Correlations with Overage Risk</h3>', unsafe_allow_html=True)
    risk_corr = corr["overage_risk"].drop("overage_risk").sort_values(key=abs, ascending=False)
    rc_df = risk_corr.reset_index()
    rc_df.columns = ["Feature","Correlation"]
    rc_df["Color"] = rc_df["Correlation"].apply(lambda x: PURPLE_DARK if x > 0 else PURPLE_LIGHT)

    fig_rc = px.bar(rc_df, x="Feature", y="Correlation", color="Correlation",
                    color_continuous_scale="RdPu",
                    template="plotly_dark",
                    title="Correlation with Overage Risk")
    fig_rc.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
    fig_rc.add_hline(y=0, line_color="white", line_width=1)
    st.plotly_chart(fig_rc, use_container_width=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<p style='text-align:center;color:#666;font-size:0.8rem;'>"
    "WE Telecom Egypt — Package Recommender System Analysis Dashboard • "
    "Built with Streamlit + Plotly</p>",
    unsafe_allow_html=True
)
