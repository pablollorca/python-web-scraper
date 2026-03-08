# ScrapeMaster - Web Scraping Toolkit

![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Version](https://img.shields.io/badge/version-1.0.0-brightgreen.svg)

A professional, batteries-included Python toolkit for web scraping and structured data extraction. Built on top of **requests** and **BeautifulSoup**, ScrapeMaster provides a clean API with automatic retries, rate limiting, and multi-format export out of the box.

---

## Features

- **Simple, Pythonic API** -- scrape a page and extract data in just a few lines.
- **Built-in rate limiting** -- be a good citizen and avoid hammering servers.
- **Automatic retries** with exponential back-off for transient failures.
- **Multiple extraction methods** -- links, tables, text, and arbitrary CSS selectors.
- **Export to CSV, JSON, or Excel** with a single call.
- **CLI included** -- use it from the terminal without writing any code.
- **Context-manager support** for clean resource management.
- **Extensive logging** so you always know what is happening under the hood.

## Installation

```bash
# Clone the repository
git clone https://github.com/pllorca/scrapemaster.git
cd scrapemaster

# Create a virtual environment (recommended)
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install the package in editable mode
pip install -e .
```

## Quick Start

### Python API

```python
from scrapemaster import ScrapeMaster
from scrapemaster.exporters import JSONExporter

# Initialise the scraper
scraper = ScrapeMaster(rate_limit=1.0)

# Fetch and parse a page
soup = scraper.scrape_page("https://quotes.toscrape.com")

# Extract all hyperlinks
links = scraper.extract_links(soup, base_url="https://quotes.toscrape.com")

# Extract visible text
text = scraper.extract_text(soup)

# Extract data with CSS selectors
quotes = scraper.extract_elements(soup, "span.text")

# Export results
exporter = JSONExporter("output/links.json")
exporter.export(links)

# Always close when done (or use a context manager)
scraper.close()
```

### Context Manager

```python
with ScrapeMaster(rate_limit=0.5) as scraper:
    soup = scraper.scrape_page("https://books.toscrape.com")
    tables = scraper.extract_tables(soup)
```

### CLI

```bash
# Extract links and print as JSON
scrapemaster https://example.com --extract links

# Extract tables and save to CSV
scrapemaster https://example.com --extract tables -o tables.csv

# Extract text with a CSS selector and save to Excel
scrapemaster https://example.com --extract text --selector "main" -o content.xlsx

# Verbose output with custom rate limit
scrapemaster https://example.com -e links --rate-limit 2.0 -v
```

Run `scrapemaster --help` for the full list of options.

## Output Formats

| Format | Extension | Exporter Class  | Notes                         |
|--------|-----------|-----------------|-------------------------------|
| CSV    | `.csv`    | `CSVExporter`   | UTF-8 with BOM for Excel      |
| JSON   | `.json`   | `JSONExporter`  | Pretty-printed, UTF-8         |
| Excel  | `.xlsx`   | `ExcelExporter` | Requires `openpyxl`           |

You can also use the factory function:

```python
from scrapemaster.exporters import get_exporter

exporter = get_exporter("csv", "output/data.csv")
exporter.export(records)
```

## Examples

Ready-to-run example scripts live in the `examples/` directory:

| Script               | Description                                    |
|----------------------|------------------------------------------------|
| `scrape_quotes.py`   | Scrape quotes, authors, and tags from quotes.toscrape.com |
| `scrape_books.py`    | Scrape the book catalogue from books.toscrape.com         |

```bash
python examples/scrape_quotes.py --pages 3 --format csv
python examples/scrape_books.py --pages 2 --format xlsx
```

## Project Structure

```
scrapemaster/
├── scrapemaster/
│   ├── __init__.py      # Package metadata and public imports
│   ├── __main__.py      # python -m scrapemaster entry point
│   ├── scraper.py       # Core ScrapeMaster class
│   ├── exporters.py     # CSV / JSON / Excel exporters
│   └── cli.py           # Command-line interface
├── examples/
│   ├── scrape_quotes.py
│   └── scrape_books.py
├── requirements.txt
├── setup.py
├── LICENSE
├── .gitignore
└── README.md
```

## Screenshots

> _Screenshots and demo GIFs will be added here._

## Configuration

`ScrapeMaster` accepts the following constructor arguments:

| Parameter     | Type   | Default | Description                          |
|---------------|--------|---------|--------------------------------------|
| `headers`     | dict   | `None`  | Custom HTTP headers (merged with defaults) |
| `rate_limit`  | float  | `1.0`   | Minimum seconds between requests     |
| `max_retries` | int    | `3`     | Retry attempts for failed requests   |
| `retry_delay` | float  | `2.0`   | Base delay between retries (doubles) |
| `timeout`     | int    | `30`    | Request timeout in seconds           |
| `parser`      | str    | `lxml`  | BeautifulSoup parser backend         |

## Contributing

Contributions are welcome! Please open an issue first to discuss proposed changes.

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/amazing-feature`).
3. Commit your changes (`git commit -m 'Add amazing feature'`).
4. Push to the branch (`git push origin feature/amazing-feature`).
5. Open a Pull Request.

## License

Distributed under the MIT License. See [LICENSE](LICENSE) for details.

---

Built with care by [Pablo Llorca](https://github.com/pllorca).
