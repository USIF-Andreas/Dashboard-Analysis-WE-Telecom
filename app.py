import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="WE Telecom Egypt — Enterprise Dashboard",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Purple & Corporate palette ────────────────────────────────────────────────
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

# ── تحديد مسار الملف المحلي ───────────────────────────────────────────────────
DATA_PATH = "we_customers_data.csv" 

@st.cache_data
def process_data(file_path):
    if file_path.endswith('.csv'):
        df = pd.read_csv(file_path)
    else:
        df = pd.read_excel(file_path)
        
    # تأمين وتوحيد نصوص الأعمدة لمنع الفراغات واختفاء الرسومات
    if 'user_profile' in df.columns:
        df['user_profile'] = df['user_profile'].astype(str).str.lower().str.strip()
    if 'device_group' in df.columns:
        df['device_group'] = df['device_group'].astype(str).str.lower().str.strip()
        
    # Feature engineering المتقدمة
    if 'overage_risk' not in df.columns and 'projected_usage_gb' in df.columns:
        df["overage_risk"] = (df["projected_usage_gb"] > df["current_package_size_gb"]).astype(int)
    if 'usage_efficiency' not in df.columns and 'usage_so_far_gb' in df.columns and 'current_package_size_gb' in df.columns:
        df["usage_efficiency"] = (df["usage_so_far_gb"] / df["current_package_size_gb"]).round(3)
    if 'price_per_gb' not in df.columns and 'current_package_price' in df.columns and 'current_package_size_gb' in df.columns:
        df["price_per_gb"] = (df["current_package_price"] / df["current_package_size_gb"]).round(3)
    if 'speed_per_device' not in df.columns and 'actual_speed_mbps' in df.columns and 'number_of_devices' in df.columns:
        df["speed_per_device"] = (df["actual_speed_mbps"] / df["number_of_devices"]).round(2)
    if 'speed_gap' not in df.columns and 'current_speed_mbps' in df.columns and 'actual_speed_mbps' in df.columns:
        df['speed_gap'] = df['current_speed_mbps'] - df['actual_speed_mbps']
        
    return df

# التحقق من الملف
if os.path.exists(DATA_PATH):
    df_full = process_data(DATA_PATH)
else:
    st.error(f"❌ لم يتم العثور على الملف في المسار: `{DATA_PATH}`")
    st.stop()

# ── Sidebar filters ───────────────────────────────────────────────────────────
st.sidebar.markdown("## 🔍 Filters")

profile_opts = ['over', 'heavy', 'normal', 'casual']
profiles = st.sidebar.multiselect("User Profile", options=profile_opts, default=profile_opts, format_func=lambda x: x.capitalize())

device_opts = ['small (1-4)', 'large (5-9)']
dev_grps = st.sidebar.multiselect("Device Group", options=device_opts, default=device_opts, format_func=lambda x: x.title())

risk_opt = st.sidebar.selectbox("Overage Risk", ["All", "At Risk", "Safe"])
top_gov = st.sidebar.slider("Top N Governorates", 5, 27, 10)

# تطبيق الفلاتر
df = df_full[df_full["user_profile"].isin(profiles) & df_full["device_group"].isin(dev_grps)].copy()
if risk_opt == "At Risk" and "overage_risk" in df.columns:
    df = df[df["overage_risk"] == 1]
elif risk_opt == "Safe" and "overage_risk" in df.columns:
    df = df[df["overage_risk"] == 0]

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("# 📡 WE Telecom Egypt — Enterprise Recommender Dashboard")
st.markdown("*Telecom Data Intelligence Engine & Recommender Insights*")
st.markdown("---")

# ── KPI row ───────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)
kpis = [
    (f"{len(df):,}", "Total Customers"),
    (f"{df['overage_risk'].mean()*100:.1f}%" if 'overage_risk' in df.columns else "N/A", "Overage Risk Rate"),
    (f"{df['is_change'].mean()*100:.1f}%" if 'is_change' in df.columns else "N/A", "Plan Change Rate"),
    (f"{df['actual_speed_mbps'].mean():.1f} Mbps" if 'actual_speed_mbps' in df.columns else "N/A", "Avg Speed"),
    (f"{df['speed_per_device'].mean():.1f} Mbps" if 'speed_per_device' in df.columns else "N/A", "Speed per Device"),
]
for col, (val, lbl) in zip([k1,k2,k3,k4,k5], kpis):
    col.markdown(f"""<div class="metric-card"><div class="metric-val">{val}</div><div class="metric-lbl">{lbl}</div></div>""", unsafe_allow_html=True)

