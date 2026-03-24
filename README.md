# DataPilot 🚀 — Production Grade Data Automation

DataPilot is an intelligent, memory-safe, and professional-grade engine for Python data automation. It simplifies complex cleaning, preprocessing, and analysis workflows into single commands.

## ✨ Key Features
- **One-Line Automation**: Simple API for ML Preprocessing and Business Analytics.
- **Dataset Intelligence**: Built-in Advisor detects data health and recommends templates.
- **Production Architecture**: Unified registry, robust exception hierarchy, and memory-safe runtime.
- **Domain Templates**: Specialized pipelines for ML, Analytics, and LLM Document Processing.

## 🚀 Quickstart

Clean any dataset in one line:
```python
import datapilot
result = datapilot.auto_clean("input.csv", "output.csv")
```

Prepare data for Machine Learning:
```python
import datapilot
result = datapilot.auto_ml_prep("data.csv", "ready_for_model.csv")
```

Run Data Intelligence Advisor:
```python
import datapilot
datapilot.analyze_dataset("raw_data.csv")
```

## 🛠 Advanced Usage

For granular control, use the `Pipeline` class:
```python
from datapilot import Pipeline

pipe = Pipeline(template="analytics_cleaning")
pipe.set_source("raw.csv")
pipe.set_output("ready.csv")

# Run with built-in performance benchmarking
result = pipe.run()
```

## 📦 Installation
```bash
pip install datapilot
```

## 📂 Project Structure
- `datapilot/core/`: The core engine (Pipeline, Compiler, Runtime, Optimizer).
- `datapilot/simple/`: Professional public façade.
- `datapilot/intelligence/`: Suggestion and analysis engine.
- `datapilot/benchmark/`: Performance measurement suite.
- `datapilot/exceptions/`: Enterprise-grade error hierarchy.
