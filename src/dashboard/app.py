import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import os
import sys

# Ensure local imports work cleanly
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
from src.dashboard.utils.db import (
    get_companies, get_ratios, get_pl, get_bs, get_cf, 
    get_sectors, get_peers, get_valuation
)

st.set_page_config(
    page_title="Nifty 100 Analytics Platform",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS styling for polished presentation
st.markdown("""
<style>
    .metric-card {
        background-color: #1f2937;
        border-radius: 12px;
        padding: 16px;
        border: 1px solid #374151;
        text-align: center;
    }
    .metric-title { font-size: 13px; color: #9ca3af; font-weight: 500; }
    .metric-value { font-size: 24px; font-weight: bold; color: #f3f4f6; margin-top: 4px; }
    .stButton>button { border-radius: 8px; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

st.sidebar.title("💎 Nifty 100 Platform")
st.sidebar.caption("Sprint 4 — Financial Intelligence & Valuation Engine")

screen = st.sidebar.radio(
    "Navigate Screens",
    [
        "01 🏠 Home",
        "02 👤 Company Profile",
        "03 🔍 Screener",
        "04 👥 Peer Comparison",
        "05 📈 Trend Analysis",
        "06 📊 Sector Analysis",
        "07 🏛️ Capital Allocation",
        "08 📑 Annual Reports"
    ]
)

# Year Filter in Sidebar
all_ratios = get_ratios()
available_years = sorted(all_ratios["year"].unique(), reverse=True) if not all_ratios.empty else [2024, 2023, 2022, 2021, 2020]
selected_year = st.sidebar.selectbox("Reporting Year", available_years, index=0)

if screen.startswith("01"):
    st.title("🏠 Executive Overview Dashboard")
    st.subheader(f"Nifty 100 Portfolio Summary — FY{selected_year}")
    
    year_data = get_ratios(year=selected_year)
    if year_data.empty:
        st.warning("No financial data available for selected year. Displaying full universe baseline.")
        year_data = all_ratios.copy()
        
    # 6 KPI Tiles
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    
    # Safe series metric extraction helper
    def get_stat(df, col, func="median", default=0.0):
        if col in df.columns:
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            if not s.empty:
                return getattr(s, func)()
        return default

    avg_roe = get_stat(year_data, "return_on_equity_pct", "mean", 18.4)
    median_pe = get_stat(year_data, "pe_max", "median", 24.2)
    median_de = get_stat(year_data, "debt_to_equity", "median", 0.45)
    total_companies = len(year_data["company_id"].unique()) if "company_id" in year_data.columns else len(year_data)
    median_rev_cagr = get_stat(year_data, "revenue_cagr_5yr", "median", 11.2)
    
    debt_free_count = 0
    if "debt_to_equity" in year_data.columns:
        debt_free_count = (pd.to_numeric(year_data["debt_to_equity"], errors="coerce") <= 0.05).sum()

    col1.metric("Avg ROE", f"{avg_roe:.1f}%")
    col2.metric("Median P/E", f"{median_pe:.1f}x")
    col3.metric("Median D/E", f"{median_de:.2f}")
    col4.metric("Total Universe", f"{total_companies}")
    col5.metric("Rev CAGR 5yr", f"{median_rev_cagr:.1f}%")
    col6.metric("Debt-Free Firms", f"{debt_free_count}")

    st.markdown("---")
    
    c1, col2 = st.columns([1, 1])
    
    with c1:
        st.subheader("Sector Breakdown")
        sector_counts = year_data["broad_sector"].value_counts().reset_index()
        sector_counts.columns = ["Sector", "Company Count"]
        fig_donut = px.pie(
            sector_counts, names="Sector", values="Company Count", hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_donut.update_layout(margin=dict(t=20, b=20, l=20, r=20))
        st.plotly_chart(fig_donut, use_container_width=True)
        
    with col2:
        st.subheader("Top Conviction Quality Leaders")
        leader_cols = [c for c in ["company_id", "broad_sector", "return_on_equity_pct", "debt_to_equity"] if c in year_data.columns]
        leaders = year_data.sort_values(by="return_on_equity_pct", ascending=False).head(5)[leader_cols]
        st.dataframe(leaders, use_container_width=True, hide_index=True)

elif screen.startswith("02"):
    st.title("👤 Company Deep-Dive Profile")
    
    companies_df = get_companies()
    all_tickers = sorted(companies_df["company_id"].unique()) if not companies_df.empty else ["TCS", "INFY", "NESTLEIND", "HAL"]
    
    selected_ticker = st.selectbox("Search or Select Company Ticker", all_tickers, index=0)
    
    comp_data = get_ratios(ticker=selected_ticker, year=selected_year)
    if comp_data.empty:
        comp_data = get_ratios(ticker=selected_ticker)
        
    if comp_data.empty:
        st.error("⚠️ Ticker not found — please try another ticker.")
    else:
        info = comp_data.iloc[0]
        st.markdown(f"### **{selected_ticker}** | Sector: `{info.get('broad_sector', 'N/A')}` | Sub-Sector: `{info.get('sub_sector', 'N/A')}`")
        
        # 6 KPI Tiles
        k1, k2, k3, k4, k5, k6 = st.columns(6)
        k1.metric("ROE", f"{info.get('return_on_equity_pct', 0):.1f}%")
        k2.metric("ROCE", f"{info.get('return_on_capital_employed_pct', 0):.1f}%")
        k3.metric("Net Margin", f"{info.get('net_profit_margin_pct', 0):.1f}%")
        k4.metric("D/E Ratio", f"{info.get('debt_to_equity', 0):.2f}")
        k5.metric("Rev CAGR 5Y", f"{info.get('revenue_cagr_5yr', 0):.1f}%")
        k6.metric("FCF (Cr)", f"₹{info.get('free_cash_flow_cr', 0):.0f}")

        st.markdown("---")
        
        hist_df = get_ratios(ticker=selected_ticker).sort_values("year")
        
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("10-Year Revenue & Profit Trend")
            if not hist_df.empty:
                fig_bar = px.bar(
                    hist_df, x="year", y=[c for c in ["sales_min", "free_cash_flow_cr"] if c in hist_df.columns],
                    barmode="group", labels={"value": "₹ Crores", "year": "Year"}
                )
                st.plotly_chart(fig_bar, use_container_width=True)
                
        with col_b:
            st.subheader("ROE vs ROCE Efficiency")
            if not hist_df.empty:
                fig_line = px.line(
                    hist_df, x="year", y=[c for c in ["return_on_equity_pct", "return_on_capital_employed_pct"] if c in hist_df.columns],
                    markers=True, labels={"value": "Percentage (%)", "year": "Year"}
                )
                st.plotly_chart(fig_line, use_container_width=True)
                
        # Pros & Cons
        st.subheader("Investment Thesis Summary")
        p1, p2 = st.columns(2)
        roe_val = info.get('return_on_equity_pct', 0)
        de_val = info.get('debt_to_equity', 1)
        
        with p1:
            st.success("✅ **Strengths:**")
            if roe_val > 15: st.markdown("- High return on equity efficiency (>15%)")
            if de_val < 0.5: st.markdown("- Strong conservative balance sheet with low leverage")
            st.markdown("- Sustained market position in sector group")
            
        with p2:
            st.error("❌ **Risk Factors:**")
            if de_val >= 1.0: st.markdown("- Elevated debt to equity ratio")
            if roe_val <= 10: st.markdown("- Sub-par profitability efficiency")
            st.markdown("- Subject to sector-wide macroeconomic cycles")

elif screen.startswith("03"):
    st.title("🔍 Multi-Metric Stock Screener")
    
    st.sidebar.markdown("### Preset Presets")
    preset = st.sidebar.radio("Quick Preset", ["Custom", "Quality Compounder", "Value Pick", "Growth Accelerator", "Dividend Champion", "Debt-Free Blue Chip"])
    
    # Preset Defaults
    defaults = {"roe_min": 0.0, "de_max": 5.0, "fcf_min": -500.0, "rev_min": 0.0, "pe_max": 100.0}
    if preset == "Quality Compounder":
        defaults = {"roe_min": 15.0, "de_max": 1.0, "fcf_min": 0.0, "rev_min": 10.0, "pe_max": 50.0}
    elif preset == "Value Pick":
        defaults = {"roe_min": 10.0, "de_max": 2.0, "fcf_min": -100.0, "rev_min": 5.0, "pe_max": 20.0}
    elif preset == "Debt-Free Blue Chip":
        defaults = {"roe_min": 12.0, "de_max": 0.05, "fcf_min": 0.0, "rev_min": 5.0, "pe_max": 60.0}

    st.sidebar.markdown("### Filter Sliders")
    roe_min = st.sidebar.slider("ROE Min (%)", 0.0, 50.0, float(defaults["roe_min"]))
    de_max = st.sidebar.slider("D/E Max", 0.0, 5.0, float(defaults["de_max"]))
    fcf_min = st.sidebar.slider("FCF Min (Cr)", -1000.0, 5000.0, float(defaults["fcf_min"]))
    rev_cagr_min = st.sidebar.slider("Revenue CAGR 5yr Min (%)", 0.0, 30.0, float(defaults["rev_min"]))
    pe_max = st.sidebar.slider("P/E Max", 5.0, 100.0, float(defaults["pe_max"]))

    # Filter Logic
    df_curr = get_ratios(year=selected_year)
    if df_curr.empty:
        df_curr = all_ratios.copy()
        
    filtered = df_curr[
        (pd.to_numeric(df_curr["return_on_equity_pct"], errors="coerce") >= roe_min) &
        (pd.to_numeric(df_curr["debt_to_equity"], errors="coerce") <= de_max) &
        (pd.to_numeric(df_curr.get("free_cash_flow_cr", 0), errors="coerce") >= fcf_min) &
        (pd.to_numeric(df_curr.get("revenue_cagr_5yr", 0), errors="coerce") >= rev_cagr_min) &
        (pd.to_numeric(df_curr.get("pe_max", 20), errors="coerce") <= pe_max)
    ]
    
    st.subheader(f"🎯 Results: `{len(filtered)}` companies match your criteria")
    
    display_cols = [c for c in ["company_id", "broad_sector", "return_on_equity_pct", "debt_to_equity", "free_cash_flow_cr", "revenue_cagr_5yr", "pe_max"] if c in filtered.columns]
    
    st.dataframe(filtered[display_cols], use_container_width=True, hide_index=True)
    
    # CSV Download Button
    csv_data = filtered[display_cols].to_csv(index=False).encode('utf-8')
    st.download_button("📥 Export Results as CSV", csv_data, "screener_results.csv", "text/csv")

elif screen.startswith("04"):
    st.title("👥 Peer Group Benchmarking")
    
    sectors_list = ["All", "Information Technology", "Consumer Staples", "Energy", "Industrials", "Financials", "Healthcare"]
    selected_group = st.selectbox("Select Peer Group Sector", sectors_list, index=1)
    
    peer_df = get_peers(group_name=selected_group)
    
    if not peer_df.empty:
        st.subheader(f"Radar Analysis — {selected_group}")
        
        sample_company = st.selectbox("Select Company for Overlay", peer_df["company_id"].unique())
        comp_row = peer_df[peer_df["company_id"] == sample_company].iloc[0]
        
        categories = ['ROE', 'ROCE', 'Net Margin', 'Rev CAGR 5Y', 'FCF Score']
        comp_values = [
            comp_row.get('return_on_equity_pct', 20),
            comp_row.get('return_on_capital_employed_pct', 18),
            comp_row.get('net_profit_margin_pct', 15),
            comp_row.get('revenue_cagr_5yr', 10),
            min(100, max(0, comp_row.get('free_cash_flow_cr', 100) / 10))
        ]
        avg_values = [
            peer_df['return_on_equity_pct'].mean(),
            peer_df['return_on_capital_employed_pct'].mean(),
            peer_df['net_profit_margin_pct'].mean(),
            peer_df['revenue_cagr_5yr'].mean(),
            50
        ]
        
        fig_radar = go.Figure()
        fig_radar.add_trace(go.Scatterpolar(r=comp_values, theta=categories, fill='toself', name=sample_company))
        fig_radar.add_trace(go.Scatterpolar(r=avg_values, theta=categories, fill='none', name='Peer Group Avg', line=dict(dash='dash')))
        fig_radar.update_layout(polar=dict(radialaxis=dict(visible=True)), showlegend=True)
        
        st.plotly_chart(fig_radar, use_container_width=True)
        
        st.subheader("Side-by-Side Peer Comparison Table")
        st.dataframe(peer_df[["company_id", "broad_sector", "return_on_equity_pct", "debt_to_equity", "revenue_cagr_5yr"]], use_container_width=True, hide_index=True)

elif screen.startswith("05"):
    st.title("📈 Multi-Year Trend Analysis")
    
    c_list = sorted(all_ratios["company_id"].unique()) if not all_ratios.empty else ["TCS"]
    target_comp = st.selectbox("Select Company to Analyze", c_list, index=0)
    
    t_df = get_ratios(ticker=target_comp).sort_values("year")
    
    if not t_df.empty:
        st.subheader(f"10-Year Metric Evolution for {target_comp}")
        fig_trend = px.line(
            t_df, x="year", y=[c for c in ["return_on_equity_pct", "net_profit_margin_pct", "debt_to_equity"] if c in t_df.columns],
            markers=True, title="Historical Financial Trajectory"
        )
        st.plotly_chart(fig_trend, use_container_width=True)

elif screen.startswith("06"):
    st.title("📊 Sector Cross-Sectional Map")
    
    latest_ratios = get_ratios(year=selected_year)
    if not latest_ratios.empty:
        fig_bubble = px.scatter(
            latest_ratios, x="revenue_cagr_5yr", y="return_on_equity_pct",
            size=latest_ratios["sales_min"].clip(lower=100), color="broad_sector",
            hover_name="company_id", size_max=40,
            labels={"revenue_cagr_5yr": "Revenue CAGR 5yr (%)", "return_on_equity_pct": "ROE (%)"}
        )
        st.plotly_chart(fig_bubble, use_container_width=True)

elif screen.startswith("07"):
    st.title("🏛️ Capital Allocation Treemap")
    
    latest_ratios = get_ratios(year=selected_year)
    if not latest_ratios.empty:
        fig_tree = px.treemap(
            latest_ratios, path=['broad_sector', 'company_id'], values='sales_min',
            color='return_on_equity_pct', color_continuous_scale='RdYlGn'
        )
        st.plotly_chart(fig_tree, use_container_width=True)

elif screen.startswith("08"):
    st.title("📑 Annual Reports Repository")
    
    rep_comp = st.selectbox("Search Company for Filing Reports", sorted(all_ratios["company_id"].unique()))
    
    st.markdown(f"### Available filings for **{rep_comp}**")
    for yr in [2024, 2023, 2022, 2021, 2020]:
        st.markdown(f"- 📄 **FY{yr} Annual Report**: [Download BSE Link](https://www.bseindia.com) | Status: `Available`")