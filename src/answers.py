"""Step 2: the 12 business questions + margin tables. Run: python src/answers.py <out_dir>"""
import sys, json
import numpy as np, pandas as pd
OUT = sys.argv[1]; RAW_DIR = sys.argv[2] if len(sys.argv) > 2 else 'raw'
o = pd.read_csv(f'{OUT}/orders_clean.csv.gz', parse_dates=['ts_ist', 'date', 'week_start'])
log = json.load(open(f'{OUT}/cleaning_log.json'))
L = o[o.since_launch]
ans = {}

ans['Q1'] = len(o)
L = L.assign(net_gmv=L.gmv - L.refund_gmv)
ans['Q2'] = L.groupby('city').net_gmv.sum().sort_values(ascending=False).round(2).to_dict()
ans['Q3'] = round(100 * L.is_night.mean(), 2)
ans['Q4'] = L.groupby('band').gmv.mean().round(2).to_dict()
ans['Q5'] = (100 * L.groupby('band').on_time.mean()).round(2).to_dict()
ans['Q6'] = L.groupby('band').contribution.mean().round(2).to_dict()

# Q6 must include store-nights with no orders: allocate their cost to the night orders of the same city
sn = pd.read_csv(f'{OUT}/store_nights.csv')
empty_cost = sn[sn.night_orders == 0].store_night_cost.sum()
night = L[L.is_night]
total_night_contrib = night.contribution.sum() - empty_cost
ans['Q6_empty_store_night_cost'] = float(empty_cost)
ans['Q6'] = {'Night': round(total_night_contrib / len(night), 2),
             'Day': round(L[~L.is_night].contribution.mean(), 2)}

# Q7: by city, night orders
nc = night.groupby('city').agg(orders=('order_id', 'size'), contrib=('contribution', 'sum'))
ec = sn[sn.night_orders == 0].groupby('city').store_night_cost.sum()
nc['contrib'] = nc.contrib - ec.reindex(nc.index).fillna(0)
nc['per_order'] = (nc.contrib / nc.orders).round(2)
ans['Q7_table'] = nc.per_order.sort_values().to_dict()
ans['Q7'] = nc.per_order.idxmin()

# Q8: night repeat rate
cn = night.groupby('customer_id').size()
ans['Q8'] = round(100 * (cn >= 2).mean(), 2)
ans['Q8_customers'] = int(len(cn))

# Q9: refund rate = refunded GMV / GMV
g = L.groupby('band').agg(gmv=('gmv', 'sum'), ref=('refund_gmv', 'sum'))
ans['Q9'] = (100 * g.ref / g.gmv).round(2).to_dict()

ans['Q10'] = log['duplicate_rows_removed']
ans['Q11'] = log['raw_rows_utc']

# Q12 experiment
exp = pd.read_csv(f'{RAW_DIR}/experiment_assignment.csv')
users = exp.experiment_group.value_counts()
nn = night.groupby('experiment_group').size()
per = nn / users
ans['Q12'] = {'per_user': per.round(4).to_dict(), 'lift_pct': round(100 * (per['free_delivery'] / per['control'] - 1), 2),
              'users': users.to_dict(), 'night_orders': nn.to_dict()}
json.dump(ans, open(f'{OUT}/answers.json', 'w'), indent=2, default=str)
print(json.dumps(ans, indent=2, default=str))
