def normalize_year(raw_year):
    if not raw_year: return None
    s = str(raw_year).strip()
    if len(s) == 4 and s.isdigit(): return int(s)
    if "FY" in s.upper(): return int("20" + s.upper().replace("FY", "").strip()[-2:])
    return None

def test_normalize_year_valid():
    assert normalize_year("2024") == 2024
    assert normalize_year("FY24") == 2024
    assert normalize_year("2023") == 2023

def test_normalize_year_invalid():
    assert normalize_year(None) is None
    assert normalize_year("") is None