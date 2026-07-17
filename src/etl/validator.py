import os
import pandas as pd

from loader import load_all

OUTPUT_FOLDER = "output"
OUTPUT_FILE = os.path.join(OUTPUT_FOLDER, "validation_failures.csv")


def add_failure(failures, rule, severity, table, row_id, message):
    failures.append({
        "Rule": rule,
        "Severity": severity,
        "Table": table,
        "Row_ID": row_id,
        "Message": message
    })


def get_row_id(row):
    """Safe row-id lookup so a missing/odd id never crashes a rule."""
    if "id" in row and pd.notna(row["id"]):
        return row["id"]
    if "company_id" in row and pd.notna(row["company_id"]):
        return row["company_id"]
    return row.name


# -----------------------------------------------------------
# DQ-01 : Primary key uniqueness (all tables)
# -----------------------------------------------------------
def dq01_primary_key(df, table_name, failures):
    if "id" not in df.columns:
        return

    duplicates = df[df["id"].duplicated()]

    for _, row in duplicates.iterrows():
        add_failure(
            failures, "DQ-01", "CRITICAL", table_name,
            get_row_id(row), "Duplicate primary key"
        )


# -----------------------------------------------------------
# DQ-02 : (company_id, year, period) uniqueness
#
# Some tables report both an annual figure (period="Mar") and an
# interim figure (period="Sep") for the same calendar year. The true
# primary key is therefore (company_id, year, period), not just
# (company_id, year). If a table has no "period" column, we fall
# back to the two-field check.
# -----------------------------------------------------------
def dq02_company_year(df, table_name, failures):
    if "company_id" not in df.columns or "year" not in df.columns:
        return

    if "period" in df.columns:
        subset = ["company_id", "year", "period"]
    else:
        subset = ["company_id", "year"]

    duplicates = df[df.duplicated(subset=subset, keep=False)]

    for _, row in duplicates.iterrows():
        key_desc = ", ".join(f"{col}={row[col]}" for col in subset)
        add_failure(
            failures, "DQ-02", "CRITICAL", table_name,
            get_row_id(row),
            f"Duplicate ({key_desc})"
        )


# -----------------------------------------------------------
# DQ-03 : Foreign key integrity
# -----------------------------------------------------------
def dq03_foreign_key(datasets, failures):
    companies = datasets["companies.xlsx"].copy()
    companies["id"] = companies["id"].astype(str).str.strip().str.upper()
    company_ids = set(companies["id"])

    tables = [
        "profitandloss.xlsx", "balancesheet.xlsx", "cashflow.xlsx",
        "analysis.xlsx", "documents.xlsx", "prosandcons.xlsx",
        "financial_ratios.xlsx", "market_cap.xlsx", "peer_groups.xlsx",
        "sectors.xlsx", "stock_prices.xlsx"
    ]

    for table in tables:
        if table not in datasets:
            continue

        df = datasets[table].copy()
        if "company_id" not in df.columns:
            continue

        df["company_id"] = df["company_id"].astype(str).str.strip().str.upper()
        invalid = df[~df["company_id"].isin(company_ids)]

        for _, row in invalid.iterrows():
            add_failure(
                failures, "DQ-03", "CRITICAL", table,
                get_row_id(row), f"Invalid company_id: {row['company_id']}"
            )


# -----------------------------------------------------------
# DQ-04 : Balance sheet check
# -----------------------------------------------------------
def dq04_balance_sheet(df, failures):
    for _, row in df.iterrows():
        assets = row.get("total_assets")
        liabilities = row.get("total_liabilities")

        if pd.isna(assets) or pd.isna(liabilities) or assets == 0:
            continue

        diff = abs(assets - liabilities) / assets

        if diff > 0.01:
            add_failure(
                failures, "DQ-04", "WARNING", "balancesheet.xlsx",
                get_row_id(row), f"Balance mismatch ({diff:.2%})"
            )


# -----------------------------------------------------------
# DQ-05 : OPM cross-check
# -----------------------------------------------------------
def dq05_opm(df, failures):
    for _, row in df.iterrows():
        if pd.isna(row.get("operating_profit")) or pd.isna(row.get("opm_percentage")):
            continue
        if pd.isna(row.get("sales")) or row.get("sales") == 0:
            continue

        calculated = (row["operating_profit"] / row["sales"]) * 100

        if abs(calculated - row["opm_percentage"]) > 5:
            add_failure(
                failures, "DQ-05", "WARNING", "profitandloss.xlsx",
                get_row_id(row),
                f"OPM mismatch (calc={calculated:.2f}, reported={row['opm_percentage']})"
            )


# -----------------------------------------------------------
# DQ-06 : Positive sales
# -----------------------------------------------------------
def dq06_positive_sales(df, failures):
    invalid = df[df["sales"] <= 0]

    for _, row in invalid.iterrows():
        add_failure(
            failures, "DQ-06", "CRITICAL", "profitandloss.xlsx",
            get_row_id(row), "Sales must be positive"
        )


