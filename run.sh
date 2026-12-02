#!/usr/bin/env bash
# The one command: from the committed inputs in data/raw/ to figures/compare.png and results/compare_table.csv. Offline.
# Fetching is separate and optional for a reader: python src/fetch_data.py
set -euo pipefail
cd "$(dirname "$0")"
python src/analysis.py
