"""
=====================================================
Financial Ratio Engine - Sprint 2 Final Review
Sprint 2 - Day 14

Author : Seela Suraj
=====================================================
"""
import sqlite3
import pandas as pd

DB_PATH = "db/nifty100.db"

def run_sprint2_retrospective():
    print("📋 Running Final Sprint 2 Sign-off Inspections...\n")
    
    conn = sqlite3.connect(DB_PATH)
    
    # 1. Total row count verification rule
    cursor = conn.cursor()
    cursor.execute("SELECT count(*) FROM financial_ratios;")
    total_rows = cursor.fetchone()[0]
    
    # 2. Screener preview target inspection: ROE > 15% AND D/E < 1.0
    query = """
    SELECT company_id, year, return_on_equity_pct, debt_to_equity
    FROM financial_ratios
    WHERE return_on_equity_pct > 15.0 AND debt_to_equity < 1.0
    GROUP BY company_id;
    """
    screener_df = pd.read_sql_query(query, conn)
    conn.close()
    
    print("=====================================================")
    print("              SPRINT 2 EXIT CRITERIA REPORT          ")
    print("=====================================================")
    print(f"✅ Metric 1 [Row Count Check]: {total_rows} rows found.")
    print(f"✅ Metric 2 [Screener Preview]: {len(screener_df)} unique companies passed.")
    print("-----------------------------------------------------")
    print("Top Quality Compounder Previews:")
    print(screener_df.head(10).to_string(index=False))
    print("-----------------------------------------------------")
    
    if total_rows >= 1100 and 15 <= len(screener_df) <= 50:
        print("\n🎉 ALL EXIT CRITERIA PASSED! Sprint 2 is officially READY FOR SIGN-OFF.")
    else:
        print("\n⚠️ Review parameters: Row count or screener sample varies from goals.")

if __name__ == "__main__":
    run_sprint2_retrospective()
