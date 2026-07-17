import pandas as pd

df = pd.read_csv("output/validation_failures.csv")

print(df["Rule"].value_counts())