# check_companies.py

from loader import load_all

datasets = load_all()

companies = datasets["companies.xlsx"]

print(companies["id"].tolist())