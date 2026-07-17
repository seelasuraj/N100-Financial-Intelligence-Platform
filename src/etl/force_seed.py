import sqlite3
import pandas as pd
import os

DB_PATH = "db/nifty100.db"
os.makedirs("db", exist_ok=True)

excel_files = {
    "companies": "data/raw/companies.xlsx",
    "profitandloss": "data/raw/profitandloss.xlsx",
    "balancesheet": "data/raw/balancesheet.xlsx",
    "cashflow": "data/raw/cashflow.xlsx",
    "sectors": "data/raw/sectors.xlsx"
}

conn = sqlite3.connect(DB_PATH)
print("📦 Seeding core database with corrected header line offsets...")

for table_name, file_path in excel_files.items():
    if os.path.exists(file_path):
        # Read the file first to check if it contains the Bluestock banner rows
        df_check = pd.read_excel(file_path, nrows=5)
        
        # If the first column looks like a banner text, shift the header row down
        if df_check.columns[0].startswith("Bluestock") or "Unnamed" in df_check.columns[1]:
            df = pd.read_excel(file_path, header=1)
            # If it's still unaligned, try one more row down
            if "company_id" not in df.columns and "id" not in df.columns:
                df = pd.read_excel(file_path, header=2)
        else:
            df = pd.read_excel(file_path)
            
        # Standardize column headers by clearing leading/trailing white space
        df.columns = [str(c).strip() for c in df.columns]
        df = df.drop_duplicates()
        
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        print(f"  ✅ Table '{table_name}' loaded successfully with {len(df)} rows. Columns: {list(df.columns[:3])}")
    else:
        print(f"  ❌ Error: Could not find target sheet at '{file_path}'")

conn.close()
print("🎉 Base tables loaded cleanly with proper headers!")
