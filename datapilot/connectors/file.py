"""
File Connector
--------------
Reads CSV and JSON files into a pandas DataFrame.
Auto-detects format from file extension.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from datapilot.connectors.base import BaseConnector, ConnectorRegistry


class FileConnector(BaseConnector):
    """Read data from local CSV or JSON files.

    Args:
        path: Path to the source file.
        encoding: File encoding. Default ``"utf-8"``.
        **read_kwargs: Extra kwargs forwarded to ``pd.read_csv`` / ``pd.read_json``.

    Example::

        connector = FileConnector(path="data.csv")
        connector.connect()
        df = connector.read()
        connector.close()
    """

    SUPPORTED_EXTENSIONS = {".csv", ".json", ".jsonl", ".xlsx", ".xls", ".parquet"}

    def __init__(
        self,
        path: str,
        encoding: str = "utf-8",
        **read_kwargs,
    ) -> None:
        self._path = Path(path)
        self._encoding = encoding
        self._read_kwargs = read_kwargs
        self._df: Optional[pd.DataFrame] = None

    def connect(self) -> FileConnector:
        """Validate the file exists and has a supported extension."""
        if not self._path.exists():
            raise FileNotFoundError(
                f"datapilot FileConnector: file not found — '{self._path}'"
            )
        ext = self._path.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"datapilot FileConnector: unsupported extension '{ext}'. "
                f"Supported: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )
        return self

    def read(self) -> pd.DataFrame:
        """Read and return the file contents as a DataFrame."""
        ext = self._path.suffix.lower()
        
        if ext == ".csv":
            # Try multiple encodings for CSVs as they often deviate from UTF-8
            encodings = [self._encoding, "latin1", "iso-8859-1", "cp1252"]
            last_error = None
            for enc in encodings:
                try:
                    self._df = pd.read_csv(
                        self._path, encoding=enc, **self._read_kwargs
                    )
                    self._encoding = enc  # Memoize successful encoding
                    return self._df
                except (UnicodeDecodeError, LookupError) as e:
                    last_error = e
            raise RuntimeError(
                f"datapilot: Could not decode CSV with any standard encoding. "
                f"Try passing a specific 'encoding' parameter. Last error: {last_error}"
            )
            
        elif ext in (".xlsx", ".xls"):
            self._df = pd.read_excel(self._path, **self._read_kwargs)
        elif ext == ".parquet":
            self._df = pd.read_parquet(self._path, **self._read_kwargs)
        elif ext in (".json", ".jsonl"):
            orient = "records" if ext == ".jsonl" else None
            try:
                self._df = pd.read_json(
                    self._path,
                    encoding=self._encoding,
                    orient=orient,
                    **self._read_kwargs,
                )
            except ValueError:
                # Fallback: try lines mode for .json too
                self._df = pd.read_json(
                    self._path,
                    encoding=self._encoding,
                    lines=True,
                    **self._read_kwargs,
                )
        return self._df  # type: ignore[return-value]

    def close(self) -> None:
        """No persistent connection to release."""
        self._df = None


from datapilot.core.registry import ConnectorRegistry

# Auto-register on import
ConnectorRegistry.register("file", FileConnector)