st.markdown("")

# ── Tabs Creation ─────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
    "👤 Customer Profiles",
    "🗺️ Geography",
    "📦 Package Analysis",
    "⚡ Usage & Speed",
    "🔄 Package Migration",
    "⚠️ Risk & Heatmaps",
    "💰 Financial Impact",
    "🔗 Correlations"
])

# ==========================================
# TAB 1 — Customer Profiles
# ==========================================
with tab1:
    st.markdown('<h3 class="section-hdr">User Profile & Device Breakdown</h3>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    prof_cnt = df["user_profile"].value_counts().reindex(profiles, fill_value=0).reset_index()
    prof_cnt.columns = ["Profile", "Count"]
    prof_cnt["Profile"] = prof_cnt["Profile"].str.capitalize()

    with c1:
        fig = px.bar(prof_cnt, x="Profile", y="Count", color="Profile", color_discrete_sequence=[PURPLE_DARK, "#9b59b6", PURPLE_MAIN, PURPLE_LIGHT], template="plotly_dark")
        fig.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a", showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig2 = px.pie(prof_cnt, names="Profile", values="Count", hole=0.45, template="plotly_dark", color_discrete_sequence=[PURPLE_DARK, "#9b59b6", PURPLE_MAIN, PURPLE_LIGHT])
        fig2.update_layout(paper_bgcolor="#0f0f1a")
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown('<h3 class="section-hdr">سلوك الاستهلاك التراكمي</h3>', unsafe_allow_html=True)
    fig_sun = px.sunburst(df, path=['user_profile', 'current_package_size_gb'], color='user_profile', color_discrete_sequence=[PURPLE_DARK, "#9b59b6", PURPLE_MAIN, PURPLE_LIGHT], template="plotly_dark")
    fig_sun.update_layout(paper_bgcolor="#0f0f1a")
    st.plotly_chart(fig_sun, use_container_width=True)

# ==========================================
# TAB 2 — Geography
# ==========================================
with tab2:
    st.markdown('<h3 class="section-hdr">Customer Distribution by Governorate</h3>', unsafe_allow_html=True)
    gov_cnt = df["governorate"].value_counts().head(top_gov).reset_index()
    gov_cnt.columns = ["Governorate", "Count"]
    fig_gov = px.bar(gov_cnt, x="Count", y="Governorate", orientation="h", color="Count", color_continuous_scale="Purples", template="plotly_dark")
    fig_gov.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a", yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig_gov, use_container_width=True)

    st.markdown('<h3 class="section-hdr"> جودة وسرعة الخطوط حسب المحافظات</h3>', unsafe_allow_html=True)
    gov_speed = df.groupby('governorate')['actual_speed_mbps'].agg(['mean', 'std']).reset_index().sort_values(by='mean', ascending=False).head(top_gov)
    fig_gov_speed = px.bar(gov_speed, x='governorate', y='std', color='mean', color_continuous_scale="RdPu", template="plotly_dark", title="تشتت السرعة (الانحراف المعياري) مقابل متوسط السرعة لكل محافظة")
    fig_gov_speed.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
    st.plotly_chart(fig_gov_speed, use_container_width=True)

# ==========================================
# TAB 3 — Package Analysis
# ==========================================
with tab3:
    st.markdown('<h3 class="section-hdr">Recommended Package Frequencies</h3>', unsafe_allow_html=True)
    rec_cnt = df["recommended_package_id"].value_counts().reset_index()
    rec_cnt.columns = ["Package", "Count"]
    fig_pkg = px.bar(rec_cnt, x="Package", y="Count", color="Count", color_continuous_scale="Purples", template="plotly_dark")
    fig_pkg.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
    st.plotly_chart(fig_pkg, use_container_width=True)

# ==========================================
# TAB 4 — Usage & Speed
# ==========================================
with tab4:
    st.markdown('<h3 class="section-hdr">Usage & Profile Relationship</h3>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        fig_box = px.box(df, x="user_profile", y="usage_so_far_gb", color="user_profile", color_discrete_sequence=[PURPLE_DARK, "#9b59b6", PURPLE_MAIN, PURPLE_LIGHT], template="plotly_dark", category_orders={"user_profile": profiles})
        fig_box.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a", showlegend=False)
        st.plotly_chart(fig_box, use_container_width=True)
    with c2:
        fig_stack = go.Figure()
        for prof, color in zip(profiles, [PURPLE_DARK, "#9b59b6", PURPLE_MAIN, PURPLE_LIGHT]):
            counts = [df[(df['user_profile'] == prof) & (df['device_group'] == d_grp)].shape[0] for d_grp in dev_grps]
            fig_stack.add_trace(go.Bar(name=prof.capitalize(), x=[g.title() for g in dev_grps], y=counts, marker_color=color))
        fig_stack.update_layout(barmode='stack', template="plotly_dark", paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
        st.plotly_chart(fig_stack, use_container_width=True)

    if 'current_speed_mbps' in df.columns:
        st.markdown('<h3 class="section-hdr">تحليل الفجوة في السرعة المقابلة للباقة</h3>', unsafe_allow_html=True)
        speed_analysis = df.groupby('current_package_id')[['current_speed_mbps', 'actual_speed_mbps']].mean().reset_index()
        fig_speed = go.Figure()
        fig_speed.add_trace(go.Scatter(x=speed_analysis['current_package_id'], y=speed_analysis['current_speed_mbps'], name='Contracted Speed', line=dict(color=PURPLE_LIGHT, width=3, dash='dash')))
        fig_speed.add_trace(go.Scatter(x=speed_analysis['current_package_id'], y=speed_analysis['actual_speed_mbps'], name='Actual Speed', line=dict(color=PURPLE_DARK, width=4)))
        fig_speed.update_layout(template="plotly_dark", paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
        st.plotly_chart(fig_speed, use_container_width=True)

# ==========================================
# TAB 5 — Package Migration Flow
# ==========================================
with tab5:
    st.markdown('<h3 class="section-hdr">(Sankey Migration Flow)</h3>', unsafe_allow_html=True)
    
    current_pkgs = df['current_package_id'].astype(str).tolist()
    recom_pkgs = df['recommended_package_id'].astype(str).tolist()
    
    unique_nodes = list(set(current_pkgs + recom_pkgs))
    node_map = {node: i for i, node in enumerate(unique_nodes)}
    
    migration_dict = {}
    for c, r in zip(current_pkgs, recom_pkgs):
        pair = (node_map[c], node_map[r])
        migration_dict[pair] = migration_dict.get(pair, 0) + 1
        
    sources = [k[0] for k in migration_dict.keys()]
    targets = [k[1] for k in migration_dict.keys()]
    values = list(migration_dict.values())
    
    fig_sankey = go.Figure(data=[go.Sankey(
        node = dict(pad = 15, thickness = 20, line = dict(color = "black", width = 0.5), label = unique_nodes, color = PURPLE_MAIN),
        link = dict(source = sources, target = targets, value = values, color = "rgba(175, 109, 202, 0.3)")
    )])
    fig_sankey.update_layout(title_text="Current Package ➔ Recommended Package Flow", template="plotly_dark", paper_bgcolor="#0f0f1a", height=500)
    st.plotly_chart(fig_sankey, use_container_width=True)

# ==========================================
# TAB 6 — Risk & Heatmaps
# ==========================================
with tab6:
    st.markdown('<h3 class="section-hdr">(Overage Risk Heatmap Multi-Dim)</h3>', unsafe_allow_html=True)
    
    fig_density = px.density_heatmap(df, x="days_until_renewal", y="usage_efficiency", 
                                     nbinsx=15, nbinsy=15, color_continuous_scale="Purples",
                                     template="plotly_dark", title="Density Heatmap: Days until Renewal vs Usage Efficiency")
    fig_density.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
    st.plotly_chart(fig_density, use_container_width=True)
    
    st.markdown('<h3 class="section-hdr">📈 مرونة حساسية السعر للعميل (Price Sensitivity vs Change Behavior)</h3>', unsafe_allow_html=True)
    if 'price_per_gb' in df.columns:
        price_sens = df.groupby('current_package_id').agg({'price_per_gb':'mean', 'is_change':'mean'}).reset_index()
        fig_sens = px.line(price_sens, x='price_per_gb', y='is_change', markers=True, template="plotly_dark",
                           title="علاقة سعر الجيجا الفردية بنسبة رغبة العميل في تغيير الباقة", color_discrete_sequence=[PURPLE_MAIN])
        fig_sens.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
        st.plotly_chart(fig_sens, use_container_width=True)

# ==========================================
# TAB 7 — Financial Impact 
# ==========================================
with tab7:
    st.markdown('<h3 class="section-hdr">الأثر المالي المتوقع بعد التوصية بالباقات الجديدة</h3>', unsafe_allow_html=True)
    if 'current_package_price' in df.columns:
        df['revenue_flux'] = np.where(df['projected_usage_gb'] > df['current_package_size_gb'], 150, -50)
        df['revenue_flux'] = np.where(df['recommended_package_id'] == df['current_package_id'], 0, df['revenue_flux'])
        
        fin_df = df.groupby('user_profile')['revenue_flux'].sum().reset_index()
        fin_df['Status'] = fin_df['revenue_flux'].apply(lambda x: 'Net Gain (EGP)' if x >= 0 else 'Net Loss/Discount (EGP)')
        
        fig_fin = px.bar(fin_df, x='user_profile', y='revenue_flux', color='Status', color_discrete_map={'Net Gain (EGP)': '#2ecc71', 'Net Loss/Discount (EGP)': '#e74c3c'}, template="plotly_dark")
        fig_fin.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
        st.plotly_chart(fig_fin, use_container_width=True)

    st.markdown('<h3 class="section-hdr"> (الاستهلاك مقابل الأيام المتبقية)</h3>', unsafe_allow_html=True)
    if 'days_until_renewal' in df.columns and 'remaining_gb' in df.columns:
        sample_fin = df.sample(min(2000, len(df)), random_state=42)
        fig_risk_scatter = px.scatter(sample_fin, x="days_until_renewal", y="remaining_gb", color="user_profile", size="number_of_devices", color_discrete_sequence=[PURPLE_DARK, "#9b59b6", PURPLE_MAIN, PURPLE_LIGHT], template="plotly_dark")
        fig_risk_scatter.update_layout(paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a")
        st.plotly_chart(fig_risk_scatter, use_container_width=True)

# ==========================================
# TAB 8 — Correlations
# ==========================================
with tab8:
    st.markdown('<h3 class="section-hdr">Correlation Heatmap Matrix</h3>', unsafe_allow_html=True)
    all_num_cols = ["number_of_devices", "days_passed", "days_until_renewal", "current_package_size_gb", "current_package_price", "usage_so_far_gb", "remaining_gb", "projected_usage_gb", "actual_speed_mbps", "usage_efficiency", "overage_risk", "price_per_gb", "speed_per_device", "is_change"]
    num_cols = [col for col in all_num_cols if col in df.columns]

    if len(num_cols) > 1:
        corr = df[num_cols].corr().round(2)
        fig_heat = go.Figure(go.Heatmap(z=corr.values, x=corr.columns.tolist(), y=corr.index.tolist(), colorscale="Purples", text=corr.values, texttemplate="%{text}"))
        fig_heat.update_layout(template="plotly_dark", paper_bgcolor="#0f0f1a", plot_bgcolor="#0f0f1a", height=600)
        st.plotly_chart(fig_heat, use_container_width=True)
    else:
        st.warning("⚠️ لا توجد أعمدة رقمية كافية لحساب مصفوفة الارتباط.")

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("<p style='text-align:center;color:#666;font-size:0.8rem;'>WE Telecom Egypt — Advanced Analysis Dashboard • Built with Streamlit + Plotly</p>", unsafe_allow_html=True)