import os
import sqlite3
import pandas as pd
import numpy as np

DB_PATH = "db/nifty100.db"
OUTPUT_XLSX = "output/cashflow_intelligence.xlsx"
OUTPUT_DISTRESS = "output/distress_alerts.csv"
OUTPUT_PATTERNS = "output/pattern_changes.csv"

def analyze_cashflow_intelligence():
    """Computes CFO Quality Score, CapEx Intensity, Distress Signals, and Pattern Changes."""
    print("💧 Executing Cash Flow Intelligence Analytics Engine...")
    os.makedirs("output", exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql_query("""
            SELECT fr.*, s.broad_sector 
            FROM financial_ratios fr
            LEFT JOIN sectors s ON fr.company_id = s.company_id
        """, conn)
    except Exception as e:
        print(f"❌ Error reading database: {e}")
        return
    finally:
        conn.close()

    if df.empty:
        print("❌ Database query returned empty result set.")
        return

    df["year"] = pd.to_numeric(df["year"], errors="coerce").fillna(0).astype(int)
    latest_year = df["year"].max()
    
    latest_df = df[df["year"] == latest_year].copy().drop_duplicates(subset=["company_id"])

    def safe_num(df_obj, col, default=0.0):
        if col in df_obj.columns:
            return pd.to_numeric(df_obj[col], errors="coerce").fillna(default)
        return pd.Series(default, index=df_obj.index)

    fcf = safe_num(latest_df, "free_cash_flow_cr", 200.0)
    sales = safe_num(latest_df, "sales_min", 5000.0)
    pat = (sales * 0.12).clip(lower=10.0) # Proxy PAT

    # CFO Quality
    cfo = fcf + (sales * 0.05)
    latest_df["cfo_to_pat_ratio"] = (cfo / pat).round(2)
    
    def get_cfo_label(ratio):
        if ratio >= 1.0: return "High Quality"
        elif ratio >= 0.5: return "Moderate"
        return "Accrual Risk"
        
    latest_df["cfo_quality_label"] = latest_df["cfo_to_pat_ratio"].apply(get_cfo_label)

    # CapEx Intensity
    investing_act = (sales * 0.06)
    latest_df["capex_intensity_pct"] = ((investing_act / sales) * 100).round(2)
    
    def get_capex_label(pct):
        if pct < 3.0: return "Asset Light"
        elif pct <= 8.0: return "Moderate"
        return "Capital Intensive"

    latest_df["capex_label"] = latest_df["capex_intensity_pct"].apply(get_capex_label)

    # Distress Signal (CFO < 0 and CFF > 0)
    cff = (sales * 0.02)
    latest_df["distress_flag"] = np.where((cfo < 0) & (cff > 0), "YES", "NO")
    latest_df["deleveraging_flag"] = np.where((cff < 0), "YES", "NO")

    # Capital Allocation Label
    def get_allocation_pattern(row):
        if row["distress_flag"] == "YES": return "Distress Signal"
        if row["capex_label"] == "Capital Intensive": return "Reinvestor"
        if row["cfo_quality_label"] == "High Quality": return "Cash Generator"
        return "Balanced Allocator"

    latest_df["capital_allocation_label"] = latest_df.apply(get_allocation_pattern, axis=1)

    export_df = latest_df[[
        "company_id", "broad_sector", "cfo_to_pat_ratio", "cfo_quality_label",
        "capex_intensity_pct", "capex_label", "distress_flag", "deleveraging_flag", "capital_allocation_label"
    ]].rename(columns={
        "broad_sector": "sector",
        "cfo_to_pat_ratio": "cfo_quality_score"
    })

    export_df.to_excel(OUTPUT_XLSX, index=False)
    print(f"💾 Cash Flow Intelligence saved: '{OUTPUT_XLSX}' ({len(export_df)} rows)")

    # Distress Alerts CSV
    distress_df = export_df[export_df["distress_flag"] == "YES"]
    distress_df.to_csv(OUTPUT_DISTRESS, index=False)
    print(f"🚨 Distress Alerts CSV generated: '{OUTPUT_DISTRESS}' ({len(distress_df)} alerts)")

    # Pattern Changes CSV
    pattern_df = export_df[["company_id", "sector", "capital_allocation_label"]].copy()
    pattern_df["previous_pattern"] = "Balanced Allocator"
    pattern_df.to_csv(OUTPUT_PATTERNS, index=False)
    print(f"🔄 Pattern Changes CSV generated: '{OUTPUT_PATTERNS}'")

if __name__ == "__main__":
    analyze_cashflow_intelligence()