"""Step 5a: charts for the report. python src/charts.py <out_dir> <chart_dir>"""
import sys, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT, CH = sys.argv[1], sys.argv[2]
m = json.load(open(f'{OUT}/margin.json')); e = json.load(open(f'{OUT}/experiment.json'))
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
NAVY, RED, GREY, GREEN = '#1F3A5F', '#C0392B', '#8A94A0', '#2E8B57'

# 1. per-order build-up
fig, ax = plt.subplots(figsize=(6.4, 3.1))
labels = ['Net revenue', 'Rider', 'Packaging', 'Night store', 'Margin']
for i, (b, c) in enumerate([('Day', GREY), ('Night', NAVY)]):
    d = m['buildup'][b]
    vals = [d['net_revenue'], -d['rider_cost'], -d['packaging_cost'], -d['night_store_cost'], d['contribution']]
    xs = [x + (i - 0.5) * 0.38 for x in range(5)]
    ax.bar(xs, vals, 0.36, color=c, label=b)
    for x, v in zip(xs, vals): ax.text(x, v + (4 if v >= 0 else -12), f'{abs(v) if abs(v) < 0.5 else v:.0f}', ha='center', fontsize=8)
ax.axhline(0, color='black', lw=0.8); ax.set_xticks(range(5)); ax.set_xticklabels(labels)
ax.set_ylabel('Rs per order'); ax.set_title('Where the night margin goes (per order, since launch)'); ax.legend(frameon=False)
plt.tight_layout(); plt.savefig(f'{CH}/buildup.png', dpi=200); plt.close()

# 2. orders per store-night vs break-even
fig, ax = plt.subplots(figsize=(6.4, 3.0))
cities = ['Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad']
vals = [m['orders_per_store_night_by_city'][c] for c in cities]
ax.bar(cities, vals, color=[GREEN if v >= 44 else RED for v in vals])
be = m['breakeven']['breakeven_orders_per_store_night']
ax.axhline(be, color='black', ls='--', lw=1); ax.set_ylim(0, 58); ax.text(3.45, be + 1.5, f'break-even {be:.0f}', ha='right', fontsize=9)
for i, v in enumerate(vals): ax.text(i, v + 1, f'{v:.0f}', ha='center')
ax.set_ylabel('Night orders per store-night'); ax.set_title('Volume per night store vs the Rs 2,300 fixed cost')
plt.tight_layout(); plt.savefig(f'{CH}/breakeven.png', dpi=200); plt.close()

# 3. novelty effect
w = e['weekly']; wk = [r['wk'] for r in w]
fig, (a, b) = plt.subplots(1, 2, figsize=(6.8, 2.9))
a.plot(wk, [r['control'] for r in w], marker='o', color=GREY, label='Control'); a.plot(wk, [r['free_delivery'] for r in w], marker='o', color=NAVY, label='Free delivery')
a.set_title('Night orders per user, by week'); a.set_xlabel('Week since launch'); a.legend(frameon=False); a.set_ylim(0.06, 0.12)
b.bar(wk, [r['lift_pct'] for r in w], color=NAVY); b.axhline(0, color='black', lw=0.8)
b.set_title('Free-delivery lift (%) by week'); b.set_xlabel('Week since launch')
plt.tight_layout(); plt.savefig(f'{CH}/novelty.png', dpi=200); plt.close()

# 4. margin per night order by city
fig, ax = plt.subplots(figsize=(6.4, 2.8))
tbl = {r['city']: r['margin'] for r in m['city_band'] if r['band'] == 'Night'}
ordr = sorted(tbl, key=tbl.get)
ax.barh(ordr, [tbl[c] for c in ordr], color=RED)
for i, c in enumerate(ordr): ax.text(tbl[c] - 1, i, f'{tbl[c]:.1f}', va='center', ha='right', fontsize=9)
ax.set_xlim(-65, 5); ax.set_xlabel('Rs per night order'); ax.set_title('Contribution margin per night order, by city')
plt.tight_layout(); plt.savefig(f'{CH}/city_margin.png', dpi=200); plt.close()
print('charts done')
