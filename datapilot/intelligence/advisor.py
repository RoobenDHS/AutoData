"""
datapilot Intelligence Advisor
---------------------------
Proactive dataset analysis and suggestion engine.
Detects data patterns and recommends the optimal processing template.
"""

from __future__ import annotations
import pandas as pd
from typing import Union, List, Optional
from datapilot.utils.logger import get_logger

logger = get_logger()

class IntelligenceAdvisor:
    """Analyzes datasets and provides actionable processing recommendations."""

    def __init__(self, data: Union[str, pd.DataFrame]):
        self.df = self._ensure_df(data)
        self.report = []

    def _ensure_df(self, data) -> pd.DataFrame:
        if isinstance(data, pd.DataFrame):
            return data
        from datapilot.connectors.file import FileConnector
        return FileConnector(data).connect().read()

    def analyze(self):
        """Perform full profile and generate report."""
        rows, cols = self.df.shape
        self.report.append(f"    Dataset Size: {rows:,} rows x {cols} columns")

        # 1. Null Detection
        high_nulls = [c for c in self.df.columns if self.df[c].isnull().mean() > 0.05]
        if high_nulls:
            self.report.append(f"  [!]  HIGH NULL COUNT: {high_nulls} have >5% missing data.")
            logger.warning(f"HIGH NULL COUNT: {high_nulls} have >5% missing data.")

        # 2. Skewness Detection
        numeric_df = self.df.select_dtypes(include=['number'])
        high_skew = [c for c in numeric_df.columns if abs(numeric_df[c].skew()) > 3.0]
        if high_skew:
            self.report.append(f"  [!]  SKEW DETECTED: Columns {high_skew} are highly skewed (>3.0).")
            logger.warning(f"SKEW DETECTED: Columns {high_skew} are highly skewed (>3.0).")

        # 3. Recommendation
        recommendation = self._recommend_template()
        self.report.append(f"\nRECOMMENDED TEMPLATE: {recommendation['template']}")
        self.report.append(f"    Targeting: {recommendation['workflow']} workflow.")

        return self.report

    def _recommend_template(self) -> dict:
        """Heuristic-based template selection."""
        cols = self.df.columns.tolist()
        
        # LLM Detection (Large text fields)
        text_cols = self.df.select_dtypes(include=['object']).columns
        is_llm = any(self.df[c].astype(str).str.len().mean() > 100 for c in text_cols)
        
        if is_llm:
            return {"template": "llm_processing", "workflow": "unstructured_text_ai"}
            
        # Time Series / Analytics Detection
        date_cols = [c for c in cols if "date" in c.lower() or "time" in c.lower()]
        if date_cols:
            return {"template": "analytics_cleaning", "workflow": "time_series_analytics"}
            
        # Default to ML Preprocess for tabular data
        return {"template": "ml_preprocess", "workflow": "tabular_ml_modeling"}

    def print_report(self):
        print("\n--- datapilot Intelligence Advisor Report ---")
        for line in self.report:
            print(line)
        print("\n--- End of Report ---\n")

def analyze_dataset(data: Union[str, pd.DataFrame]):
    """Public helper to run the advisor."""
    advisor = IntelligenceAdvisor(data)
    advisor.analyze()
    advisor.print_report()

