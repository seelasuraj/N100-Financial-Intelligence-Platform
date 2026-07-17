import os
import pandas as pd

from normaliser import (
    normalize_year,
    normalize_period,
    normalize_company_name,
    normalize_url,
    normalize_numeric,
    normalize_column_names
)

RAW_DATA = "data/raw"

CORE_DATASETS = [
    "companies.xlsx",
    "profitandloss.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "analysis.xlsx",
    "documents.xlsx",
    "prosandcons.xlsx"
]

SUPPLEMENTARY_DATASETS = [
    "financial_ratios.xlsx",
    "market_cap.xlsx",
    "peer_groups.xlsx",
    "sectors.xlsx",
    "stock_prices.xlsx"
]


def load_dataset(file_name):
    """
    Load a single Excel file and apply normalization.
    """

    path = os.path.join(RAW_DATA, file_name)

    header = 1 if file_name in CORE_DATASETS else 0

    df = pd.read_excel(path, header=header)

    # Normalize column names
    df = normalize_column_names(df)

    # Capture the reporting period (e.g. "Mar", "Sep", "TTM") BEFORE
    # normalize_year collapses the raw string down to just a year number.
    # This preserves the distinction between annual and interim reports
    # that would otherwise land on the same (company_id, year) pair.
    if "year" in df.columns:
        df["period"] = df["year"].apply(normalize_period)
        df["year"] = df["year"].apply(normalize_year)

    # Normalize company names
    if "company_name" in df.columns:
        df["company_name"] = df["company_name"].apply(
            normalize_company_name
        )

    # Normalize website
    if "website" in df.columns:
        df["website"] = df["website"].apply(normalize_url)

    # Normalize numeric columns
    keywords = [
        "sales",
        "profit",
        "expenses",
        "price",
        "value",
        "percentage",
        "ratio",
        "margin",
        "yield",
        "equity",
        "assets",
        "liabilities",
        "cash",
        "volume",
        "borrowings",
        "interest"
    ]

    for col in df.columns:

        if any(word in col for word in keywords):
            df[col] = df[col].apply(normalize_numeric)

    # Remove exact duplicate rows (identical data, different "id").
    # These come from accidentally duplicated blocks in the source
    # spreadsheets, not from legitimate repeat entries.
    dedup_cols = [c for c in df.columns if c != "id"]

    if dedup_cols:
        before = len(df)
        df = df.drop_duplicates(subset=dedup_cols, keep="first").reset_index(drop=True)
        removed = before - len(df)

        if removed > 0:
            print(f"  Removed {removed} exact duplicate row(s) from {file_name}")

    return df


def load_all():
    """
    Load every dataset and print a summary.
    """

    datasets = {}
    summary = []

    files = CORE_DATASETS + SUPPLEMENTARY_DATASETS

    for file in files:

        print("=" * 70)
        print(f"Loading: {file}")

        df = load_dataset(file)

        datasets[file] = df

        print("Rows:", df.shape[0])
        print("Columns:", df.shape[1])

        print("\nColumns:")
        print(df.columns.tolist())

        print("\nMissing Values:")
        print(df.isnull().sum())

        print("\nDuplicate Rows:")
        print(df.duplicated().sum())

        summary.append({
            "Dataset": file,
            "Rows": df.shape[0],
            "Columns": df.shape[1],
            "Null Values": int(df.isnull().sum().sum()),
            "Duplicate Rows": int(df.duplicated().sum())
        })

        print()

    summary_df = pd.DataFrame(summary)

    print("\n================ DATASET SUMMARY ================\n")
    print(summary_df)

    return datasets


if __name__ == "__main__":
    load_all()