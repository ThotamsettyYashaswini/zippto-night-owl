# Zippto Night Owl: are late-night orders making or losing money?

India AI Open, Round 2 (Data Analyst, Gen AI). Solo build.

## Answer in one paragraph
On the cost-sheet definition a night order loses **Rs 21.5** (day orders earn **Rs 97.2**), about **Rs 631k** over the 56 nights since launch.
Before the fixed Rs 2,300 store-night cost a night order earns **+Rs 48.7**, so this is a utilisation problem: a night store needs about 47 orders a night
to break even; Bengaluru does 45, Mumbai 40, Gurugram 23, Hyderabad 23. The free-delivery experiment lifts night orders per user by **14.9%**, but the lift fades from +37% in week 1
to about 0% in week 8 (novelty effect) while it costs margin. Recommendation: no free-delivery rollout, and run night delivery on about 10 stores as a 4-week pilot.

## What is where
| Path | What it is |
|---|---|
| `report/Zippto_Night_Owl_Report.pdf` (and `.docx`) | Report: CFO memo (page 1), the 12 answers with queries, data quality, unit economics, experiment, AI judgment, bonus |
| `app.py` | Streamlit dashboard (filters: city, hour band, week, experiment group; city -> store drill-down) |
| `src/clean.py` | Cleaning: UTC to IST, 13 city spellings to 4, duplicates, test orders, refunds folded back, cancelled removed, margin build-up |
| `src/answers.py` | The 12 business questions (pandas) |
| `sql/01_clean_and_model.sql`, `sql/02_answers.sql` | The same cleaning and the 12 questions in DuckDB SQL, run by `src/run_sql.py` as a cross-check |
| `src/experiment.py` | Experiment: randomisation checks, conversion, frequency, AOV, margin, CIs, novelty by week, adjusted effect |
| `src/margin.py` | Margin by night/day, city, hour band; break-even; refund-adjusted margin; 4-week forecast |
| `outputs/` | Result files (JSON/CSV) that the report quotes |
| `data/` | Cleaned orders (gzipped) used by the dashboard |

## Reproduce
1. Download and unzip the dataset into a folder called `raw/` (it is not stored in this repo).
2. `pip install -r requirements-pipeline.txt`
3. `bash run_all.sh raw`  (runs cleaning, the 12 answers in pandas and in SQL, the experiment, margin, charts and the report)
4. `pip install -r requirements.txt` then `streamlit run app.py`

## Key cleaning decisions
- `legacy_pos` rows carry UTC timestamps (end with `Z`, 102,224 rows); they get +5h30m. This matters for the midnight window: 17,710 of them change night/day bucket.
- Duplicates are the same `order_id` appearing twice (3,702); keep one.
- Refunds are separate negative `-R` rows stamped hours later; they are attached to the original order so a night order's refund stays a night refund.
- Night store cost is Rs 2,300 x 16 night-enabled stores x 56 nights, spread over each store-night's orders.
