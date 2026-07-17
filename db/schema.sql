-- =================================================================
-- schema.sql
-- Nifty100 Project — SQLite Database Schema
-- Day 04 — Sprint 1
--
-- 11 tables (see note in day04_schema_notes.md re: 10 vs 11 in the
-- sprint doc — market_cap.xlsx is merged into financial_ratios here
-- since it wasn't named as its own table).
--
-- Column names and nullability match what Day 03's loader/validator
-- confirmed against the real Excel files, including the "period"
-- field added to resolve the annual-vs-interim duplicate bug found
-- during Day 03 (see docs/day03_findings.md).
-- =================================================================

PRAGMA foreign_keys = ON;

-- -----------------------------------------------------------------
-- 1. companies — master list, exactly 92 rows
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS companies (
    id                  TEXT PRIMARY KEY,
    company_logo        TEXT,
    company_name        TEXT NOT NULL,
    chart_link          TEXT,
    about_company        TEXT,
    website              TEXT,
    nse_profile          TEXT,
    bse_profile          TEXT,
    face_value           REAL,
    book_value            REAL,
    roce_percentage       REAL,
    roe_percentage        REAL
);

-- -----------------------------------------------------------------
-- 2. profitandloss
-- True grain is (company_id, year, period) — see Day 03 findings.
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS profitandloss (
    id                  INTEGER PRIMARY KEY,
    company_id           TEXT NOT NULL,
    year                  INTEGER NOT NULL,
    period                TEXT,
    sales                 REAL,
    expenses              REAL,
    operating_profit      REAL,
    opm_percentage        REAL,
    other_income          REAL,
    interest              REAL,
    depreciation          REAL,
    profit_before_tax     REAL,
    tax_percentage        REAL,
    net_profit            REAL,
    eps                   REAL,
    dividend_payout       REAL,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE (company_id, year, period)
);

-- -----------------------------------------------------------------
-- 3. balancesheet
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS balancesheet (
    id                  INTEGER PRIMARY KEY,
    company_id           TEXT NOT NULL,
    year                  INTEGER NOT NULL,
    period                TEXT,
    equity_capital        REAL,
    reserves               REAL,
    borrowings             REAL,
    other_liabilities      REAL,
    total_liabilities      REAL,
    fixed_assets           REAL,
    cwip                   REAL,
    investments             REAL,
    other_asset             REAL,
    total_assets            REAL,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE (company_id, year, period)
);

-- -----------------------------------------------------------------
-- 4. cashflow
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cashflow (
    id                  INTEGER PRIMARY KEY,
    company_id           TEXT NOT NULL,
    year                  INTEGER,
    period                TEXT,
    operating_activity    REAL,
    investing_activity    REAL,
    financing_activity    REAL,
    net_cash_flow         REAL,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE (company_id, year, period)
);

-- -----------------------------------------------------------------
-- 5. analysis — one growth-metrics snapshot per covered company
-- (only ~20 companies have this data, not all 92)
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS analysis (
    id                        INTEGER PRIMARY KEY,
    company_id                 TEXT NOT NULL,
    compounded_sales_growth    REAL,
    compounded_profit_growth   REAL,
    stock_price_cagr           REAL,
    roe                        REAL,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE (company_id)
);

-- -----------------------------------------------------------------
-- 6. documents
-- NOTE: HAL/2011 (and possibly similar cases) has two raw rows for
-- the same company_id+year, one with a null annual_report and one
-- with a real URL. The UNIQUE constraint below will reject the
-- second row unless Day 05's load logic coalesces them first
-- (e.g. keep the row where annual_report IS NOT NULL).
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS documents (
    id                  INTEGER PRIMARY KEY,
    company_id           TEXT NOT NULL,
    year                  INTEGER NOT NULL,
    period                TEXT,
    annual_report         TEXT,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE (company_id, year)
);

-- -----------------------------------------------------------------
-- 7. prosandcons — one row per covered company (only 16 companies)
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS prosandcons (
    id            INTEGER PRIMARY KEY,
    company_id     TEXT NOT NULL,
    pros            TEXT,
    cons            TEXT,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE (company_id)
);

-- -----------------------------------------------------------------
-- 8. sectors — exactly one row per company (92 rows)
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sectors (
    id                     INTEGER PRIMARY KEY,
    company_id              TEXT NOT NULL,
    broad_sector             TEXT,
    sub_sector                TEXT,
    index_weight_pct          REAL,
    market_cap_category       TEXT,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE (company_id)
);

-- -----------------------------------------------------------------
-- 9. stock_prices — daily prices, ~5520 rows
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS stock_prices (
    id                  INTEGER PRIMARY KEY,
    company_id           TEXT NOT NULL,
    date                  TEXT NOT NULL,
    open_price             REAL,
    high_price              REAL,
    low_price                REAL,
    close_price               REAL,
    volume                     INTEGER,
    adjusted_close             REAL,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE (company_id, date)
);

-- -----------------------------------------------------------------
-- 10. financial_ratios
-- Merged with market_cap.xlsx columns (market_cap_crore through
-- dividend_yield_pct) — see note at top of file re: 10 vs 11 tables.
-- If market_cap.xlsx is later confirmed to need its own table,
-- split those 6 columns out into a separate market_cap table with
-- the same (company_id, year, period) key.
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS financial_ratios (
    id                              INTEGER PRIMARY KEY,
    company_id                       TEXT NOT NULL,
    year                              INTEGER NOT NULL,
    period                            TEXT,
    net_profit_margin_pct             REAL,
    operating_profit_margin_pct       REAL,
    return_on_equity_pct              REAL,
    debt_to_equity                    REAL,
    interest_coverage                 REAL,
    asset_turnover                    REAL,
    free_cash_flow_cr                 REAL,
    capex_cr                          REAL,
    earnings_per_share                REAL,
    book_value_per_share              REAL,
    dividend_payout_ratio_pct         REAL,
    total_debt_cr                     REAL,
    cash_from_operations_cr           REAL,
    -- merged from market_cap.xlsx:
    market_cap_crore                  REAL,
    enterprise_value_crore            REAL,
    pe_ratio                          REAL,
    pb_ratio                          REAL,
    ev_ebitda                         REAL,
    dividend_yield_pct                REAL,
    FOREIGN KEY (company_id) REFERENCES companies(id),
    UNIQUE (company_id, year, period)
);

-- -----------------------------------------------------------------
-- 11. peer_groups — many-to-many: a company can appear in
-- multiple peer groups, so no uniqueness constraint on company_id
-- -----------------------------------------------------------------
CREATE TABLE IF NOT EXISTS peer_groups (
    id                  INTEGER PRIMARY KEY,
    peer_group_name       TEXT NOT NULL,
    company_id             TEXT NOT NULL,
    is_benchmark            INTEGER, -- 0 or 1
    FOREIGN KEY (company_id) REFERENCES companies(id)
);

-- -----------------------------------------------------------------
-- Indexes for common lookups
-- -----------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_pnl_company        ON profitandloss(company_id);
CREATE INDEX IF NOT EXISTS idx_bs_company          ON balancesheet(company_id);
CREATE INDEX IF NOT EXISTS idx_cf_company          ON cashflow(company_id);
CREATE INDEX IF NOT EXISTS idx_docs_company        ON documents(company_id);
CREATE INDEX IF NOT EXISTS idx_ratios_company       ON financial_ratios(company_id);
CREATE INDEX IF NOT EXISTS idx_prices_company        ON stock_prices(company_id);
CREATE INDEX IF NOT EXISTS idx_prices_date            ON stock_prices(date);
CREATE INDEX IF NOT EXISTS idx_peer_groups_company     ON peer_groups(company_id);