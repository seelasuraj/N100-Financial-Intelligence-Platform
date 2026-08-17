-- Exploratory SQL Queries for Nifty 100 Platform
-- 1. Top 10 Companies by ROE
SELECT company_id, company_name, roe_percentage 
FROM companies 
ORDER BY roe_percentage DESC 
LIMIT 10;

-- 2. Sector-wise Median ROE and PE
SELECT broad_sector, COUNT(*) as count, AVG(roe_percentage) as avg_roe
FROM companies
GROUP BY broad_sector;

-- 3. Debt to Equity Analysis (Non-Financials)
SELECT company_id, debt_to_equity
FROM financial_ratios
WHERE debt_to_equity > 2.0;
