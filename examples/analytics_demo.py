"""
datapilot Analytics Demo 🚀
-------------------------
A clean, production-ready example of using datapilot for business analytics.
"""

import datapilot

def main():
    # 1. Analyze the dataset first
    print("--- Analyzing Dataset ---")
    datapilot.analyze_dataset("MESS.csv")

    # 2. Run one-line analytics cleaning
    print("\n--- Running Business Analytics Workflow ---")
    result = datapilot.auto_analytics("MESS.csv", output="analytics_ready.csv")

    if result.success:
        print(f"Success! Processed {result.rows_in} -> {result.rows_out} rows.")
        print(f"Result saved to 'analytics_ready.csv'")

if __name__ == "__main__":
    main()

