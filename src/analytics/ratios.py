"""
=====================================================
Financial Ratio Engine
Sprint 2 - Day 08 & Day 09

Author : Seela Suraj
=====================================================
"""

import pandas as pd
import numpy as np

# ---------------------------------------------------
# Helper Functions
# ---------------------------------------------------

def safe_divide(numerator, denominator):
    """
    Safe division.
    Returns None when denominator is zero or invalid.
    """
    if denominator is None:
        return None

    if pd.isna(denominator):
        return None

    if denominator == 0:
        return None

    return numerator / denominator


def round_ratio(value):
    """
    Round ratio to 2 decimals.
    """
    if value is None:
        return None

    if pd.isna(value):
        return None

    return round(value, 2)

# ---------------------------------------------------
# Net Profit Margin
# ---------------------------------------------------

def net_profit_margin(net_profit, sales):
    ratio = safe_divide(net_profit, sales)
    if ratio is None:
        return None
    return round_ratio(ratio * 100)

# ---------------------------------------------------
# Operating Profit Margin
# ---------------------------------------------------

def operating_profit_margin(operating_profit, sales):
    ratio = safe_divide(operating_profit, sales)
    if ratio is None:
        return None
    return round_ratio(ratio * 100)

# ---------------------------------------------------
# OPM Validation
# ---------------------------------------------------

def opm_cross_check(calculated, source):
    if calculated is None or source is None or pd.isna(source):
        return False
    difference = abs(calculated - source)
    return difference > 1

# ---------------------------------------------------
# ROE
# ---------------------------------------------------

def roe(net_profit, equity_capital, reserves):
    equity = equity_capital + reserves
    if equity <= 0:
        return None
    ratio = safe_divide(net_profit, equity)
    if ratio is None:
        return None
    return round_ratio(ratio * 100)

# ---------------------------------------------------
# ROCE
# ---------------------------------------------------

def roce(ebit, equity_capital, reserves, borrowings):
    capital = equity_capital + reserves + borrowings
    if capital <= 0:
        return None
    ratio = safe_divide(ebit, capital)
    if ratio is None:
        return None
    return round_ratio(ratio * 100)

# ---------------------------------------------------
# ROA
# ---------------------------------------------------

def roa(net_profit, total_assets):
    ratio = safe_divide(net_profit, total_assets)
    if ratio is None:
        return None
    return round_ratio(ratio * 100)

# ---------------------------------------------------
# Day 09: Leverage & Efficiency Metrics
# ---------------------------------------------------

def debt_to_equity(borrowings, equity_capital, reserves):
    if borrowings == 0:
        return 0.0  # Return 0 per exit criteria if no debt exists
    equity = equity_capital + reserves
    if equity <= 0:
        return None
    return round_ratio(safe_divide(borrowings, equity))


def interest_coverage_ratio(operating_profit, other_income, interest):
    if interest == 0:
        return None  # Yields None to route toward the 'Debt Free' text label
    ebit = operating_profit + other_income
    return round_ratio(safe_divide(ebit, interest))


def asset_turnover(sales, total_assets):
    return round_ratio(safe_divide(sales, total_assets))

# ---------------------------------------------------
# Master Metric Execution Pipeline
# ---------------------------------------------------

def financial_ratio_engine(row):
    """Executes Day 08 Profitability and Day 09 Leverage/Efficiency metrics."""
    # Day 08 calculations
    ratios = profitability_ratios(row)
    
    # Extract structural items cleanly with sensible default fallbacks
    broad_sector = row.get("broad_sector", "Generic")
    other_income = row.get("other_income", 0)
    interest = row.get("interest", 0)
    borrowings = row.get("borrowings", 0)
    investments = row.get("investments", 0)
    
    # Day 09 Metrics
    ratios["debt_to_equity"] = debt_to_equity(borrowings, row["equity_capital"], row["reserves"])
    
    # High Leverage Flag: Skip if sector is explicitly 'Financials'
    ratios["high_leverage_flag"] = False
    if ratios["debt_to_equity"] is not None and ratios["debt_to_equity"] > 5.0:
        if broad_sector != "Financials":
            ratios["high_leverage_flag"] = True

    # Interest Coverage handling
    icr = interest_coverage_ratio(row["operating_profit"], other_income, interest)
    ratios["interest_coverage"] = icr
    
    if interest == 0:
        ratios["icr_label"] = "Debt Free"
        ratios["icr_warning_flag"] = False
    else:
        ratios["icr_label"] = f"{icr}x" if icr is not None else "N/A"
        ratios["icr_warning_flag"] = icr < 1.5 if icr is not None else False

    # Net Debt and Asset Turnover
    ratios["net_debt"] = borrowings - investments
    ratios["asset_turnover"] = asset_turnover(row["sales"], row["total_assets"])

    return ratios

# Wrapper maintaining backward compatibility with your existing testing
def profitability_ratios(row):
    ratios = {}
    ratios["net_profit_margin_pct"] = net_profit_margin(row["net_profit"], row["sales"])
    ratios["operating_profit_margin_pct"] = operating_profit_margin(row["operating_profit"], row["sales"])
    ratios["return_on_equity_pct"] = roe(row["net_profit"], row["equity_capital"], row["reserves"])
    
    # Defaulting EBIT explicitly to operating profit as per prompt guidelines
    ratios["return_on_capital_employed_pct"] = roce(
        row["operating_profit"], row["equity_capital"], row["reserves"], row.get("borrowings", 0)
    )
    ratios["return_on_assets_pct"] = roa(row["net_profit"], row["total_assets"])
    ratios["opm_mismatch"] = opm_cross_check(ratios["operating_profit_margin_pct"], row["opm_percentage"])
    return ratios


if __name__ == "__main__":
    sample = {
        "broad_sector": "Manufacturing",
        "sales": 10000,
        "operating_profit": 2400,
        "other_income": 200,
        "interest": 150,
        "opm_percentage": 24,
        "net_profit": 1800,
        "equity_capital": 500,
        "reserves": 6000,
        "borrowings": 1500,
        "investments": 400,
        "total_assets": 12000
    }

    print("--- Comprehensive Sprint 2 Output Matrix ---")
    output = financial_ratio_engine(sample)
    for key, val in output.items():
        print(f"{key}: {val}")