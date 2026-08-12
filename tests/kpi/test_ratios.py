def calculate_roe(pat, equity):
    if equity is None or equity <= 0: return None
    return round((pat / equity) * 100, 2)

def calculate_de(debt, equity):
    if equity is None or equity <= 0: return None
    if debt is None or debt < 0: return 0.0
    return round(debt / equity, 2)

def test_roe_positive():
    assert calculate_roe(200, 1000) == 20.0

def test_roe_negative_equity():
    assert calculate_roe(200, -500) is None

def test_de_debt_free():
    assert calculate_de(0, 1000) == 0.0