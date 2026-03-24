"""
File Publisher
--------------
Write processed DataFrames to local CSV or JSON files.
Auto-detects format from the output file extension.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from datapilot.publishers.base import BasePublisher, PublisherRegistry


class FilePublisher(BasePublisher):
    """Write a DataFrame to a local CSV or JSON file.

    The parent directory is created automatically if it doesn't exist.

    Supported extensions:
        ``.csv`` — comma-separated values
        ``.json`` — JSON array of records
        ``.jsonl`` — newline-delimited JSON

    Example::

        publisher = FilePublisher()
        publisher.publish(df, "output/clean_data.csv")
    """

    SUPPORTED_EXTENSIONS = {".csv", ".json", ".jsonl", ".xlsx", ".xls", ".parquet"}

    def publish(self, df: pd.DataFrame, path: str, **kwargs) -> None:
        """Write *df* to *path*.

        Args:
            df: DataFrame to write.
            path: Destination file path (CSV, JSON, Excel, or Parquet).
            **kwargs: Extra keyword arguments forwarded to pandas writer.

        Raises:
            ValueError: If the file extension is not supported.
        """
        out_path = Path(path)
        out_path.parent.mkdir(parents=True, exist_ok=True)

        ext = out_path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"FilePublisher: unsupported extension '{ext}'. "
                f"Supported: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )

        if ext == ".csv":
            index = kwargs.pop("index", False)
            df.to_csv(out_path, index=index, **kwargs)
        elif ext in (".xlsx", ".xls"):
            index = kwargs.pop("index", False)
            df.to_excel(out_path, index=index, **kwargs)
        elif ext == ".parquet":
            index = kwargs.pop("index", False)
            df.to_parquet(out_path, index=index, **kwargs)
        elif ext == ".jsonl":
            df.to_json(out_path, orient="records", lines=True, **kwargs)
        elif ext == ".json":
            df.to_json(out_path, orient="records", indent=2, **kwargs)


from datapilot.core.registry import PublisherRegistry

# Auto-register on import
PublisherRegistry.register("file", FilePublisher)

