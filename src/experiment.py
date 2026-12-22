"""Step 3: experiment readout (free delivery vs control). Run: python src/experiment.py <out_dir>"""
import sys, json
import numpy as np, pandas as pd
from scipy import stats
OUT = sys.argv[1]; RAW_DIR = sys.argv[2] if len(sys.argv) > 2 else 'raw'; RAW = RAW_DIR
rng = np.random.default_rng(42)
o = pd.read_csv(f'{OUT}/orders_clean.csv.gz', parse_dates=['ts_ist', 'date', 'week_start'])
exp = pd.read_csv(f'{RAW_DIR}/experiment_assignment.csv')
cust = pd.read_csv(f'{RAW_DIR}/customers.csv')
exp = exp.merge(cust, on='customer_id', how='left')
res = {}

# ---- 1. Randomisation checks
n = exp.experiment_group.value_counts()
chi = stats.chisquare(n.values)  # 50/50 split?
res['group_sizes'] = n.to_dict(); res['srm_p'] = float(chi.pvalue)
ct = pd.crosstab(exp.city, exp.experiment_group)
res['city_balance_chi2_p'] = float(stats.chi2_contingency(ct)[1])
exp['signup_date'] = pd.to_datetime(exp.signup_date)
exp['tenure_days'] = (pd.Timestamp('2026-09-28') - exp.signup_date).dt.days
t = stats.ttest_ind(exp[exp.experiment_group == 'free_delivery'].tenure_days,
                    exp[exp.experiment_group == 'control'].tenure_days, equal_var=False)
res['tenure_diff_p'] = float(t.pvalue)
# pre-launch behaviour (all orders before 28 Sep) per assigned user
pre = o[~o.since_launch].groupby('customer_id').agg(pre_orders=('order_id', 'size'), pre_gmv=('gmv', 'sum'))
exp = exp.merge(pre, on='customer_id', how='left').fillna({'pre_orders': 0, 'pre_gmv': 0})
g = exp.groupby('experiment_group')
res['pre_orders_per_user'] = g.pre_orders.mean().round(4).to_dict()
res['pre_orders_p'] = float(stats.ttest_ind(exp[exp.experiment_group == 'free_delivery'].pre_orders,
                                           exp[exp.experiment_group == 'control'].pre_orders, equal_var=False).pvalue)
res['city_table'] = ct.to_dict()

# ---- 2. Outcomes (night orders since launch)
L = o[o.since_launch & o.is_night]
u = exp.set_index('customer_id').copy()
agg = L.groupby('customer_id').agg(night_orders=('order_id', 'size'), night_gmv=('gmv', 'sum'),
                                   night_contrib=('contribution', 'sum'), net_rev=('net_revenue', 'sum'))
u = u.join(agg).fillna({'night_orders': 0, 'night_gmv': 0, 'night_contrib': 0, 'net_rev': 0})
u['converted'] = (u.night_orders > 0).astype(int)
A = u[u.experiment_group == 'free_delivery']; C = u[u.experiment_group == 'control']

def ci_diff_prop(a, b):
    p1, p2 = a.mean(), b.mean(); se = np.sqrt(p1*(1-p1)/len(a) + p2*(1-p2)/len(b))
    return p1, p2, p1-p2, (p1-p2-1.96*se, p1-p2+1.96*se)
p1, p2, d, ci = ci_diff_prop(A.converted, C.converted)
z = d / np.sqrt(p1*(1-p1)/len(A) + p2*(1-p2)/len(C))
res['conversion'] = {'free': p1, 'control': p2, 'diff_pp': 100*d, 'ci_pp': [100*ci[0], 100*ci[1]],
                     'p': float(2*(1-stats.norm.cdf(abs(z)))), 'rel_lift_pct': 100*(p1/p2-1)}

