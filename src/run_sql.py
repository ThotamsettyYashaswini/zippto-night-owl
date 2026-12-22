"""Runs the SQL files in DuckDB so every number in the report can be reproduced. python src/run_sql.py <raw_dir>"""
import sys, duckdb, pathlib
raw = sys.argv[1]; here = pathlib.Path(__file__).resolve().parent.parent / 'sql'
con = duckdb.connect()
def run(fn, show):
    sql = (here / fn).read_text().replace('{RAW}', raw)
    sql = '\n'.join(l for l in sql.splitlines() if not l.strip().startswith('--'))  # drop comment lines first
    for stmt in [s.strip() for s in sql.split(';') if s.strip()]:
        r = con.execute(stmt)
        if show and stmt.upper().lstrip().startswith(('SELECT', 'WITH')):
            print(r.df().to_string(index=False)); print()
run('01_clean_and_model.sql', False)
run('02_answers.sql', True)
