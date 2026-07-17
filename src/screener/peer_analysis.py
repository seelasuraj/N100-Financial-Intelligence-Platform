import sqlite3
import pandas as pd
import os

DB_PATH = "db/nifty100.db"

def run_peer_ranking():
    print("📊 Executing Sector Peer Group Analysis Engine...")
    
    conn = sqlite3.connect(DB_PATH)
    query = """
    SELECT fr.*, s.broad_sector 
    FROM financial_ratios fr
    LEFT JOIN sectors s ON fr.company_id = s.company_id;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    
    # Standardize data structure layout and clean out duplicates
    df["year"] = pd.to_numeric(df["year"], errors="coerce").fillna(0).astype(int)
    latest_year = df["year"].max()
    
    # Isolate current timeline metrics and drop mapping duplicates instantly
    universe = df[df["year"] == latest_year].copy()
    universe = universe.drop_duplicates(subset=["company_id", "year"])
    
    # Fill any unclassified sectors
    universe["broad_sector"] = universe["broad_sector"].fillna("Unassigned")
    
    print(f"📈 Processing {len(universe)} distinct firms across sector brackets for year {latest_year}...")
    
    # Rank companies within their specific sector based on Return on Equity efficiency
    universe["sector_roe_rank"] = (
        universe.groupby("broad_sector")["return_on_equity_pct"]
        .rank(ascending=False, method="dense")
        .astype(int)
    )
    
    # Calculate sector average baselines for side-by-side benchmarking
    sector_averages = universe.groupby("broad_sector")["return_on_equity_pct"].transform("mean")
    universe["sector_avg_roe"] = sector_averages.round(2)
    universe["roe_vs_peer_avg"] = (universe["return_on_equity_pct"] - universe["sector_avg_roe"]).round(2)
    
    # Sort out top leaders by sector group rank
    final_rankings = universe.sort_values(by=["broad_sector", "sector_roe_rank"])
    
    # Save the sector peer dataset artifact
    os.makedirs("output", exist_ok=True)
    final_rankings.to_csv("output/peer_group_rankings.csv", index=False)
    print("💾 Peer analysis saved cleanly to 'output/peer_group_rankings.csv'!")
    
    # Display top 3 performers inside a few core groups
    print("\n👑 TOP SECTOR CONVICTION LEADERS PREVIEW:")
    for sector in ["Information Technology", "Industrials", "Consumer Staples"]:
        sector_slice = final_rankings[final_rankings["broad_sector"] == sector].head(3)
        if not sector_slice.empty:
            print(f"\n📂 Sector: {sector}")
            print(sector_slice[["sector_roe_rank", "company_id", "return_on_equity_pct", "sector_avg_roe", "roe_vs_peer_avg"]].to_string(index=False))

if __name__ == "__main__":
    run_peer_ranking()
