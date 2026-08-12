def check_dq_rule_null_tickers(df_column):
    return df_column.isnull().sum()

def test_dq_null_tickers():
    import pandas as pd
    s = pd.Series(["TCS", None, "INFY"])
    assert check_dq_rule_null_tickers(s) == 1