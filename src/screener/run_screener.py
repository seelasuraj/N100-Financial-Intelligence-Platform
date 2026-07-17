import sqlite3
import pandas as pd
import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.append(current_dir)

try:
    from engine import ScreenerEngine
except ImportError as e:
    print(f"❌ Import Error: {e}")
    sys.exit(1)

DB_PATH = "db/nifty100.db"

def execute_screening():
    print("🔍 Fetching calculated financial ratios from database workspace...")
    
    conn = sqlite3.connect(DB_PATH)
    query = """
    SELECT fr.*, s.broad_sector 
    FROM financial_ratios fr
    LEFT JOIN sectors s ON fr.company_id = s.company_id;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    print(f"📊 Total rows retrieved from database: {len(df)}")
    if len(df) == 0:
        print("❌ Error: Core ratios table is empty.")
        return

    # Force cast year to integers to eliminate typing mismatches
    df["year"] = pd.to_numeric(df["year"], errors="coerce").fillna(0).astype(int)
    latest_year = int(df["year"].max())
    print(f"📅 Identified latest analytical reporting period year: {latest_year}")
    
    current_universe = df[df["year"] == latest_year]
    print(f"📋 Unique company records available for screening in {latest_year}: {len(current_universe)}")
    
    if len(current_universe) == 0:
        print("⚠️ Warning: Filtered active universe is empty. Falling back to entire historical matrix.")
        current_universe = df

    engine = ScreenerEngine()
    presets = engine.config.get("presets", {})
    
    for preset_name, filter_criteria in presets.items():
        print(f"\n======================================================================")
        print(f"🎯 RUNNING ANALYST SCREENER PRESET: {preset_name.upper()}")
        print(f"======================================================================")
        print(f"Criteria Matrix: {filter_criteria}")
        
        screened_df = engine.apply_filters(current_universe, filter_criteria)
        
        if len(screened_df) == 0:
            print(f"ℹ️ No companies passed the threshold requirements for {preset_name} this sprint.")
        else:
            print(f"🏆 Success! {len(screened_df)} Companies passed validation goals:\n")
            cols_to_print = ["company_id", "broad_sector", "return_on_equity_pct", "debt_to_equity"]
            available_cols = [c for c in cols_to_print if c in screened_df.columns]
            print(screened_df[available_cols].to_string(index=False))

if __name__ == "__main__":
    execute_screening()
