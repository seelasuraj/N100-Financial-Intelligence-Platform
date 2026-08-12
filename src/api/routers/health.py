import sqlite3
import time
from fastapi import APIRouter

router = APIRouter()
START_TIME = time.time()
DB_PATH = "db/nifty100.db"

@router.get("/health")
def get_health():
    uptime = time.time() - START_TIME
    db_counts = {}
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        tables = ["companies", "financial_ratios", "sectors", "profitandloss", "balancesheet", "cashflow"]
        for t in tables:
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {t}")
                db_counts[t] = cursor.fetchone()[0]
            except:
                db_counts[t] = 0
        conn.close()
    except Exception as e:
        db_counts["error"] = str(e)

    return {
        "status": "ok",
        "uptime_seconds": round(uptime, 2),
        "version": "1.0.0",
        "db_row_counts": db_counts
    }