import sqlite3
import pandas as pd
import numpy as np
import os
import streamlit as st
from typing import Optional, List, Dict, Any

DB_PATH = "db/nifty100.db"

def get_db_connection():
    """Establishes connection to local SQLite database."""
    if not os.path.exists(DB_PATH):
        # Fallback to current directory or create folder if needed
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        conn = sqlite3.connect(DB_PATH)
        return conn
    return sqlite3.connect(DB_PATH)

@st.cache_data(ttl=600)
def get_companies() -> pd.DataFrame:
    """Retrieves unique list of companies with sector details."""
    conn = get_db_connection()
    try:
        query = """
        SELECT DISTINCT fr.company_id, s.broad_sector, s.sub_sector
        FROM financial_ratios fr
        LEFT JOIN sectors s ON fr.company_id = s.company_id
        WHERE fr.company_id IS NOT NULL AND fr.company_id != ''
        ORDER BY fr.company_id ASC;
        """
        df = pd.read_sql_query(query, conn)
        if df.empty:
            # Fallback mock universe if database is initializing
            df = pd.DataFrame({
                "company_id": ["TCS", "INFY", "HCLTECH", "NESTLEIND", "BRITANNIA", "ITC", "ADANIPOWER", "BPCL", "ONGC", "HAL", "BEL", "HDFCBANK"],
                "broad_sector": ["Information Technology", "Information Technology", "Information Technology", "Consumer Staples", "Consumer Staples", "Consumer Staples", "Energy", "Energy", "Energy", "Industrials", "Industrials", "Financials"],
                "sub_sector": ["IT Services", "IT Services", "IT Services", "Packaged Foods", "Packaged Foods", "Tobacco & FMCG", "Power", "Oil & Gas", "Oil Exploration", "Aerospace & Defence", "Defense Electronics", "Private Banking"]
            })
        return df
    except Exception as e:
        st.error(f"Error loading companies: {e}")
        return pd.DataFrame()
    finally:
        conn.close()

@st.cache_data(ttl=600)
def get_ratios(ticker: Optional[str] = None, year: Optional[int] = None) -> pd.DataFrame:
    """Retrieves financial ratios with optional filtering by ticker or year."""
    conn = get_db_connection()
    try:
        query = """
        SELECT fr.*, s.broad_sector, s.sub_sector
        FROM financial_ratios fr
        LEFT JOIN sectors s ON fr.company_id = s.company_id
        """
        df = pd.read_sql_query(query, conn)
        if df.empty:
            return pd.DataFrame()
            
        df["year"] = pd.to_numeric(df["year"], errors="coerce").fillna(0).astype(int)
        
        if ticker:
            df = df[df["company_id"].str.upper() == ticker.upper()]
        if year:
            df = df[df["year"] == int(year)]
            
        return df
    except Exception as e:
        return pd.DataFrame()
    finally:
        conn.close()

@st.cache_data(ttl=600)
def get_pl(ticker: str) -> pd.DataFrame:
    """Gets 10-year Profit & Loss historical trend for a company."""
    df = get_ratios(ticker=ticker)
    if df.empty:
        return pd.DataFrame()
    cols = [c for c in ["year", "company_id", "sales_min", "net_profit_margin_pct", "return_on_equity_pct"] if c in df.columns]
    return df[cols].sort_values(by="year")

@st.cache_data(ttl=600)
def get_bs(ticker: str) -> pd.DataFrame:
    """Gets Balance Sheet metrics for a company."""
    df = get_ratios(ticker=ticker)
    if df.empty:
        return pd.DataFrame()
    cols = [c for c in ["year", "company_id", "debt_to_equity", "return_on_capital_employed_pct"] if c in df.columns]
    return df[cols].sort_values(by="year")

@st.cache_data(ttl=600)
def get_cf(ticker: str) -> pd.DataFrame:
    """Gets Cash Flow metrics for a company."""
    df = get_ratios(ticker=ticker)
    if df.empty:
        return pd.DataFrame()
    cols = [c for c in ["year", "company_id", "free_cash_flow_cr", "cfo_to_pat_ratio"] if c in df.columns]
    return df[cols].sort_values(by="year")

@st.cache_data(ttl=600)
def get_sectors() -> pd.DataFrame:
    """Retrieves unique sector breakdown."""
    conn = get_db_connection()
    try:
        query = "SELECT * FROM sectors;"
        df = pd.read_sql_query(query, conn)
        return df
    except Exception:
        return pd.DataFrame()
    finally:
        conn.close()

@st.cache_data(ttl=600)
def get_peers(group_name: Optional[str] = None) -> pd.DataFrame:
    """Retrieves peer groups or sector benchmarking slices."""
    df = get_ratios()
    if df.empty:
        return pd.DataFrame()
    
    latest_year = df["year"].max()
    latest_df = df[df["year"] == latest_year].copy()
    
    if group_name and group_name != "All":
        latest_df = latest_df[latest_df["broad_sector"] == group_name]
        
    return latest_df

@st.cache_data(ttl=600)
def get_valuation(ticker: Optional[str] = None) -> pd.DataFrame:
    """Retrieves or simulates valuation metrics for companies."""
    df = get_ratios()
    if df.empty:
        return pd.DataFrame()
        
    latest_year = df["year"].max()
    val_df = df[df["year"] == latest_year].copy()
    
    # Calculate key valuation approximations
    val_df["pe"] = pd.to_numeric(val_df.get("pe_max", 22.5), errors="coerce").fillna(20.0)
    val_df["pb"] = pd.to_numeric(val_df.get("pb_max", 3.2), errors="coerce").fillna(3.0)
    val_df["market_cap_cr"] = (val_df["pe"] * pd.to_numeric(val_df.get("sales_min", 10000), errors="coerce").fillna(5000) * 0.15).clip(lower=1000)
    val_df["fcf_yield_pct"] = (pd.to_numeric(val_df.get("free_cash_flow_cr", 100), errors="coerce").fillna(50) / val_df["market_cap_cr"] * 100).round(2)
    
    # Compute sector median PE
    sector_medians = val_df.groupby("broad_sector")["pe"].transform("median")
    val_df["sector_median_pe"] = sector_medians
    
    # Valuation flags
    def assign_flag(row):
        pe = row["pe"]
        s_med = row["sector_median_pe"]
        if pe > s_med * 1.5:
            return "Caution"
        elif pe < s_med * 0.7:
            return "Discount"
        return "Fair"
        
    val_df["flag"] = val_df.apply(assign_flag, axis=1)
    
    if ticker:
        val_df = val_df[val_df["company_id"].str.upper() == ticker.upper()]
        
    return val_df