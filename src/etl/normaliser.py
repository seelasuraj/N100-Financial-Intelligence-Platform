"""
normaliser.py

Contains all data normalization functions used in the ETL pipeline.
"""

import pandas as pd
import re


def normalize_year(value):
    """
    Convert year values into a standard integer year.

    Examples:
    Mar 2024      -> 2024
    Dec 2023      -> 2023
    Jun 2015      -> 2015
    Sep 2024      -> 2024
    Mar 2023 15   -> 2023
    Mar 2016 9m   -> 2016
    TTM           -> "TTM"
    """

    if pd.isna(value):
        return None

    value = str(value).strip()

    # Keep TTM as-is
    if value.upper() == "TTM":
        return "TTM"

    # Find any 4-digit year
    match = re.search(r"\b(19\d{2}|20\d{2})\b", value)

    if match:
        return int(match.group())

    return None


def normalize_period(value):
    """
    Extract the reporting period/month label from a raw year string.

    This exists because some companies report both an annual figure
    (e.g. "Mar 2024") and an interim figure (e.g. "Sep 2024") in the
    same calendar year. normalize_year() collapses both to 2024, so
    this function preserves the distinguishing month so rows aren't
    treated as duplicates when they represent different periods.

    Examples:
    Mar 2024      -> "Mar"
    Dec 2023      -> "Dec"
    Sep 2024      -> "Sep"
    Mar 2023 15   -> "Mar"
    Mar 2016 9m   -> "Mar"
    TTM           -> "TTM"
    """

    if pd.isna(value):
        return None

    value = str(value).strip()

    if value.upper() == "TTM":
        return "TTM"

    match = re.match(r"([A-Za-z]{3,})", value)

    if match:
        return match.group(1).capitalize()

    return None


def normalize_ticker(value):
    """
    Normalize a company ticker / company_id into a standard form:
    stripped of whitespace and uppercased.

    Examples:
    " tcs "   -> "TCS"
    "wipro"   -> "WIPRO"
    "M&M"     -> "M&M"
    """

    if pd.isna(value):
        return None

    value = str(value).strip().upper()

    if value == "":
        return None

    return value


def normalize_company_name(value):
    """
    Remove extra spaces from company names.
    """

    if pd.isna(value):
        return None

    value = str(value).strip()

    return " ".join(value.split())


def normalize_url(value):
    """
    Normalize website links.
    """

    if pd.isna(value):
        return None

    value = str(value).strip()

    if value == "":
        return None

    if not value.startswith(("http://", "https://")):
        value = "https://" + value

    return value


def normalize_numeric(value):
    """
    Convert numeric values into float.

    Examples:
        "1,250" -> 1250.0
        2500    -> 2500.0
    """

    if pd.isna(value):
        return None

    if isinstance(value, str):

        value = value.replace(",", "")
        value = value.replace("%", "")
        value = value.strip()

    try:
        return float(value)

    except ValueError:
        return None


def normalize_text(value):
    """
    General text cleaning.
    """

    if pd.isna(value):
        return None

    return str(value).strip()


def normalize_column_names(df):
    """
    Convert column names into a standard format.

    Example:

        Company Name

    becomes

        company_name
    """

    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    return df