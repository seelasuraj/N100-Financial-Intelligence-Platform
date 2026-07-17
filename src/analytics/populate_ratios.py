import sqlite3
import pandas as pd
import numpy as np
import os
import re

DB_PATH = "db/nifty100.db"

def get_matching_col(cols, target):
    for c in cols:
        if c.strip().lower() == target.lower():
            return c
    return target

def load_financial_data():
    conn = sqlite3.connect(DB_PATH)
    
    pl_cols = [r[1] for r in conn.execute("PRAGMA table_info(profitandloss);").fetchall()]
    bs_cols = [r[1] for r in conn.execute("PRAGMA table_info(balancesheet);").fetchall()]
    cf_cols = [r[1] for r in conn.execute("PRAGMA table_info(cashflow);").fetchall()]
    s_cols =  [r[1] for r in conn.execute("PRAGMA table_info(sectors);").fetchall()]
    
    pl_id = get_matching_col(pl_cols, "company_id")
    bs_id = get_matching_col(bs_cols, "company_id")
    cf_id = get_matching_col(cf_cols, "company_id")
    s_id =  get_matching_col(s_cols, "company_id")
    
    pl_year = get_matching_col(pl_cols, "year")
    bs_year = get_matching_col(bs_cols, "year")
    cf_year = get_matching_col(cf_cols, "year")
    
    query = f"""
    SELECT 
        pl.{pl_id} AS company_id,
        pl.{pl_year} AS year,
        s.broad_sector,
        pl.sales,
        pl.operating_profit,
        pl.opm_percentage,
        pl.net_profit,
        bs.equity_capital,
        bs.reserves,
        bs.borrowings,
        bs.total_assets,
        cf.operating_activity,
        cf.investing_activity,
        cf.financing_activity
    FROM profitandloss pl
    JOIN balancesheet bs ON pl.{pl_id} = bs.{bs_id} AND pl.{pl_year} = bs.{bs_year}
    JOIN cashflow cf ON pl.{pl_id} = cf.{cf_id} AND pl.{pl_year} = cf.{cf_year}
    JOIN sectors s ON pl.{pl_id} = s.{s_id}
    ORDER BY pl.{pl_id}, pl.{pl_year} ASC;
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def extract_year(val):
    """Extracts a 4-digit integer year from string layouts like 'Dec 2012'."""
    if pd.isna(val):
        return None
    s = str(val).strip()
    match = re.search(r'\d{4}', s)
    return int(match.group(0)) if match else None

def run_pipeline():
    print("🚀 Starting Smart Sprint 2 Day 12 Database Population Pipeline...")
    
    from ratios import financial_ratio_engine
    from cagr import calculate_cagr
    from cashflow_kpis import compute_cashflow_kpis, classify_capital_allocation
    
    df = load_financial_data()
    
    # Clean the year fields instantly
    df["clean_year"] = df["year"].apply(extract_year)
    df = df.dropna(subset=["clean_year"])
    df["clean_year"] = df["clean_year"].astype(int)
    
    print(f"📊 Loaded {len(df)} company-year records ready for processing.")
    
    processed_rows = []
    capital_allocations = []

    for company_id, group in df.groupby("company_id"):
        group = group.sort_values("clean_year")
        
        for idx, row in group.iterrows():
            current_year = int(row["clean_year"])
            
            base_ratios = financial_ratio_engine(row)
            cf_kpis = compute_cashflow_kpis(row)
            
            pattern = classify_capital_allocation(
                row["operating_activity"], row["investing_activity"], row["financing_activity"]
            )
            capital_allocations.append({
                "company_id": company_id,
                "year": current_year,
                "pattern_label": pattern
            })
            
            past_5_years = group[group["clean_year"] == (current_year - 5)]
            revenue_cagr_5yr = None
            pat_cagr_5yr = None
            
            if not past_5_years.empty:
                start_row = past_5_years.iloc[0]
                revenue_cagr_5yr, _ = calculate_cagr(start_row["sales"], row["sales"], 5)
                pat_cagr_5yr, _ = calculate_cagr(start_row["net_profit"], row["net_profit"], 5)
            
            final_record = {
                "company_id": company_id,
                "year": current_year,
                "net_profit_margin_pct": base_ratios["net_profit_margin_pct"],
                "operating_profit_margin_pct": base_ratios["operating_profit_margin_pct"],
                "return_on_equity_pct": base_ratios["return_on_equity_pct"],
                "debt_to_equity": base_ratios["debt_to_equity"],
                "interest_coverage": base_ratios["interest_coverage"],
                "asset_turnover": base_ratios["asset_turnover"],
                "free_cash_flow_cr": cf_kpis["free_cash_flow"],
                "capex_cr": cf_kpis["capex_intensity_pct"],
                "revenue_cagr_5yr": revenue_cagr_5yr,
                "pat_cagr_5yr": pat_cagr_5yr,
                "composite_quality_score": 75
            }
            processed_rows.append(final_record)

    ratios_df = pd.DataFrame(processed_rows)
    allocation_df = pd.DataFrame(capital_allocations)
    
    os.makedirs("output", exist_ok=True)
    allocation_df.to_csv("output/capital_allocation.csv", index=False)
    
    conn = sqlite3.connect(DB_PATH)
    ratios_df.to_sql("financial_ratios", conn, if_exists="replace", index=False)
    
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM financial_ratios;")
    final_count = cursor.fetchone()[0]
    conn.close()
    
    print(f"\n✅ Success! Generated financial_ratios rows: {final_count}")

if __name__ == "__main__":
    run_pipeline()
