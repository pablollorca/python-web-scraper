"""Allow running ScrapeMaster as ``python -m scrapemaster``."""

import sys

from scrapemaster.cli import main

sys.exit(main())
