"""Package configuration for ScrapeMaster."""

from pathlib import Path

from setuptools import find_packages, setup

HERE = Path(__file__).resolve().parent
README = (HERE / "README.md").read_text(encoding="utf-8")

setup(
    name="scrapemaster",
    version="1.0.0",
    author="Pablo Llorca",
    author_email="pablo@example.com",
    description="A professional, multi-purpose web scraping toolkit.",
    long_description=README,
    long_description_content_type="text/markdown",
    url="https://github.com/pllorca/scrapemaster",
    project_urls={
        "Bug Tracker": "https://github.com/pllorca/scrapemaster/issues",
        "Documentation": "https://github.com/pllorca/scrapemaster#readme",
        "Source Code": "https://github.com/pllorca/scrapemaster",
    },
    license="MIT",
    packages=find_packages(exclude=["tests", "tests.*", "examples"]),
    python_requires=">=3.9",
    install_requires=[
        "requests>=2.31.0",
        "beautifulsoup4>=4.12.0",
        "lxml>=5.0.0",
        "pandas>=2.1.0",
        "openpyxl>=3.1.0",
    ],
    entry_points={
        "console_scripts": [
            "scrapemaster=scrapemaster.cli:main",
        ],
    },
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Programming Language :: Python :: 3.13",
        "Topic :: Internet :: WWW/HTTP",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    keywords="scraping, web-scraper, beautifulsoup, data-extraction",
)
