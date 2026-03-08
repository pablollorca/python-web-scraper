"""
ScrapeMaster - A professional web scraping toolkit.

Provides a clean, extensible API for scraping websites,
extracting structured data, and exporting results in
multiple formats.
"""

__version__ = "1.0.0"
__author__ = "Pablo Llorca"
__license__ = "MIT"

from scrapemaster.scraper import ScrapeMaster
from scrapemaster.exporters import CSVExporter, JSONExporter, ExcelExporter

__all__ = [
    "ScrapeMaster",
    "CSVExporter",
    "JSONExporter",
    "ExcelExporter",
]
