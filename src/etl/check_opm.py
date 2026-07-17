import pandas as pd

from loader import load_all

datasets = load_all()

df = datasets["profitandloss.xlsx"]

count = 0

for _, row in df.iterrows():

    if pd.isna(row["operating_profit"]):
        continue

    if pd.isna(row["opm_percentage"]):
        continue

    if row["sales"] == 0:
        continue

    calc = (row["operating_profit"] / row["sales"]) * 100

    diff = abs(calc - row["opm_percentage"])

    if diff > 5:
        print(
            row["id"],
            row["company_id"],
            row["year"],
            "Calculated:", round(calc, 2),
            "Excel:", row["opm_percentage"],
            "Difference:", round(diff, 2)
        )

        count += 1

        if count == 10:
            break