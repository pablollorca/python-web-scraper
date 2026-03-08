"""
Data exporters for ScrapeMaster.

Each exporter takes a list of dictionaries (records) and writes them to
a file in the corresponding format.  All exporters share a common
``export()`` interface so they can be used interchangeably.
"""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

import pandas as pd

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Type aliases
# ---------------------------------------------------------------------------

Records = List[Dict[str, Any]]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _ensure_parent(path: Path) -> None:
    """Create parent directories for *path* if they don't exist."""
    path.parent.mkdir(parents=True, exist_ok=True)


def _normalise_records(data: Any) -> Records:
    """Best-effort conversion of various data shapes to a flat record list.

    Supports:
    * ``list[dict]`` -- returned as-is.
    * ``list[list]`` -- converted assuming the first sub-list contains
      column headers.
    * ``dict`` -- wrapped in a single-element list.
    """
    if isinstance(data, list) and data:
        first = data[0]
        if isinstance(first, dict):
            return data
        if isinstance(first, (list, tuple)):
            # Treat the first row as headers
            headers = [str(h) for h in first]
            return [
                dict(zip(headers, row))
                for row in data[1:]
            ]
    if isinstance(data, dict):
        return [data]

    return data  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# CSV exporter
# ---------------------------------------------------------------------------


class CSVExporter:
    """Export records to a CSV file.

    Parameters
    ----------
    filepath : str or Path
        Destination file path.
    delimiter : str, optional
        Column delimiter. Defaults to ``","``.
    encoding : str, optional
        File encoding. Defaults to ``"utf-8-sig"`` which adds a BOM so
        Excel on Windows opens the file correctly.

    Examples
    --------
    >>> exporter = CSVExporter("output/results.csv")
    >>> exporter.export([{"title": "Hello", "url": "https://example.com"}])
    """

    def __init__(
        self,
        filepath: Union[str, Path],
        *,
        delimiter: str = ",",
        encoding: str = "utf-8-sig",
    ) -> None:
        self.filepath = Path(filepath)
        self.delimiter = delimiter
        self.encoding = encoding

    def export(self, data: Records) -> Path:
        """Write *data* to a CSV file and return the path.

        Parameters
        ----------
        data : list of dict
            Each dictionary becomes one row.

        Returns
        -------
        Path
            Absolute path to the written file.
        """
        records = _normalise_records(data)
        if not records:
            logger.warning("No data to export")
            return self.filepath

        _ensure_parent(self.filepath)

        fieldnames = list(records[0].keys())
        with open(self.filepath, "w", newline="", encoding=self.encoding) as fh:
            writer = csv.DictWriter(
                fh, fieldnames=fieldnames, delimiter=self.delimiter
            )
            writer.writeheader()
            writer.writerows(records)

        logger.info("Exported %d records to %s", len(records), self.filepath)
        return self.filepath.resolve()


# ---------------------------------------------------------------------------
# JSON exporter
# ---------------------------------------------------------------------------


class JSONExporter:
    """Export records to a JSON file.

    Parameters
    ----------
    filepath : str or Path
        Destination file path.
    indent : int, optional
        Pretty-print indentation level. Defaults to ``2``.
    encoding : str, optional
        File encoding. Defaults to ``"utf-8"``.

    Examples
    --------
    >>> exporter = JSONExporter("output/results.json")
    >>> exporter.export([{"title": "Hello"}])
    """

    def __init__(
        self,
        filepath: Union[str, Path],
        *,
        indent: int = 2,
        encoding: str = "utf-8",
    ) -> None:
        self.filepath = Path(filepath)
        self.indent = indent
        self.encoding = encoding

    def export(self, data: Records) -> Path:
        """Write *data* to a JSON file and return the path.

        Parameters
        ----------
        data : list of dict
            The data to serialise.

        Returns
        -------
        Path
            Absolute path to the written file.
        """
        records = _normalise_records(data)

        _ensure_parent(self.filepath)

        with open(self.filepath, "w", encoding=self.encoding) as fh:
            json.dump(records, fh, indent=self.indent, ensure_ascii=False)

        logger.info("Exported %d records to %s", len(records), self.filepath)
        return self.filepath.resolve()


# ---------------------------------------------------------------------------
# Excel exporter
# ---------------------------------------------------------------------------


class ExcelExporter:
    """Export records to an Excel ``.xlsx`` workbook.

    Requires *pandas* and *openpyxl*.

    Parameters
    ----------
    filepath : str or Path
        Destination file path (should end in ``.xlsx``).
    sheet_name : str, optional
        Worksheet name. Defaults to ``"Sheet1"``.

    Examples
    --------
    >>> exporter = ExcelExporter("output/results.xlsx")
    >>> exporter.export([{"title": "Hello", "price": 9.99}])
    """

    def __init__(
        self,
        filepath: Union[str, Path],
        *,
        sheet_name: str = "Sheet1",
    ) -> None:
        self.filepath = Path(filepath)
        self.sheet_name = sheet_name

    def export(self, data: Records) -> Path:
        """Write *data* to an Excel workbook and return the path.

        Parameters
        ----------
        data : list of dict
            Each dictionary becomes one row.

        Returns
        -------
        Path
            Absolute path to the written file.
        """
        records = _normalise_records(data)

        _ensure_parent(self.filepath)

        df = pd.DataFrame(records)
        df.to_excel(
            self.filepath,
            index=False,
            sheet_name=self.sheet_name,
            engine="openpyxl",
        )

        logger.info("Exported %d records to %s", len(records), self.filepath)
        return self.filepath.resolve()


# ---------------------------------------------------------------------------
# Factory helper
# ---------------------------------------------------------------------------


EXPORTERS = {
    "csv": CSVExporter,
    "json": JSONExporter,
    "xlsx": ExcelExporter,
    "excel": ExcelExporter,
}


def get_exporter(
    fmt: str,
    filepath: Union[str, Path],
    **kwargs: Any,
) -> Union[CSVExporter, JSONExporter, ExcelExporter]:
    """Return the appropriate exporter for a given format string.

    Parameters
    ----------
    fmt : str
        One of ``"csv"``, ``"json"``, ``"xlsx"`` / ``"excel"``.
    filepath : str or Path
        Destination file path.
    **kwargs
        Forwarded to the exporter constructor.

    Returns
    -------
    CSVExporter or JSONExporter or ExcelExporter

    Raises
    ------
    ValueError
        If *fmt* is not recognised.
    """
    key = fmt.lower().strip(".")
    cls = EXPORTERS.get(key)
    if cls is None:
        supported = ", ".join(sorted(EXPORTERS))
        raise ValueError(
            f"Unknown export format '{fmt}'. Supported: {supported}"
        )
    return cls(filepath, **kwargs)
