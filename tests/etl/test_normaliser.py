"""
tests/etl/test_normaliser.py

Unit tests for src/etl/normaliser.py

Run from the project root with:
    pytest tests/etl/test_normaliser.py -v
"""

import os
import sys

# Make src/etl importable without needing a package structure
sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "..", "src", "etl")
)

import math
import pandas as pd
import pytest

from normaliser import (
    normalize_year,
    normalize_period,
    normalize_ticker,
    normalize_company_name,
    normalize_url,
    normalize_numeric,
    normalize_text,
    normalize_column_names,
)


# =============================================================
# normalize_year — 20 tests
# =============================================================

class TestNormalizeYear:

    def test_mar_2024(self):
        assert normalize_year("Mar 2024") == 2024

    def test_dec_2023(self):
        assert normalize_year("Dec 2023") == 2023

    def test_jun_2015(self):
        assert normalize_year("Jun 2015") == 2015

    def test_sep_2024(self):
        assert normalize_year("Sep 2024") == 2024

    def test_mar_2023_with_trailing_number(self):
        assert normalize_year("Mar 2023 15") == 2023

    def test_mar_2016_with_9m_suffix(self):
        assert normalize_year("Mar 2016 9m") == 2016

    def test_ttm_uppercase(self):
        assert normalize_year("TTM") == "TTM"

    def test_ttm_lowercase(self):
        assert normalize_year("ttm") == "TTM"

    def test_ttm_mixed_case(self):
        assert normalize_year("Ttm") == "TTM"

    def test_plain_integer_year(self):
        assert normalize_year(2024) == 2024

    def test_plain_string_year(self):
        assert normalize_year("2024") == 2024

    def test_year_with_extra_whitespace(self):
        assert normalize_year("  Mar 2024  ") == 2024

    def test_none_input_returns_none(self):
        assert normalize_year(None) is None

    def test_nan_input_returns_none(self):
        assert normalize_year(float("nan")) is None

    def test_pandas_na_returns_none(self):
        assert normalize_year(pd.NA) is None

    def test_no_year_found_returns_none(self):
        assert normalize_year("no year here") is None

    def test_empty_string_returns_none(self):
        assert normalize_year("") is None

    def test_1900s_year_matches(self):
        assert normalize_year("Mar 1998") == 1998

    def test_out_of_range_number_not_matched(self):
        # A 3-digit number should not be picked up as a year
        assert normalize_year("Q3 24") is None

    def test_month_only_no_year_returns_none(self):
        assert normalize_year("March") is None


# =============================================================
# normalize_ticker — 15 tests
# =============================================================

class TestNormalizeTicker:

    def test_lowercase_ticker_uppercased(self):
        assert normalize_ticker("wipro") == "WIPRO"

    def test_already_uppercase_unchanged(self):
        assert normalize_ticker("WIPRO") == "WIPRO"

    def test_leading_whitespace_stripped(self):
        assert normalize_ticker("  TCS") == "TCS"

    def test_trailing_whitespace_stripped(self):
        assert normalize_ticker("TCS  ") == "TCS"

    def test_leading_and_trailing_whitespace_stripped(self):
        assert normalize_ticker("  tcs  ") == "TCS"

    def test_mixed_case_ticker(self):
        assert normalize_ticker("TaTaStEeL") == "TATASTEEL"

    def test_ticker_with_ampersand_preserved(self):
        assert normalize_ticker("m&m") == "M&M"

    def test_ticker_with_hyphen_preserved(self):
        assert normalize_ticker("bajaj-auto") == "BAJAJ-AUTO"

    def test_numeric_ticker_id(self):
        assert normalize_ticker(12345) == "12345"

    def test_none_input_returns_none(self):
        assert normalize_ticker(None) is None

    def test_nan_input_returns_none(self):
        assert normalize_ticker(float("nan")) is None

    def test_empty_string_returns_none(self):
        assert normalize_ticker("") is None

    def test_whitespace_only_returns_none(self):
        assert normalize_ticker("   ") is None

    def test_single_char_ticker(self):
        assert normalize_ticker("a") == "A"

    def test_idempotent_on_already_normalized_value(self):
        once = normalize_ticker("wipro")
        twice = normalize_ticker(once)
        assert once == twice == "WIPRO"


# =============================================================
# normalize_period — extra coverage (added for the Day 03 fix)
# =============================================================

class TestNormalizePeriod:

    def test_mar_2024_period(self):
        assert normalize_period("Mar 2024") == "Mar"

    def test_sep_2024_period(self):
        assert normalize_period("Sep 2024") == "Sep"

    def test_dec_2023_period(self):
        assert normalize_period("Dec 2023") == "Dec"

    def test_ttm_period(self):
        assert normalize_period("TTM") == "TTM"

    def test_mar_2016_9m_period(self):
        assert normalize_period("Mar 2016 9m") == "Mar"

    def test_plain_year_returns_none(self):
        # No month text present — nothing to extract
        assert normalize_period("2024") is None

    def test_none_input_returns_none(self):
        assert normalize_period(None) is None


# =============================================================
# normalize_company_name
# =============================================================

class TestNormalizeCompanyName:

    def test_collapses_multiple_spaces(self):
        assert normalize_company_name("Tata   Steel") == "Tata Steel"

    def test_strips_leading_trailing_whitespace(self):
        assert normalize_company_name("  Infosys  ") == "Infosys"

    def test_none_input_returns_none(self):
        assert normalize_company_name(None) is None


# =============================================================
# normalize_url
# =============================================================

class TestNormalizeUrl:

    def test_adds_https_prefix_if_missing(self):
        assert normalize_url("example.com") == "https://example.com"

    def test_preserves_existing_https(self):
        assert normalize_url("https://example.com") == "https://example.com"

    def test_preserves_existing_http(self):
        assert normalize_url("http://example.com") == "http://example.com"

    def test_none_input_returns_none(self):
        assert normalize_url(None) is None

    def test_empty_string_returns_none(self):
        assert normalize_url("") is None


# =============================================================
# normalize_numeric
# =============================================================

class TestNormalizeNumeric:

    def test_removes_commas(self):
        assert normalize_numeric("1,250") == 1250.0

    def test_removes_percent_sign(self):
        assert normalize_numeric("45%") == 45.0

    def test_plain_number_passthrough(self):
        assert normalize_numeric(2500) == 2500.0

    def test_none_input_returns_none(self):
        assert normalize_numeric(None) is None

    def test_invalid_string_returns_none(self):
        assert normalize_numeric("not a number") is None


# =============================================================
# normalize_column_names
# =============================================================

class TestNormalizeColumnNames:

    def test_lowercases_and_replaces_spaces(self):
        df = pd.DataFrame(columns=["Company Name", "Total Assets"])
        df = normalize_column_names(df)
        assert list(df.columns) == ["company_name", "total_assets"]

    def test_strips_whitespace_in_column_names(self):
        df = pd.DataFrame(columns=[" ID ", " Year"])
        df = normalize_column_names(df)
        assert list(df.columns) == ["id", "year"]