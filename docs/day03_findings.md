# Day 03 — Data Quality Findings

Generated after running the full 16-rule validator against all 12 source files.
This documents every known CRITICAL finding, why it exists, and what to do
about it in later sprints. None of these represent bugs in the ETL code as
of Day 03 — they are properties of the source data that later steps need
to account for.

---

## Finding 1 — 9 companies are out of scope

**Rule:** DQ-03 (Foreign Key integrity)
**Count:** 438 CRITICAL rows across 7 tables

`companies.xlsx` intentionally contains exactly 92 companies (per sprint
exit criteria: `SELECT COUNT(*) FROM companies` must equal 92). However,
several supplementary files contain rows for the *full* Nifty 100,
including 9 tickers not present in the 92-company master list:

```
AGTL, ULTRACEMCO, UNIONBANK, UNITDSPR, VBL, VEDL, WIPRO, ZOMATO, ZYDUSLIFE
```

**Note:** `AGTL` appears only once (in `cashflow.xlsx`) and may be a typo
for `ATGL` (Adani Total Gas, which *is* in the 92-company list). Worth a
manual spot-check before Day 05.

**Action for Day 05:** During the full load, filter out any row whose
`company_id` is not in the `companies` table. Log every filtered row to
`load_audit.csv` as a rejection, with the reason
`"company_id not in scope"`. Do not attempt to add these companies to
`companies.xlsx` — the 92-count is a fixed project boundary.

---

## Finding 2 — Same 9 companies also drive most of DQ-02

**Rule:** DQ-02 (company_id + year + period uniqueness)
**Count:** 68 CRITICAL rows across `balancesheet.xlsx`, `cashflow.xlsx`,
`documents.xlsx`, `financial_ratios.xlsx`

The remaining DQ-02 duplicates (after fixing the period-collapsing bug —
see Finding 4) are almost entirely rows belonging to the same 9 out-of-scope
companies from Finding 1. Their raw `year` values don't consistently include
the reporting-period text (e.g. `Mar`/`Sep`) the way in-scope companies' data
does, so their annual and interim rows can collapse into apparent duplicates.

**Action for Day 05:** No separate fix needed. Once Finding 1's filter is
applied at load time, these rows are removed before DQ-02 ever sees them,
and this finding resolves automatically.

---

## Finding 3 — ADANIENSOL 2014 has all-zero financials

**Rule:** DQ-06 (positive sales check)
**Count:** 1 CRITICAL row

`profitandloss.xlsx`, row id 86: `ADANIENSOL / 2014` has `sales = 0` and
every other P&L figure at `0` or null. This is likely a genuine early
reporting period for the company (Adani Energy Solutions, formerly Adani
Transmission) before meaningful operations, rather than a data error.

**Action for Day 06:** Include this row in the manual review of 5 random
companies / "companies with <5 years" check. Confirm with a second source
(e.g. the company's actual 2014 filings) whether this is a legitimate
zero-activity year or should be excluded from the loaded dataset.

---

## Finding 4 — Fixed: annual vs. interim periods were colliding (RESOLVED)

**Rule:** DQ-02
**Original count:** 596 CRITICAL rows → reduced to 68 (Finding 2)

Root cause: `normalize_year()` extracts only the numeric year from strings
like `"Mar 2024"` and `"Sep 2024"`, discarding the month. Several companies
report both an annual figure (`Mar`) and an interim figure (`Sep`) in the
same calendar year, which were colliding into false duplicates under the
old `(company_id, year)` primary key.

**Fix applied:** Added `normalize_period()` to `normaliser.py`, captured
as a new `period` column in `loader.py`, and updated `dq02_company_year()`
in `validator.py` to check uniqueness on `(company_id, year, period)`.

**Follow-up for Day 04:** Add a `period` column to the `balancesheet`,
`profitandloss`, `cashflow`, and `financial_ratios` tables in `schema.sql`.
The true primary key for these tables is `(company_id, year, period)`, not
`(company_id, year)`.

---

## Finding 5 — Fixed: duplicated row blocks in source spreadsheets (RESOLVED)

**Rule:** DQ-16 (full-row duplicate detection)
**Original count:** 368 WARNING rows → 0 after fix

Several source Excel files contained exact duplicate row blocks (identical
data, different `id` values) — e.g. `ASIANPAINT` balance sheet rows 253–265
were copy-pasted as rows 266–278. This affected:

| Table | Duplicate rows removed |
|---|---|
| `profitandloss.xlsx` | 13 |
| `balancesheet.xlsx` | 87 |
| `cashflow.xlsx` | 12 |
| `financial_ratios.xlsx` | 108 |

**Fix applied:** `loader.py` now drops exact duplicate rows (comparing all
columns except `id`) after normalization, keeping the first occurrence.
This is why current row counts (e.g. balance sheet: 1225) are lower than
the sprint doc's approximate targets (`~1312`) — the `~` was intentionally
approximate, and the corrected counts are more accurate.

---

## Summary for Day 03 sign-off

- 16/16 DQ rules implemented and running (`src/etl/validator.py`)
- `output/validation_failures.csv` generated with full severity breakdown
- All CRITICAL findings are understood and have a documented owner/resolution
  (Day 05 load filtering, or Day 06 manual review) — none are unexplained
- Two real ETL bugs found and fixed during validation (Findings 4 and 5)