# -----------------------------------------------------------
# DQ-07 : Net cash flow check
# operating_activity + investing_activity + financing_activity == net_cash_flow
# -----------------------------------------------------------
def dq07_net_cash(df, failures):
    required = ["operating_activity", "investing_activity",
                "financing_activity", "net_cash_flow"]
    if not all(c in df.columns for c in required):
        return

    for _, row in df.iterrows():
        if row[required].isna().any():
            continue

        calculated = row["operating_activity"] + row["investing_activity"] + row["financing_activity"]
        diff = abs(calculated - row["net_cash_flow"])

        if diff > 1:  # tolerance in currency units
            add_failure(
                failures, "DQ-07", "WARNING", "cashflow.xlsx",
                get_row_id(row), f"Net cash mismatch (diff={diff:.2f})"
            )


# -----------------------------------------------------------
# DQ-08 : Tax rate sanity check
# tax_percentage is already a % field in profitandloss.xlsx
# -----------------------------------------------------------
def dq08_tax_rate(df, failures):
    if "tax_percentage" not in df.columns:
        return

    for _, row in df.iterrows():
        rate = row["tax_percentage"]

        if pd.isna(rate):
            continue

        if rate < 0 or rate > 50:
            add_failure(
                failures, "DQ-08", "WARNING", "profitandloss.xlsx",
                get_row_id(row), f"Unusual tax rate ({rate}%)"
            )


# -----------------------------------------------------------
# DQ-09 : Dividend payout cap
# dividend_payout is already a % field in profitandloss.xlsx
# -----------------------------------------------------------
def dq09_dividend_cap(df, failures):
    if "dividend_payout" not in df.columns:
        return

    for _, row in df.iterrows():
        payout = row["dividend_payout"]

        if pd.isna(payout):
            continue

        if payout > 100:
            add_failure(
                failures, "DQ-09", "WARNING", "profitandloss.xlsx",
                get_row_id(row), f"Dividend payout exceeds 100% ({payout}%)"
            )


# -----------------------------------------------------------
# DQ-10 : URL validity (annual_report field in documents.xlsx)
# -----------------------------------------------------------
def dq10_url_validity(df, failures):
    if "annual_report" not in df.columns:
        return

    non_null = df[df["annual_report"].notna()]
    invalid = non_null[~non_null["annual_report"].astype(str).str.match(r"^https?://", na=False)]

    for _, row in invalid.iterrows():
        add_failure(
            failures, "DQ-10", "WARNING", "documents.xlsx",
            get_row_id(row), f"Invalid URL: {row['annual_report']}"
        )


# -----------------------------------------------------------
# DQ-11 : EPS sign consistency
# -----------------------------------------------------------
def dq11_eps_sign(df, failures):
    required = ["eps", "net_profit"]
    if not all(c in df.columns for c in required):
        return

    for _, row in df.iterrows():
        eps = row["eps"]
        net_profit = row["net_profit"]

        if pd.isna(eps) or pd.isna(net_profit):
            continue

        if (eps < 0) != (net_profit < 0):
            add_failure(
                failures, "DQ-11", "WARNING", "profitandloss.xlsx",
                get_row_id(row), "EPS sign does not match net profit sign"
            )


# -----------------------------------------------------------
# DQ-12 : Balance sheet vs financial_ratios cross-check
# Compare debt figures between balancesheet.borrowings and
# financial_ratios.total_debt_cr for the same company+year
# -----------------------------------------------------------
def dq12_bse_balance(datasets, failures):
    if "balancesheet.xlsx" not in datasets or "financial_ratios.xlsx" not in datasets:
        return

    bs = datasets["balancesheet.xlsx"][["company_id", "year", "borrowings"]].copy()
    fr = datasets["financial_ratios.xlsx"][["id", "company_id", "year", "total_debt_cr"]].copy()

    merged = fr.merge(bs, on=["company_id", "year"], how="inner")

    for _, row in merged.iterrows():
        borrowings = row["borrowings"]
        total_debt = row["total_debt_cr"]

        if pd.isna(borrowings) or pd.isna(total_debt) or borrowings == 0:
            continue

        diff = abs(borrowings - total_debt) / borrowings

        if diff > 0.20:
            add_failure(
                failures, "DQ-12", "WARNING", "financial_ratios.xlsx",
                row["id"],
                f"Borrowings vs total_debt mismatch ({diff:.2%})"
            )


# -----------------------------------------------------------
# DQ-13 : Year coverage check (companies with <5 years of data)
# -----------------------------------------------------------
def dq13_year_coverage(df, table_name, failures, min_years=5):
    if "company_id" not in df.columns or "year" not in df.columns:
        return

    counts = df.groupby("company_id")["year"].nunique()
    thin = counts[counts < min_years]

    for company_id, year_count in thin.items():
        add_failure(
            failures, "DQ-13", "WARNING", table_name,
            company_id, f"Only {year_count} year(s) of data (min {min_years})"
        )


