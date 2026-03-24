"""
datapilot ML Preprocessing Demo 🧪
--------------------------------
A clean, production-ready example of preparing data for Machine Learning models.
"""

import datapilot

def main():
    # 1. Run one-line ML preprocessing
    print("--- Running ML Preprocessing Workflow ---")
    result = datapilot.auto_ml_prep("MESS.csv", output="ml_ready.csv")

    if result.success:
        print(f"Success! Processed {result.rows_in} -> {result.rows_out} rows.")
        print(f"ML-ready dataset saved to 'ml_ready.csv'")
        print(f"Features: {result.df.columns.tolist()}")

if __name__ == "__main__":
    main()

