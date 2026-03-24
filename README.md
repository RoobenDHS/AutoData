# AutoData 🚀 — Production Grade Data Automation

AutoData is an intelligent, memory-safe, and professional-grade engine for Python data automation. It simplifies complex cleaning, preprocessing, and analysis workflows into single commands.

## ✨ Key Features
- **One-Line Automation**: Simple API for ML Preprocessing and Business Analytics.
- **Dataset Intelligence**: Built-in Advisor detects data health and recommends templates.
- **Production Architecture**: Unified registry, robust exception hierarchy, and memory-safe runtime.
- **Domain Templates**: Specialized pipelines for ML, Analytics, and LLM Document Processing.

## 🚀 Quickstart

Clean any dataset in one line:
```python
import autodata
result = autodata.auto_clean("input.csv", "output.csv")
```

Prepare data for Machine Learning:
```python
import autodata
result = autodata.auto_ml_prep("data.csv", "ready_for_model.csv")
```

Run Data Intelligence Advisor:
```python
import autodata
autodata.analyze_dataset("raw_data.csv")
```

## 🛠 Advanced Usage

For granular control, use the `Pipeline` class:
```python
from autodata import Pipeline

pipe = Pipeline(template="analytics_cleaning")
pipe.set_source("raw.csv")
pipe.set_output("ready.csv")

# Run with built-in performance benchmarking
result = pipe.run()
```

## 📦 Installation
```bash
pip install autodata
```

## 📂 Project Structure
- `autodata/core/`: The core engine (Pipeline, Compiler, Runtime, Optimizer).
- `autodata/simple/`: Professional public façade.
- `autodata/intelligence/`: Suggestion and analysis engine.
- `autodata/benchmark/`: Performance measurement suite.
- `autodata/exceptions/`: Enterprise-grade error hierarchy.
