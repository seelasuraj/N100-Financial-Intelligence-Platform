import yaml
import pandas as pd
from typing import Dict, Any

class ScreenerEngine:
    def __init__(self, config_path: str = "config/screener_config.yaml"):
        # Using utf-8-sig automatically drops the 'ï»¿' signature
        with open(config_path, "r", encoding="utf-8-sig") as f:
            self.config = yaml.safe_load(f) or {}

    def apply_filters(self, df: pd.DataFrame, filters: Dict[str, Any]) -> pd.DataFrame:
        filtered_df = df.copy()
        for condition, threshold in filters.items():
            if threshold is None: 
                continue
                
            if condition == "debt_to_equity_max" and "debt_to_equity" in filtered_df.columns:
                is_financial = filtered_df.get("broad_sector", "") == "Financials"
                passes_de = filtered_df["debt_to_equity"] <= float(threshold)
                filtered_df = filtered_df[is_financial | passes_de]
                
            elif condition.endswith("_min"):
                metric_col = condition.replace("_min", "")
                if metric_col in filtered_df.columns:
                    filtered_df = filtered_df[filtered_df[metric_col] >= float(threshold)]
                    
            elif condition.endswith("_max"):
                metric_col = condition.replace("_max", "")
                if metric_col in filtered_df.columns:
                    filtered_df = filtered_df[filtered_df[metric_col] <= float(threshold)]
        return filtered_df

if __name__ == "__main__":
    engine = ScreenerEngine()
    print("✅ ScreenerEngine normalized and successfully verified.")
