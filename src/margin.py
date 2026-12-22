"""Step 4: unit economics (M2), experiment variable-margin check, and a 4-week night-demand forecast (bonus).
Run: python src/margin.py <out_dir>"""
import sys, json
import numpy as np, pandas as pd
OUT = sys.argv[1]; RAW_DIR = sys.argv[2] if len(sys.argv) > 2 else 'raw'
o = pd.read_csv(f'{OUT}/orders_clean.csv.gz', parse_dates=['ts_ist', 'date', 'week_start'])
L = o[o.since_launch].copy()
L['var_margin'] = L.net_revenue - L.rider_cost - L.packaging_cost       # before the fixed night-store cost
L['goods_margin'] = 0.22 * (L.gmv - L.discount)
res = {}

# --- M2a: build-up per order, night vs day (since launch)
cols = ['gmv', 'discount', 'goods_margin', 'delivery_fee', 'net_revenue', 'rider_cost', 'packaging_cost', 'night_store_cost', 'contribution']
bu = L.groupby('band')[cols].mean().round(2)
bu['orders'] = L.groupby('band').size()
bu.to_csv(f'{OUT}/margin_buildup.csv'); res['buildup'] = bu.to_dict('index')

# --- M2b: by city x band
cb = L.groupby(['city', 'band']).agg(orders=('order_id', 'size'), aov=('gmv', 'mean'), net_rev=('net_revenue', 'mean'),
        rider=('rider_cost', 'mean'), store=('night_store_cost', 'mean'), margin=('contribution', 'mean'),
        var_margin=('var_margin', 'mean'), total_margin=('contribution', 'sum')).round(2)
cb.to_csv(f'{OUT}/margin_city_band.csv'); res['city_band'] = cb.reset_index().to_dict('records')

# --- M2c: by hour (IST) and by hour band
L['hour_band'] = pd.cut(L.hour, [-1, 3, 5, 11, 17, 21, 23],
                        labels=['00-04 Night', '04-06 Early', '06-12 Morning', '12-18 Afternoon', '18-22 Evening', '22-24 Late'])
hb = L.groupby('hour_band', observed=True).agg(orders=('order_id', 'size'), margin=('contribution', 'mean'),
                                              var_margin=('var_margin', 'mean'), aov=('gmv', 'mean')).round(2)
hb.to_csv(f'{OUT}/margin_hour_band.csv'); res['hour_band'] = hb.reset_index().assign(hour_band=lambda d: d.hour_band.astype(str)).to_dict('records')

# --- M2d: break-even night orders per store-night
n = L[L.is_night]
store_nights = 16 * o.date[o.since_launch].nunique()
var_per_order = n.var_margin.mean()
res['breakeven'] = {'night_orders': len(n), 'store_nights': int(store_nights),
                    'orders_per_store_night': len(n) / store_nights, 'variable_margin_per_night_order': var_per_order,
                    'breakeven_orders_per_store_night': 2300 / var_per_order,
                    'total_night_contribution_inr': float(n.contribution.sum()), 'total_store_cost': float(2300 * store_nights)}
sn = n.groupby(['city', 'store_id', 'date']).size().reset_index(name='k').groupby('city').k.mean()
res['orders_per_store_night_by_city'] = sn.round(1).to_dict()
res['var_margin_by_city_night'] = n.groupby('city').var_margin.mean().round(2).to_dict()

# --- M2e: sensitivity, if refunded goods also lose their 22% margin
n2 = n.assign(c2=n.contribution - 0.22 * n.refund_gmv)
d2 = L[~L.is_night].assign(c2=lambda d: d.contribution - 0.22 * d.refund_gmv)
res['refund_adjusted_margin'] = {'night': n2.c2.mean(), 'day': d2.c2.mean()}

# --- M4 margin check without fixed store-cost allocation
e = n.groupby('experiment_group').agg(var=('var_margin', 'mean'), fee=('delivery_fee', 'mean'), orders=('order_id', 'size'))
users = pd.read_csv(f'{RAW_DIR}/experiment_assignment.csv').experiment_group.value_counts()
e['var_per_user'] = n.groupby('experiment_group').var_margin.sum() / users
res['exp_variable_margin'] = e.to_dict('index')

# --- Bonus: 4-week night demand forecast (weekly night orders, DOW seasonality, backtest on weeks 5-8)
nn = n.copy(); nn['wk'] = (nn.date - pd.Timestamp('2026-09-28')).dt.days // 7 + 1; nn['dow'] = nn.date.dt.dayofweek
wkly = nn.groupby('wk').size()
def forecast(train_weeks, horizon_weeks):
    base = wkly[wkly.index.isin(train_weeks)].mean()
    return [base] * horizon_weeks
bt_pred = forecast([1, 2, 3, 4], 4); bt_act = wkly.loc[5:8].values
res['forecast_backtest'] = {'pred': bt_pred, 'actual': bt_act.tolist(), 'mape_pct': float(100 * np.mean(np.abs(np.array(bt_pred) - bt_act) / bt_act))}
slope = np.polyfit(wkly.index, wkly.values, 1)[0]
base = wkly.loc[5:8].mean(); sd = wkly.std(ddof=1)
res['weekly_night_orders'] = wkly.to_dict(); res['weekly_trend_orders_per_week'] = float(slope)
fc = []
dates = pd.date_range('2026-11-23', periods=28)
dow = nn.groupby('dow').size() / nn.groupby('dow').size().sum()
for w in range(4):
    for dd in dates[w*7:(w+1)*7]:
        fc.append({'date': str(dd.date()), 'week': 9 + w, 'night_orders': float(base * dow[dd.dayofweek])})
fcdf = pd.DataFrame(fc)
wk_f = fcdf.groupby('week').night_orders.sum()
res['forecast_weeks'] = {int(k): {'forecast': float(v), 'low': float(v - 1.96 * sd), 'high': float(v + 1.96 * sd)} for k, v in wk_f.items()}
fcdf.to_csv(f'{OUT}/forecast_daily.csv', index=False)
json.dump(res, open(f'{OUT}/margin.json', 'w'), indent=2, default=float)
print(json.dumps(res, indent=1, default=float))
