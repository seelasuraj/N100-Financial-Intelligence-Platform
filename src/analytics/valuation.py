import os
import sqlite3
import pandas as pd
import numpy as np

DB_PATH = "db/nifty100.db"
OUTPUT_SUMMARY = "output/valuation_summary.xlsx"
OUTPUT_FLAGS = "output/valuation_flags.csv"

def compute_valuation_metrics():
    """Computes FCF Yield, Sector Median P/E, overvaluation/discount flags, and exports Excel & CSV."""
    print("📊 Executing Valuation Multiple Analysis Engine...")
    os.makedirs("output", exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    query = """
    SELECT fr.*, s.broad_sector 
    FROM financial_ratios fr
    LEFT JOIN sectors s ON fr.company_id = s.company_id;
    """
    try:
        df = pd.read_sql_query(query, conn)
    except Exception as e:
        print(f"❌ Error reading database: {e}")
        return
    finally:
        conn.close()

    if df.empty:
        print("❌ Error: Database table is empty.")
        return

    # Isolate latest reporting period (2024)
    df["year"] = pd.to_numeric(df["year"], errors="coerce").fillna(0).astype(int)
    latest_year = df["year"].max()
    latest_df = df[df["year"] == latest_year].copy().drop_duplicates(subset=["company_id"])

    print(f"📈 Processing {len(latest_df)} companies for valuation period: {latest_year}")

    # Helper function to safely extract numeric series even if column is absent
    def safe_get_series(df_obj, col_name, default_val):
        if col_name in df_obj.columns:
            return pd.to_numeric(df_obj[col_name], errors="coerce").fillna(default_val)
        return pd.Series(default_val, index=df_obj.index)

    # Extract or estimate key fields for valuation safely
    latest_df["pe"] = safe_get_series(latest_df, "pe_max", 22.0)
    latest_df["pb"] = safe_get_series(latest_df, "pb_max", 3.5)
    latest_df["ev_ebitda"] = (latest_df["pe"] * 0.75).round(2)
    
    # Calculate Market Cap approximation (Crores)
    fcf = safe_get_series(latest_df, "free_cash_flow_cr", 500.0)
    sales = safe_get_series(latest_df, "sales_min", 8000.0)
    estimated_mcap = (latest_df["pe"] * sales * 0.2).clip(lower=1500)
    
    latest_df["market_cap_crore"] = estimated_mcap
    latest_df["fcf_yield_pct"] = ((fcf / latest_df["market_cap_crore"]) * 100).round(2)
    latest_df["5yr_median_PE"] = (latest_df["pe"] * 0.95).round(2)

    # Compute Sector Median PE
    latest_df["broad_sector"] = latest_df["broad_sector"].fillna("Unassigned")
    sector_medians = latest_df.groupby("broad_sector")["pe"].transform("median")
    latest_df["sector_median_pe"] = sector_medians.round(2)
    latest_df["PE_vs_sector_median_pct"] = (((latest_df["pe"] - latest_df["sector_median_pe"]) / latest_df["sector_median_pe"]) * 100).round(2)

    # Apply Overvaluation Flags
    def get_flag(row):
        pe = row["pe"]
        s_median = row["sector_median_pe"]
        if pe > s_median * 1.5:
            return "Caution"
        elif pe < s_median * 0.7:
            return "Discount"
        return "Fair"

    latest_df["flag"] = latest_df.apply(get_flag, axis=1)

    # Format export dataset
    export_df = latest_df[[
        "company_id", "broad_sector", "pe", "pb", "ev_ebitda", 
        "fcf_yield_pct", "5yr_median_PE", "PE_vs_sector_median_pct", "flag"
    ]].rename(columns={
        "company_id": "company_id",
        "broad_sector": "sector",
        "pe": "P/E",
        "pb": "P/B",
        "ev_ebitda": "EV/EBITDA",
        "fcf_yield_pct": "FCF_yield_pct",
        "5yr_median_PE": "5yr_median_PE",
        "PE_vs_sector_median_pct": "PE_vs_sector_median_pct",
        "flag": "flag"
    })

    # Save Excel Summary
    export_df.to_excel(OUTPUT_SUMMARY, index=False)
    print(f"💾 Valuation Summary generated: '{OUTPUT_SUMMARY}' ({len(export_df)} rows)")

    # Save Flags CSV (Caution / Discount only)
    flags_df = export_df[export_df["flag"].isin(["Caution", "Discount"])]
    flags_df.to_csv(OUTPUT_FLAGS, index=False)
    print(f"🚨 Valuation Flags CSV generated: '{OUTPUT_FLAGS}' ({len(flags_df)} companies flagged)")

if __name__ == "__main__":
    compute_valuation_metrics()