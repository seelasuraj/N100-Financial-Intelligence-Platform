
# Nifty 100 Financial Intelligence Platform

An institutional-grade equity analytics platform that ingests 10-year historical financials, computes multi-factor valuation models, automates ReportLab PDF tearsheets, performs KMeans ML archetype clustering, and serves data via FastAPI endpoints and an interactive Streamlit dashboard.

## System Components
- Streamlit Dashboard: src/dashboard/app.py
- FastAPI REST Server: src/api/main.py
- ML Clustering: src/analytics/clustering.py
- PDF Tearsheets: src/reports/
- PyTest Suite: tests/

## Quick Start
- Run Tests: python -m pytest tests/ --html=reports/pytest_report.html --self-contained-html
- Launch Dashboard: streamlit run src/dashboard/app.py
- Launch API: uvicorn src.api.main:app --port 8000

