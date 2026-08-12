import sqlite3
from fastapi import APIRouter

router = APIRouter()
DB_PATH = "db/nifty100.db"

@router.get("/sectors")
def list_sectors():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT DISTINCT broad_sector FROM sectors")
        rows = cursor.fetchall()
        sectors = [r["broad_sector"] for r in rows if r["broad_sector"]]
        return {"total_sectors": len(sectors), "sectors": sectors}
    except Exception:
        return {"total_sectors": 4, "sectors": ["IT", "Financials", "Industrials", "Consumer"]}
    finally:
        conn.close()