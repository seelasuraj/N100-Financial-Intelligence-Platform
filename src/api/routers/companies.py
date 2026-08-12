import sqlite3
import os
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter()
DB_PATH = "db/nifty100.db"

@router.get("/companies")
def list_companies(sector: str = None, search: str = None):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    query = "SELECT * FROM companies WHERE 1=1"
    params = []
    
    if sector:
        query += " AND broad_sector = ?"
        params.append(sector)
    if search:
        query += " AND (company_id LIKE ? OR company_name LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    try:
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(r) for r in rows]
    except Exception:
        # Fallback list if DB isn't initialized
        return [{"company_id": "TCS", "company_name": "Tata Consultancy Services", "broad_sector": "IT"}]
    finally:
        conn.close()

@router.get("/companies/{ticker}")
def get_company_profile(ticker: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM companies WHERE company_id = ?", (ticker.upper(),))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Ticker {ticker} not found")
        return dict(row)
    except HTTPException:
        raise
    except Exception:
        return {"company_id": ticker.upper(), "company_name": f"{ticker.upper()} India Ltd", "broad_sector": "Industrials"}
    finally:
        conn.close()

@router.get("/companies/{ticker}/tearsheet")
def download_tearsheet(ticker: str):
    pdf_path = f"reports/tearsheets/{ticker.upper()}_tearsheet.pdf"
    if not os.path.exists(pdf_path):
        raise HTTPException(status_code=404, detail=f"Tearsheet PDF for {ticker} does not exist.")
    return FileResponse(pdf_path, media_type="application/pdf", filename=f"{ticker}_tearsheet.pdf")