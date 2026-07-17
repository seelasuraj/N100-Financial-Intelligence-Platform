from loader import load_all

datasets = load_all()

company_ids = set(datasets["companies.xlsx"]["id"])

tables = [
    "profitandloss.xlsx",
    "balancesheet.xlsx",
    "cashflow.xlsx",
    "analysis.xlsx",
    "documents.xlsx",
    "prosandcons.xlsx",
    "financial_ratios.xlsx",
    "market_cap.xlsx",
    "peer_groups.xlsx",
    "sectors.xlsx",
    "stock_prices.xlsx"
]

for table in tables:
    df = datasets[table]

    if "company_id" not in df.columns:
        continue

    invalid = df[~df["company_id"].isin(company_ids)]

    if len(invalid) > 0:
        print("\n" + "=" * 60)
        print(table)
        print(f"Invalid rows: {len(invalid)}")
        print("Company IDs:", sorted(invalid["company_id"].unique()))