def mean_test(col, label):
    a, b = A[col], C[col]
    tt = stats.ttest_ind(a, b, equal_var=False)
    diff = a.mean()-b.mean(); se = np.sqrt(a.var()/len(a) + b.var()/len(b))
    # bootstrap CI for relative lift
    bs = []
    for _ in range(2000):
        ba = rng.choice(a.values, len(a)).mean(); bb = rng.choice(b.values, len(b)).mean()
        bs.append(100*(ba/bb-1) if bb != 0 else np.nan)
    res[label] = {'free': a.mean(), 'control': b.mean(), 'diff': diff, 'ci': [diff-1.96*se, diff+1.96*se],
                  'p': float(tt.pvalue), 'rel_lift_pct': 100*(a.mean()/b.mean()-1),
                  'rel_lift_ci': [float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))]}
mean_test('night_orders', 'frequency_per_assigned_user')
mean_test('night_contrib', 'margin_per_assigned_user')
mean_test('night_gmv', 'gmv_per_assigned_user')

# AOV and margin per order (order level, cluster-robust via customer bootstrap kept simple: order-level Welch)
LA = L[L.experiment_group == 'free_delivery']; LC = L[L.experiment_group == 'control']
for col, lab in [('gmv', 'aov'), ('contribution', 'margin_per_order')]:
    tt = stats.ttest_ind(LA[col], LC[col], equal_var=False)
    diff = LA[col].mean()-LC[col].mean(); se = np.sqrt(LA[col].var()/len(LA) + LC[col].var()/len(LC))
    res[lab] = {'free': LA[col].mean(), 'control': LC[col].mean(), 'diff': diff,
                'ci': [diff-1.96*se, diff+1.96*se], 'p': float(tt.pvalue)}
res['delivery_fee_night'] = {'free': LA.delivery_fee.mean(), 'control': LC.delivery_fee.mean()}

# ---- 3. Novelty: week by week
wk = L.copy(); wk['wk'] = ((wk.date - pd.Timestamp('2026-09-28')).dt.days // 7) + 1
users_n = exp.experiment_group.value_counts()
w = wk.groupby(['wk', 'experiment_group']).size().unstack() / users_n
w['lift_pct'] = 100*(w.free_delivery / w.control - 1)
res['weekly'] = w.round(4).reset_index().to_dict('records')
slope = stats.linregress(w.index.values, w.lift_pct.values)
res['lift_trend_slope_pp_per_week'] = float(slope.slope); res['lift_trend_p'] = float(slope.pvalue)
# weekly contribution per assigned user
wc = wk.groupby(['wk', 'experiment_group']).contribution.sum().unstack() / users_n
res['weekly_margin_per_user'] = wc.round(3).reset_index().to_dict('records')

# ---- 4. Bonus: do night users order more in the day too?
day = o[o.since_launch & ~o.is_night].groupby('customer_id').size().rename('day_orders')
u = u.join(day).fillna({'day_orders': 0})
a, b = u[u.experiment_group == 'free_delivery'].day_orders, u[u.experiment_group == 'control'].day_orders
res['day_orders_per_user'] = {'free': a.mean(), 'control': b.mean(), 'p': float(stats.ttest_ind(a, b, equal_var=False).pvalue)}
u['night_user'] = u.night_orders > 0
res['day_orders_night_vs_nonnight_users'] = u.groupby('night_user').day_orders.mean().to_dict()
# ---- 5. Robustness: does the lift survive adjusting for the small tenure imbalance and pre-launch ordering? (OLS by numpy)
X = np.column_stack([np.ones(len(u)), (u.experiment_group == 'free_delivery').astype(float).values,
                     u.tenure_days.values, u.pre_orders.values])
y = u.night_orders.values
beta, *_ = np.linalg.lstsq(X, y, rcond=None)
resid = y - X @ beta
cov = np.linalg.inv(X.T @ X) * resid.var(ddof=X.shape[1])
res['adjusted_effect'] = {'free_delivery_coef': float(beta[1]), 'se': float(np.sqrt(cov[1, 1])),
                          'unadjusted_diff': float(A.night_orders.mean() - C.night_orders.mean())}
json.dump(res, open(f'{OUT}/experiment.json', 'w'), indent=2, default=lambda x: float(x) if hasattr(x, '__float__') else str(x))
print(json.dumps(res, indent=1, default=lambda x: float(x) if hasattr(x, '__float__') else str(x)))
