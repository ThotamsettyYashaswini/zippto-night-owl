#!/usr/bin/env bash
# Reproduce everything. Usage: bash run_all.sh path/to/unzipped/dataset
set -euo pipefail
RAW="${1:-raw}"
mkdir -p outputs report/charts data
python src/clean.py "$RAW" outputs
python src/answers.py outputs "$RAW"
python src/experiment.py outputs "$RAW"
python src/margin.py outputs "$RAW"
python src/run_sql.py "$RAW"          # same 12 answers again in SQL (DuckDB) as a cross-check
python src/charts.py outputs report/charts
python src/build_report.py outputs report
cp outputs/orders_clean.csv.gz outputs/store_nights.csv data/   # files the dashboard reads
cp "$RAW/experiment_assignment.csv" data/
echo "Done. Dashboard: streamlit run app.py"
