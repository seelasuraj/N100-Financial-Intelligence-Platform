"""
=====================================================
Financial Ratio Engine - CAGR Engine
Sprint 2 - Day 10

Author : Seela Suraj
=====================================================
"""

import pandas as pd
import numpy as np
from typing import Tuple, Optional

def calculate_cagr(start_value: float, end_value: float, periods: int) -> Tuple[Optional[float], Optional[str]]:
    """
    Calculates CAGR and handles all 6 operational edge cases:
    1. Positive + Positive -> Compute normally
    2. Positive + Negative -> DECLINE_TO_LOSS
    3. Negative + Positive -> TURNAROUND
    4. Negative + Negative -> BOTH_NEGATIVE
    5. Zero Base          -> ZERO_BASE
    6. Insufficient Data  -> INSUFFICIENT
    
    Returns: (cagr_value, flag_label)
    """
    # Case 6: Check for insufficient time windows
    if periods is None or periods <= 0:
        return None, "INSUFFICIENT"
        
    if pd.isna(start_value) or pd.isna(end_value):
        return None, "INSUFFICIENT"

    # Case 5: Zero Base value check
    if start_value == 0:
        return None, "ZERO_BASE"

    # Evaluate signs to capture accounting anomalies
    if start_value > 0 and end_value > 0:
        # Case 1: Standard positive track
        try:
            cagr = ((end_value / start_value) ** (1 / periods) - 1) * 100
            return round(cagr, 2), "NORMAL"
        except Exception:
            return None, "CALCULATION_ERROR"
            
    elif start_value > 0 and end_value <= 0:
        # Case 2: Profitable turning into an operational loss
        return None, "DECLINE_TO_LOSS"
        
    elif start_value < 0 and end_value > 0:
        # Case 3: Net loss transforming into a structural turnaround profit
        return None, "TURNAROUND"
        
    else:
        # Case 4: Both start and end boundaries are net losses
        return None, "BOTH_NEGATIVE"


def compute_growth_metrics(historical_series: pd.Series, prefix: str) -> dict:
    """
    Helper function to calculate 3-year, 5-year, and 10-year growth profiles
    from an ordered series of corporate metrics (sorted chronologically).
    """
    results = {}
    
    # Check total available data points dynamically
    total_years = len(historical_series)
    
    # Define targets to match the window requirements
    windows = [("3yr", 3), ("5yr", 5), ("10yr", 10)]
    
    for label, n in windows:
        val_key = f"{prefix}_cagr_{label}"
        flag_key = f"{prefix}_cagr_{label}_flag"
        
        if total_years <= n:
            results[val_key] = None
            results[flag_key] = "INSUFFICIENT"
        else:
            start_val = historical_series.iloc[-(n + 1)] # Start boundary value
            end_val = historical_series.iloc[-1]         # Most recent target year
            
            cagr, flag = calculate_cagr(start_val, end_val, n)
            results[val_key] = cagr
            results[flag_key] = flag
            
    return results

# ---------------------------------------------------
# Local Verification / Test Sandbox
# ---------------------------------------------------
if __name__ == "__main__":
    print("--- Testing Single Metric Edge Cases ---")
    
    test_cases = [
        (100, 200, 5, "Normal Growth"),
        (100, -20, 5, "Decline to Loss"),
        (-50, 150, 3, "Turnaround Play"),
        (-30, -10, 5, "Remaining in Negative Territory"),
        (0, 500, 10, "Zero Base Inception"),
    ]
    
    for start, end, periods, desc in test_cases:
        val, flag = calculate_cagr(start, end, periods)
        print(f"[{desc}] Start: {start} -> End: {end} | Result: {val}% | Flag: {flag}")

    print("\n--- Testing Mock Historical Timeline (Revenue & PAT) ---")
    # 6 Years of simulated tracking data
    mock_revenue = pd.Series([4000, 4800, 5500, 6200, 7100, 8500])
    mock_pat = pd.Series([-200, 100, 400, 550, 800, 1200]) # Features a Turnaround from year 0 to 5
    
    rev_growth = compute_growth_metrics(mock_revenue, "revenue")
    pat_growth = compute_growth_metrics(mock_pat, "pat")
    
    print("\nRevenue Profile Results:")
    for k, v in rev_growth.items(): print(f"  {k}: {v}")
        
    print("\nPAT Profile Results:")
    for k, v in pat_growth.items(): print(f"  {k}: {v}")