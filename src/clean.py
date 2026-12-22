"""Step 1: clean the Zippto orders and write tidy tables.
Run: python src/clean.py <raw_dir> <out_dir>
"""
import sys, json
import numpy as np, pandas as pd

RAW, OUT = sys.argv[1], sys.argv[2]
LAUNCH = pd.Timestamp('2026-09-28 00:00:00')  # IST
CITY_MAP = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
            'mumbai':'Mumbai','bombay':'Mumbai',
            'gurugram':'Gurugram','gurgaon':'Gurugram',
            'hyderabad':'Hyderabad','hyd':'Hyderabad'}

raw = pd.read_csv(f'{RAW}/orders.csv')
log = {'raw_rows': len(raw)}

# --- timestamps: legacy_pos rows end in 'Z' (UTC); app rows are already IST
is_utc = raw.created_at.str.endswith('Z')
log['raw_rows_utc'] = int(is_utc.sum())
ts = pd.to_datetime(raw.created_at.str.replace('T', ' ').str.replace('Z', '', regex=False))
raw['ts_ist'] = ts.where(~is_utc, ts + pd.Timedelta(hours=5, minutes=30))

# --- city spellings
raw['city_raw'] = raw.city
raw['city'] = raw.city.str.strip().str.lower().map(CITY_MAP)
assert raw.city.notna().all()
log['city_rows_changed'] = int((raw.city_raw != raw.city).sum())
log['city_spellings_before'] = int(raw.city_raw.nunique())
log['city_spellings_after'] = int(raw.city.nunique())

# --- duplicates: same order_id appears twice (copy from app and legacy_pos, or repeated)
log['duplicate_rows_removed'] = int(raw.order_id.duplicated().sum())
log['duplicate_order_ids'] = int(raw.order_id.duplicated(keep=False).sum() // 2)
d = raw.drop_duplicates('order_id', keep='first').copy()

# --- test orders
log['test_rows_in_deduped'] = int(d.is_test.sum())
log['test_rows_raw'] = int(raw.is_test.sum())
d = d[~d.is_test]

# --- split sales rows vs refund rows (refunds are separate negative rows, id ends in -R)
is_ref = d.order_id.str.endswith('-R')
refunds = d[is_ref].copy()
refunds['order_id'] = refunds.order_id.str[:-2]
refunds = refunds[['order_id', 'gmv']].rename(columns={'gmv': 'refund_gmv'})
refunds['refund_gmv'] = -refunds.refund_gmv  # make positive
log['refund_rows'] = int(is_ref.sum())
sales = d[~is_ref].copy()
log['cancelled_rows_removed'] = int((sales.status == 'CANCELLED').sum())
sales = sales[sales.status == 'DELIVERED'].copy()

sales = sales.merge(refunds.groupby('order_id', as_index=False).refund_gmv.sum(), on='order_id', how='left')
sales['refund_gmv'] = sales.refund_gmv.fillna(0.0)
log['delivered_orders_clean'] = len(sales)
log['refunded_orders'] = int((sales.refund_gmv > 0).sum())

# --- derived fields
sales['hour'] = sales.ts_ist.dt.hour
sales['is_night'] = sales.hour < 4
sales['band'] = np.where(sales.is_night, 'Night', 'Day')
sales['since_launch'] = sales.ts_ist >= LAUNCH
sales['date'] = sales.ts_ist.dt.normalize()
sales['week_start'] = (sales.date - pd.to_timedelta(sales.date.dt.weekday, unit='D'))
sales['on_time'] = sales.delivered_minutes <= sales.promised_minutes
sales['night_date'] = sales.date  # night 00-04 belongs to its own calendar date

# --- costs
cost = json.load(open(f'{RAW}/cost_sheet.json'))
rider = pd.read_csv(f'{RAW}/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
sales['rider_cost'] = sales.hour.map(rider)
sales['packaging_cost'] = cost['packaging_cost_per_order']
sales['net_revenue'] = cost['gross_margin_on_goods'] * (sales.gmv - sales.discount) + sales.delivery_fee

# --- night store cost: every night-enabled store, every night since launch, even with no orders
stores = pd.read_csv(f'{RAW}/stores.csv')
sales = sales.merge(stores[['store_id', 'night_enabled']], on='store_id', how='left')
last_day = sales.ts_ist.max().normalize()  # last day with a delivered order (refund rows are stamped +6h so they spill into the next day)
nights = pd.date_range(LAUNCH, last_day, freq='D')
log['nights_since_launch'] = len(nights)
ne = stores[stores.night_enabled]
store_nights = pd.MultiIndex.from_product([ne.store_id, nights], names=['store_id', 'night_date']).to_frame(index=False)
store_nights = store_nights.merge(ne[['store_id', 'city']], on='store_id')
store_nights['store_night_cost'] = cost['night_store_cost_per_store_per_night_inr']
cnt = (sales[sales.is_night & sales.since_launch]
       .groupby(['store_id', 'night_date']).size().rename('night_orders').reset_index())
store_nights = store_nights.merge(cnt, on=['store_id', 'night_date'], how='left')
store_nights['night_orders'] = store_nights.night_orders.fillna(0).astype(int)
log['store_nights_total'] = len(store_nights)
log['store_nights_with_no_orders'] = int((store_nights.night_orders == 0).sum())

# allocate store-night cost over that store-night's orders
sales = sales.merge(store_nights[['store_id', 'night_date', 'store_night_cost', 'night_orders']],
                    on=['store_id', 'night_date'], how='left')
sales['night_store_cost'] = np.where(sales.is_night & sales.since_launch & sales.night_orders.gt(0),
                                     sales.store_night_cost / sales.night_orders, 0.0)
# night orders from stores that are NOT night-enabled (or before launch) get no store cost allocation
sales['contribution'] = sales.net_revenue - sales.rider_cost - sales.packaging_cost - sales.night_store_cost

# --- experiment
exp = pd.read_csv(f'{RAW}/experiment_assignment.csv')
sales = sales.merge(exp[['customer_id', 'experiment_group']], on='customer_id', how='left')

keep = ['order_id','customer_id','store_id','rider_id','city','ts_ist','source_system','gmv','discount','delivery_fee',
        'promo_code','promised_minutes','delivered_minutes','on_time','refund_gmv','hour','band','is_night','since_launch',
        'date','week_start','net_revenue','rider_cost','packaging_cost','night_store_cost','contribution','night_enabled','experiment_group']
sales[keep].to_csv(f'{OUT}/orders_clean.csv.gz', index=False)
store_nights.to_csv(f'{OUT}/store_nights.csv', index=False)
json.dump(log, open(f'{OUT}/cleaning_log.json', 'w'), indent=2)
print(json.dumps(log, indent=2))
