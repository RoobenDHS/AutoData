"""
datapilot LLM Document Processing Demo 🤖
----------------------------------------
A clean, production-ready example of preparing text data for LLMs and Vector DBs.
"""

import datapilot

def main():
    # Use the Pipeline object for more control over the LLM workflow
    print("--- Running LLM Document Processing ---")
    
    # Example small document sample
    import pandas as pd
    df = pd.DataFrame({"text": ["This is a very long document about AI...", "Short text."] * 50})
    
    pipe = datapilot.Pipeline(template="llm_processing")
    pipe.set_source(df=df)
    pipe.set_output(None) # Memory-only mode for demo
    
    result = pipe.run()

    if result.success:
        print(f"Success! Created {result.rows_out} text chunks for indexing.")
        print(f"Sample Chunks: {result.df['text'].iloc[0:2].tolist()}")

if __name__ == "__main__":
    main()