# -----------------------------------------------------------
# DQ-14 : Required fields must not be null
# -----------------------------------------------------------
def dq14_required_fields(df, table_name, required_cols, failures):
    present_cols = [c for c in required_cols if c in df.columns]
    if not present_cols:
        return

    for _, row in df.iterrows():
        for col in present_cols:
            if pd.isna(row[col]):
                add_failure(
                    failures, "DQ-14", "CRITICAL", table_name,
                    get_row_id(row), f"Missing required field: {col}"
                )


# -----------------------------------------------------------
# DQ-15 : Stock price sanity (prices must be positive)
# -----------------------------------------------------------
def dq15_price_sanity(df, failures):
    price_cols = [c for c in ["open_price", "high_price", "low_price", "close_price"]
                  if c in df.columns]
    if not price_cols:
        return

    for _, row in df.iterrows():
        for col in price_cols:
            val = row[col]
            if pd.notna(val) and val <= 0:
                add_failure(
                    failures, "DQ-15", "WARNING", "stock_prices.xlsx",
                    get_row_id(row), f"Non-positive {col}: {val}"
                )


# -----------------------------------------------------------
# DQ-16 : Full-row duplicate detection
# -----------------------------------------------------------
def dq16_duplicate_rows(df, table_name, failures):
    cols = [c for c in df.columns if c != "id"]
    if not cols:
        return

    duplicates = df[df.duplicated(subset=cols, keep=False)]

    for _, row in duplicates.iterrows():
        add_failure(
            failures, "DQ-16", "WARNING", table_name,
            get_row_id(row), "Fully duplicated row"
        )


def run_validation():

    datasets = load_all()
    failures = []

    print("\nRunning Data Quality Rules...\n")

    # DQ-01 : PK uniqueness (all tables)
    for table_name, df in datasets.items():
        dq01_primary_key(df, table_name, failures)

    # DQ-02 : company_id + year uniqueness (all tables)
    for table_name, df in datasets.items():
        dq02_company_year(df, table_name, failures)

    # DQ-03 : FK integrity
    dq03_foreign_key(datasets, failures)

    # DQ-04 : Balance sheet check
    dq04_balance_sheet(datasets["balancesheet.xlsx"], failures)

    # DQ-05 : OPM cross-check
    dq05_opm(datasets["profitandloss.xlsx"], failures)

    # DQ-06 : Positive sales
    dq06_positive_sales(datasets["profitandloss.xlsx"], failures)

    # DQ-07 : Net cash flow check
    dq07_net_cash(datasets["cashflow.xlsx"], failures)

    # DQ-08 : Tax rate sanity
    dq08_tax_rate(datasets["profitandloss.xlsx"], failures)

    # DQ-09 : Dividend payout cap
    dq09_dividend_cap(datasets["profitandloss.xlsx"], failures)

    # DQ-10 : URL validity
    dq10_url_validity(datasets["documents.xlsx"], failures)

    # DQ-11 : EPS sign consistency
    dq11_eps_sign(datasets["profitandloss.xlsx"], failures)

    # DQ-12 : Balance sheet vs financial_ratios debt cross-check
    dq12_bse_balance(datasets, failures)

    # DQ-13 : Year coverage
    dq13_year_coverage(datasets["profitandloss.xlsx"], "profitandloss.xlsx", failures)

    # DQ-14 : Required fields (companies table)
    dq14_required_fields(
        datasets["companies.xlsx"], "companies.xlsx",
        ["id", "company_name"], failures
    )

    # DQ-15 : Stock price sanity
    dq15_price_sanity(datasets["stock_prices.xlsx"], failures)

    # DQ-16 : Full-row duplicate detection (all tables)
    for table_name, df in datasets.items():
        dq16_duplicate_rows(df, table_name, failures)

    # -----------------------
    # Save Validation Report
    # -----------------------

    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    validation = pd.DataFrame(failures)
    validation.to_csv(OUTPUT_FILE, index=False)

    print("=" * 60)
    print("Validation Completed")
    print("=" * 60)
    print(f"Total Issues : {len(validation)}")

    if not validation.empty:
        print("\nBy Severity:")
        print(validation["Severity"].value_counts().to_string())
        print("\nBy Rule:")
        print(validation["Rule"].value_counts().sort_index().to_string())

        critical_count = (validation["Severity"] == "CRITICAL").sum()
        if critical_count > 0:
            print(f"\n⚠️  {critical_count} CRITICAL failures must be resolved before Day 05.")
        else:
            print("\n✅ No CRITICAL failures.")

    print(f"\nSaved To     : {OUTPUT_FILE}")


if __name__ == "__main__":
    run_validation()