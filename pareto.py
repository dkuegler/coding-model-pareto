#!/usr/bin/env python3
"""coding-model-pareto CLI launcher.

Run without args to scrape data, build dated CSVs, and render the Pareto
frontier figure. Use --ai to delegate assist tasks (e.g. price estimation and
frontier analysis) to a coding model such as Qwen3.8-27B via your configured
provider (see README for model/provider selection). Use --verify-figure to have a
multimodal model check the rendered chart.
"""

import sys

from codingpareto.cli import main

if __name__ == "__main__":
    sys.exit(main())
