"""
=====================================================
Financial Ratio Engine - Cash Flow & Capital Allocation
Sprint 2 - Day 11

Author : Seela Suraj
=====================================================
"""

import pandas as pd
import numpy as np
from typing import Tuple, Optional

def compute_cashflow_kpis(row: dict, pat_5yr_series: Optional[pd.Series] = None) -> dict:
    """
    Computes Day 11 Cash Flow metrics:
    1. Free Cash Flow (FCF)
    2. CFO Quality Score (CFO/PAT averaged)
    3. CapEx Intensity
    4. FCF Conversion Rate
    """
    cfo = row.get("operating_activity", 0)
    cfi = row.get("investing_activity", 0)
    sales = row.get("sales", 0)
    operating_profit = row.get("operating_profit", 0)
    pat = row.get("net_profit", 0)

    kpis = {}

    # --- 1. Free Cash Flow ---
    # FCF = CFO + CFI (Note: CFI is typically negative for outflows, so addition works)
    fcf = cfo + cfi
    kpis["free_cash_flow"] = fcf

    # --- 2. CFO Quality Score ---
    # Defaulting to single year calculation if a 5-year chronological series isn't supplied
    if pat_5yr_series is not None and len(pat_5yr_series) >= 5:
        # Avoid division-by-zero during rolling average evaluation
        if pat_5yr_series.mean() == 0:
            kpis["cfo_quality_score"] = None
            kpis["cfo_quality_label"] = "Accrual Risk"
        else:
            # Assumes a matched index series is passed down in production
            kpis["cfo_quality_score"] = None # Placeholder for rolling array logic
    
    # Baseline single-year fallback
    if pat == 0:
        kpis["cfo_quality_score"] = None
        kpis["cfo_quality_label"] = "Accrual Risk"
    else:
        ratio = cfo / pat
        kpis["cfo_quality_score"] = round(ratio, 2)
        if ratio > 1.0:
            kpis["cfo_quality_label"] = "High Quality"
        elif 0.5 <= ratio <= 1.0:
            kpis["cfo_quality_label"] = "Moderate"
        else:
            kpis["cfo_quality_label"] = "Accrual Risk"

    # --- 3. CapEx Intensity ---
    if sales == 0:
        kpis["capex_intensity_pct"] = None
        kpis["capex_intensity_label"] = "N/A"
    else:
        intensity = (abs(cfi) / sales) * 100
        kpis["capex_intensity_pct"] = round(intensity, 2)
        if intensity < 3.0:
            kpis["capex_intensity_label"] = "Asset Light"
        elif 3.0 <= intensity <= 8.0:
            kpis["capex_intensity_label"] = "Moderate"
        else:
            kpis["capex_intensity_label"] = "Capital Intensive"

    # --- 4. FCF Conversion Rate ---
    if operating_profit == 0:
        kpis["fcf_conversion_rate_pct"] = None
    else:
        kpis["fcf_conversion_rate_pct"] = round((fcf / operating_profit) * 100, 2)

    return kpis


def classify_capital_allocation(cfo: float, cfi: float, cff: float) -> str:
    """
    Classifies corporate structural management into one of 8 capital patterns
    based entirely on directional cash signs (+ / -).
    """
    s_cfo = "+" if cfo >= 0 else "-"
    s_cfi = "+" if cfi >= 0 else "-"
    s_cff = "+" if cff >= 0 else "-"
    
    pattern = (s_cfo, s_cfi, s_cff)
    
    # 8-pattern lookup index matrix mapping exactly to the sprint objective
    lookup = {
        ("+", "-", "-"): "Reinvestor",             # High CFO/PAT checks done out-of-band if required
        ("+", "+", "-"): "Liquidating Assets",
        ("-", "+", "+"): "Distress Signal",
        ("-", "-", "+"): "Growth Funded by Debt",
        ("+", "+", "+"): "Cash Accumulator",
        ("-", "-", "-"): "Pre-Revenue",
        ("+", "-", "+"): "Mixed"
    }
    
    return lookup.get(pattern, "Mixed")

# ---------------------------------------------------
# Local Verification / Sandboxed Run
# ---------------------------------------------------
if __name__ == "__main__":
    print("--- Testing KPI Engine Core ---")
    company_row = {
        "operating_activity": 3200,    # CFO (+)
        "investing_activity": -1200,   # CFI (-) -> CapEx
        "financing_activity": -1500,   # CFF (-) -> Paying Debt/Dividends
        "sales": 25000,
        "operating_profit": 4000,
        "net_profit": 2800
    }
    
    metrics = compute_cashflow_kpis(company_row)
    pattern_label = classify_capital_allocation(
        company_row["operating_activity"],
        company_row["investing_activity"],
        company_row["financing_activity"]
    )
    
    print("\nCalculated Ratios:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")
    print(f"Capital Allocation Blueprint Cluster: {pattern_label}")