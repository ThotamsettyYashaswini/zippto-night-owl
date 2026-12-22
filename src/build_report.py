"""Step 5b: build the report (DOCX) from the computed JSON/CSV outputs. python src/build_report.py <out_dir> <report_dir>"""
import sys, json
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT, REP = sys.argv[1], sys.argv[2]
A = json.load(open(f'{OUT}/answers.json')); M = json.load(open(f'{OUT}/margin.json'))
E = json.load(open(f'{OUT}/experiment.json')); C = json.load(open(f'{OUT}/cleaning_log.json'))
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
doc = Document()
sec = doc.sections[0]; sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
sec.left_margin = sec.right_margin = Cm(1.9); sec.top_margin = Cm(1.5); sec.bottom_margin = Cm(1.4)
st = doc.styles['Normal']; st.font.name = 'Calibri'; st.font.size = Pt(10)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
st.paragraph_format.space_after = Pt(4)

def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), color); tcPr.append(shd)

def h(text, lvl=1):
    p = doc.add_paragraph(); r = p.add_run(text); r.bold = True; r.font.color.rgb = NAVY
    r.font.size = Pt({0: 20, 1: 14, 2: 11.5}[lvl]); p.paragraph_format.space_before = Pt(10 if lvl else 0); p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    return p

def para(text='', bold_lead=None, size=None, italic=False):
    p = doc.add_paragraph()
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True
        if size: r.font.size = Pt(size)
    r = p.add_run(text); r.italic = italic
    if size: r.font.size = Pt(size)
    return p

def bullet(text, bold_lead=None, size=None):
    p = doc.add_paragraph(style='List Bullet')
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True
        if size: r.font.size = Pt(size)
    r = p.add_run(text)
    if size: r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(2)
    return p

def table(rows, header=True, widths=None, size=9, mono_cols=()):
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j); c.text = ''
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(1)
            r = p.add_run(str(val)); r.font.size = Pt(size)
            if j in mono_cols and i > 0: r.font.name = 'Consolas'; r.font.size = Pt(size - 1.5)
            if header and i == 0:
                r.bold = True; r.font.color.rgb = RGBColor(255, 255, 255); shade(c, '1F3A5F')
            if widths: c.width = Cm(widths[j])
    if widths:
        for j, w_ in enumerate(widths): t.columns[j].width = Cm(w_)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

def pic(path, w=15.5):
    doc.add_picture(path, width=Cm(w)); doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

inr = lambda x: f"Rs {x:,.0f}"
bd, bn = M['buildup']['Day'], M['buildup']['Night']; be = M['breakeven']
cb = {(r['city'], r['band']): r for r in M['city_band']}
ex = E; fq = ex['frequency_per_assigned_user']; cv = ex['conversion']
vm = M['exp_variable_margin']; vm_diff = vm['free_delivery']['var_per_user'] - vm['control']['var_per_user']
n_free = ex['group_sizes']['free_delivery']
scen_store = 10 * 2300 * 56
scen_var = be['variable_margin_per_night_order'] * be['night_orders']
scen_total = scen_var - scen_store

# ============================ PAGE 1: CFO MEMO ============================
h('CFO memo: Zippto Night Owl', 0)
para('To: CFO   |   Re: should night delivery (00:00-04:00 IST) continue, and should free delivery roll out?   |   Data: 28 Sep to 22 Nov 2026, delivered orders, cleaned', size=9, italic=True)
h('Decision', 2)
para("Do not scale night delivery as it runs today, and do not roll out free delivery. Keep nights, but cut the night footprint from 16 stores to 10 "
     "(Bengaluru 3, Mumbai 3, Gurugram 2, Hyderabad 2) and run that as a 4-week pilot with a stop rule. The CFO is right about today's numbers; "
     "Growth is right that demand exists, but the habit and halo claims are not supported.", bold_lead='')
h('Three pieces of evidence', 2)
bullet(f" Night orders lose Rs {-bn['contribution']:.1f} each (day orders earn Rs {bd['contribution']:.1f}). Over 56 nights that is Rs {-be['total_night_contribution_inr']:,.0f} lost "
       f"on {be['night_orders']:,} orders. The cause is not weak orders: before the fixed store cost, a night order earns +Rs {be['variable_margin_per_night_order']:.1f}. "
       f"The Rs 2,300 per store per night (Rs {bn['night_store_cost']:.1f} per order) plus a higher night rider cost (Rs 58 vs Rs {bd['rider_cost']:.1f}) wipes it out.", bold_lead='1. Nights lose money per order.', size=9.5)
bullet(f" A night store needs {be['breakeven_orders_per_store_night']:.0f} orders a night to break even. Bengaluru does {M['orders_per_store_night_by_city']['Bengaluru']:.0f} "
       f"(margin {cb[('Bengaluru','Night')]['margin']:.1f} per order), Mumbai {M['orders_per_store_night_by_city']['Mumbai']:.0f} ({cb[('Mumbai','Night')]['margin']:.1f}), "
       f"Gurugram {M['orders_per_store_night_by_city']['Gurugram']:.0f} ({cb[('Gurugram','Night')]['margin']:.1f}) and Hyderabad {M['orders_per_store_night_by_city']['Hyderabad']:.0f} ({cb[('Hyderabad','Night')]['margin']:.1f}). "
       f"Same demand on 10 stores would give about a Rs {scen_total:,.0f} profit over the same 56 nights instead of a Rs {-be['total_night_contribution_inr']:,.0f} loss.", bold_lead='2. It is a utilisation problem, and it is fixable.', size=9.5)
bullet(f" Free delivery raised night orders per user by {fq['rel_lift_pct']:.1f}% (95% CI {fq['rel_lift_ci'][0]:.1f}% to {fq['rel_lift_ci'][1]:.1f}%), but the lift fell from "
       f"+{ex['weekly'][0]['lift_pct']:.0f}% in week 1 to about 0% in week 8 (a novelty effect). It did not raise the share of users who order at night "
       f"({cv['diff_pp']:+.2f} pp, p={cv['p']:.2f}) and it cut variable margin by {inr(-vm_diff)} per assigned user. Night users also do not order more in the day "
       f"({ex['day_orders_night_vs_nonnight_users']['true']:.2f} vs {ex['day_orders_night_vs_nonnight_users']['false']:.2f} day orders per user), and weekly night orders drifted down from {M['weekly_night_orders']['1']:,} to {M['weekly_night_orders']['8']:,}.",
       bold_lead='3. Free delivery buys a fading spike, not a habit.', size=9.5)
h('Risks and how we would manage them', 2)
bullet(' 8 weeks of data, and it includes the Oct-Nov festive period. Week-8 lift near zero may be partly seasonal. Re-read after 4 more weeks.', bold_lead='Short window.', size=9.5)
bullet(' The 10-store case assumes demand moves to the stores that stay open. If it does not, we lose orders; if delivery times slip (night on-time is 80.3% today vs 66.6% by day) we lose repeat customers. Stop rule: night margin below -Rs 10 per order or on-time below 70% after 4 weeks.', bold_lead='Consolidation is an assumption, not a result.', size=9.5)
bullet(f' Refunds are not in the cost-sheet margin. If refunded goods also lose their 22% margin, night margin is Rs {M["refund_adjusted_margin"]["night"]:.1f} per order and day Rs {M["refund_adjusted_margin"]["day"]:.1f}. The decision does not change.', bold_lead='Margin definition.', size=9.5)
bullet(' Night refund rate is 2.72% vs 1.81% by day; worth a quality check before expanding.', bold_lead='Refunds.', size=9.5)
doc.add_page_break()

# ============================ SECTION: SUMMARY + 12 ANSWERS ============================
h('Zippto Night Owl: analysis report', 0)
para('Data Analyst (Gen AI) build, India AI Open Round 2. Dataset: zippto_night_owl_v1.1 (340,249 raw order rows, 16 weeks from 3 Aug 2026). '
     'Everything here is reproducible from the repository: python scripts in src/ and SQL in sql/.', size=9.5)
para('Dashboard: [PASTE LIVE DASHBOARD LINK HERE]      Repository: [PASTE GITHUB REPO LINK HERE]', size=9.5, italic=True)

h('1. The 12 business questions (M3)', 1)
para('Definitions: night = 00:00-03:59 IST; since launch = on or after 28 Sep 2026 00:00 IST; cleaned delivered orders only. '
     'Each query is shown in short form; the full runnable version is in sql/02_answers.sql (table fact = one row per cleaned delivered order).', size=9)
q2 = A['Q2']; q4 = A['Q4']; q5 = A['Q5']; q6 = A['Q6']; q9 = A['Q9']; q12 = A['Q12']
rows = [['#', 'Question', 'Answer', 'Query (short form)'],
 ['1', 'Delivered orders after cleaning (16 weeks)', f"{A['Q1']:,}", 'SELECT count(*) FROM fact'],
 ['2', 'Net GMV by city since launch, ranked', '; '.join(f"{i+1}. {c} {v/1e6:,.2f}M" for i, (c, v) in enumerate(q2.items())) + ' (Rs)',
  'SELECT city, sum(gmv-refund_gmv) FROM fact WHERE since_launch GROUP BY city ORDER BY 2 DESC'],
 ['3', 'Night share of orders since launch', f"{A['Q3']:.2f}%", 'SELECT avg(is_night::int) FROM fact WHERE since_launch'],
 ['4', 'AOV (GMV), night and day', f"Night Rs {q4['Night']:.2f}; Day Rs {q4['Day']:.2f}", 'SELECT band, avg(gmv) FROM fact WHERE since_launch GROUP BY band'],
 ['5', 'On-time %, night and day', f"Night {q5['Night']:.2f}%; Day {q5['Day']:.2f}%", 'SELECT band, avg(delivered_minutes<=promised_minutes) FROM fact WHERE since_launch GROUP BY band'],
 ['6', 'Contribution margin per order, night and day', f"Night Rs {q6['Night']:.2f}; Day Rs {q6['Day']:.2f}", 'SELECT band, avg(net_revenue - rider_cost - packaging_cost - night_store_cost) FROM fact WHERE since_launch GROUP BY band'],
 ['7', 'City with most negative night margin per order', f"{A['Q7']} (Rs {A['Q7_table'][A['Q7']]:.2f}); then " + ', '.join(f"{c} {v:.2f}" for c, v in list(A['Q7_table'].items())[1:]),
  'SELECT city, avg(contribution) FROM fact WHERE since_launch AND is_night GROUP BY city ORDER BY 2'],
 ['8', 'Night repeat rate (2+ orders)', f"{A['Q8']:.2f}% of {A['Q8_customers']:,} night customers", 'SELECT avg((n>=2)::int) FROM (SELECT customer_id, count(*) n FROM fact WHERE since_launch AND is_night GROUP BY 1)'],
 ['9', 'Refund rate (refunded GMV / GMV)', f"Night {q9['Night']:.2f}%; Day {q9['Day']:.2f}%", 'SELECT band, sum(refund_gmv)/sum(gmv) FROM fact WHERE since_launch GROUP BY band'],
 ['10', 'Duplicate order rows removed', f"{A['Q10']:,}", 'SELECT count(*) FROM raw_orders - count(*) FROM orders_dedup (dedupe on order_id)'],
 ['11', 'Raw rows with UTC timestamps', f"{A['Q11']:,}", "SELECT count(*) FROM raw_orders WHERE created_at LIKE '%Z'"],
 ['12', 'Night orders per assigned user, free vs control, and % lift', f"Free {q12['per_user']['free_delivery']:.4f}; control {q12['per_user']['control']:.4f}; lift {q12['lift_pct']:.2f}%",
  'night orders by group / assigned users by group (experiment_assignment.csv)']]
table(rows, widths=[0.8, 4.6, 5.4, 6.5], size=8.5, mono_cols=(3,))
para(f"Note on Q6: the night store cost is Rs 2,300 x 16 night-enabled stores x 56 nights = Rs {2300*16*56:,}, spread over the orders of each store-night. "
     "Every store-night had at least one order, so no cost was left unallocated (checked: 0 empty store-nights).", size=8.5, italic=True)

# ============================ M1 ============================
h('2. Data quality: issues, rows affected, fixes (M1)', 1)
rows = [['Issue', 'Rows affected', 'Fix', 'Before -> after'],
 ['Duplicate orders (same order_id twice: 1,547 app+legacy copies, 1,845 app/app, 310 legacy/legacy)', f"{C['duplicate_rows_removed']:,}", 'Keep one row per order_id (prefer the app copy)', f"{C['raw_rows']:,} -> {C['raw_rows']-C['duplicate_rows_removed']:,} rows"],
 ['Mixed timestamps: legacy_pos rows are UTC (end with Z), app rows are IST', f"{C['raw_rows_utc']:,}", 'Add 5h30m to UTC rows; all timestamps in IST. This moved 17,710 of those rows across the night/day boundary', 'All 340,249 rows on one clock; 0 mismatches across 1,547 mixed duplicate pairs after conversion'],
 ['City spellings (Bombay, mumbai, BLR, Bangalore, Gurgaon, Hyd, trailing spaces ...)', f"{C['city_rows_changed']:,}", 'Map all to 4 cities after trim and lower-case', f"{C['city_spellings_before']} spellings -> {C['city_spellings_after']} cities"],
 ['Test orders (customer C_TEST_QA, gmv 1.0, ids T...)', f"{C['test_rows_raw']} raw ({C['test_rows_in_deduped']} after dedup)", 'Drop', f"{C['test_rows_in_deduped']} rows removed"],
 ['Refunds stored as separate negative rows (order_id ends -R, stamped about 6 hours after the order)', f"{C['refund_rows']:,}", 'Fold back onto the original order (refund_gmv), attribute to the original order\'s night/day, drop the negative rows from the order count', f"{C['refund_rows']:,} negative rows -> 0; {C['refunded_orders']:,} orders carry a refund"],
 ['Cancelled orders', f"{C['cancelled_rows_removed']:,}", 'Excluded (delivered orders only, as the brief says)', f"-{C['cancelled_rows_removed']:,}"],
 ['Result', '', 'Delivered, de-duplicated, non-test, IST, 4 cities', f"{C['raw_rows']:,} raw -> {C['delivered_orders_clean']:,} orders"]]
table(rows, widths=[5.6, 2.5, 5.6, 3.6], size=8.5)
para(f"Reconciliation: {C['raw_rows']:,} - {C['duplicate_rows_removed']:,} duplicates - {C['test_rows_in_deduped']} test - {C['refund_rows']:,} refund rows - {C['cancelled_rows_removed']:,} cancelled = {C['delivered_orders_clean']:,}.", size=9)
para("Why the timezone fix matters: if UTC rows were read as IST, 17,710 orders would land in the wrong night/day bucket (and 171 delivered orders on the wrong side of the 28 Sep launch line), "
     "which changes every night metric. Refund timing matters too: refunds are stamped hours after the order, so counting them by their own timestamp would push night refunds into the morning.", size=9)

# ============================ M2 ============================
h('3. Unit economics: are night orders margin-positive? (M2)', 1)
para(f"No. On the cost-sheet definition night orders lose Rs {-bn['contribution']:.2f} per order, while day orders earn Rs {bd['contribution']:.2f}.", bold_lead='Answer: ')
rows = [['Rs per order (since launch)', 'Day', 'Night'],
 ['Average GMV', f"{bd['gmv']:.2f}", f"{bn['gmv']:.2f}"], ['Discount', f"-{bd['discount']:.2f}", f"-{bn['discount']:.2f}"],
 ['Margin on goods = 22% x (GMV - discount)', f"{bd['goods_margin']:.2f}", f"{bn['goods_margin']:.2f}"],
 ['Delivery fee (night avg is lower because free-delivery users pay 0)', f"{bd['delivery_fee']:.2f}", f"{bn['delivery_fee']:.2f}"],
 ['Net revenue', f"{bd['net_revenue']:.2f}", f"{bn['net_revenue']:.2f}"], ['Rider cost', f"-{bd['rider_cost']:.2f}", f"-{bn['rider_cost']:.2f}"],
 ['Packaging', f"-{bd['packaging_cost']:.2f}", f"-{bn['packaging_cost']:.2f}"], ['Night store cost (allocated)', '0.00', f"-{bn['night_store_cost']:.2f}"],
 ['Contribution margin per order', f"{bd['contribution']:.2f}", f"{bn['contribution']:.2f}"],
 ['Orders', f"{bd['orders']:,}", f"{bn['orders']:,}"]]
table(rows, widths=[9.5, 3.5, 3.5], size=9)
pic(f'{REP}/charts/buildup.png', 13.5)
h('By city (night orders)', 2)
rows = [['City', 'Night orders', 'Net revenue', 'Rider', 'Store cost', 'Margin / order', 'Margin before store cost', 'Orders per store-night', 'Day margin / order']]
for c in ['Bengaluru', 'Mumbai', 'Gurugram', 'Hyderabad']:
    n_, d_ = cb[(c, 'Night')], cb[(c, 'Day')]
    rows.append([c, f"{n_['orders']:,}", f"{n_['net_rev']:.1f}", f"{n_['rider']:.0f}", f"{n_['store']:.1f}", f"{n_['margin']:.2f}", f"{n_['var_margin']:.1f}", f"{M['orders_per_store_night_by_city'][c]:.1f}", f"{d_['margin']:.1f}"])
table(rows, size=8.5)
pic(f'{REP}/charts/city_margin.png', 12.5)
h('By hour band (all cities)', 2)
rows = [['Hour band (IST)', 'Orders', 'AOV', 'Margin / order', 'Margin before store cost']] + [[r['hour_band'], f"{r['orders']:,}", f"{r['aov']:.0f}", f"{r['margin']:.2f}", f"{r['var_margin']:.2f}"] for r in M['hour_band']]
table(rows, widths=[4, 2.6, 2.6, 3.2, 4.4], size=9)
h('Why night is negative and what would fix it', 2)
para(f"Before the fixed store cost a night order earns +{be['variable_margin_per_night_order']:.2f}. The store cost is Rs 2,300 per night-enabled store per night, so a store needs {be['breakeven_orders_per_store_night']:.1f} orders a night to break even. "
     f"Average volume is {be['orders_per_store_night']:.1f}. Bengaluru (45) and Mumbai (40) are close; Gurugram and Hyderabad (about 23) are roughly half-way. "
     f"Scenario (an assumption, not a measurement): keeping demand constant but running 10 night stores instead of 16 turns a Rs {-be['total_night_contribution_inr']:,.0f} loss into about a Rs {scen_total:,.0f} profit over the 56 nights.", size=9.5)
pic(f'{REP}/charts/breakeven.png', 12.5)

# ============================ M4 ============================
h('4. Experiment readout: free delivery vs control (M4)', 1)
h('Randomisation checks', 2)
rows = [['Check', 'Result', 'Verdict'],
 ['Group sizes (sample-ratio mismatch)', f"{ex['group_sizes']['free_delivery']:,} free vs {ex['group_sizes']['control']:,} control; chi-square p = {ex['srm_p']:.2f}", 'OK, consistent with 50/50'],
 ['City mix', f"chi-square p = {ex['city_balance_chi2_p']:.2f}", 'Balanced'],
 ['Orders per user before launch', f"{ex['pre_orders_per_user']['free_delivery']:.3f} vs {ex['pre_orders_per_user']['control']:.3f}; p = {ex['pre_orders_p']:.2f}", 'Balanced'],
 ['Account age at launch', f"p = {ex['tenure_diff_p']:.3f}; free group is about 3 days newer on average out of about 255", 'Statistically detectable but tiny; effect re-estimated with an adjustment below'],
 ['Delivery fee actually charged at night', f"free group Rs {ex['delivery_fee_night']['free']:.0f}; control Rs {ex['delivery_fee_night']['control']:.0f}", 'Treatment applied as designed']]
table(rows, widths=[4.5, 7.2, 5.5], size=8.5)
h('Effects (night, since launch)', 2)
ad = ex['adjusted_effect']
rows = [['Metric', 'Free delivery', 'Control', 'Difference (95% CI)', 'p-value'],
 ['Conversion: share of assigned users with 1+ night order', f"{100*cv['free']:.2f}%", f"{100*cv['control']:.2f}%", f"{cv['diff_pp']:+.2f} pp ({cv['ci_pp'][0]:+.2f} to {cv['ci_pp'][1]:+.2f})", f"{cv['p']:.2f}"],
 ['Frequency: night orders per assigned user', f"{fq['free']:.4f}", f"{fq['control']:.4f}", f"{fq['diff']:+.4f} ({fq['ci'][0]:+.4f} to {fq['ci'][1]:+.4f}); lift {fq['rel_lift_pct']:.1f}% ({fq['rel_lift_ci'][0]:.1f}% to {fq['rel_lift_ci'][1]:.1f}%)", '<0.001'],
 ['AOV (GMV per night order, Rs)', f"{ex['aov']['free']:.1f}", f"{ex['aov']['control']:.1f}", f"{ex['aov']['diff']:+.2f} ({ex['aov']['ci'][0]:+.1f} to {ex['aov']['ci'][1]:+.1f})", f"{ex['aov']['p']:.2f}"],
 ['Margin per night order incl. allocated store cost (Rs)', f"{ex['margin_per_order']['free']:.1f}", f"{ex['margin_per_order']['control']:.1f}", f"{ex['margin_per_order']['diff']:+.1f} ({ex['margin_per_order']['ci'][0]:+.1f} to {ex['margin_per_order']['ci'][1]:+.1f})", '<0.001'],
 ['Variable margin per assigned user (before store cost, Rs)', f"{vm['free_delivery']['var_per_user']:.2f}", f"{vm['control']['var_per_user']:.2f}", f"{vm_diff:+.2f}", '-']]
table(rows, widths=[5.6, 2.3, 2.3, 5.4, 1.6], size=8.5)
para(f"Reading it: free delivery makes people who already order at night order more often ({fq['rel_lift_pct']:.1f}% more), but it does not bring in new night users (conversion difference is inside noise). "
     f"AOV is unchanged. Each night order costs the Rs 25 fee, so variable margin per assigned user falls by about {inr(-vm_diff)} despite the extra orders. "
     f"Adjusting for account age and pre-launch ordering leaves the effect on frequency at {ad['free_delivery_coef']:+.4f} orders per user (unadjusted {ad['unadjusted_diff']:+.4f}), so the small age imbalance does not drive it.", size=9.5)
h('Novelty effect check', 2)
pic(f'{REP}/charts/novelty.png', 14.5)
para(f"The lift shrinks every week: {ex['weekly'][0]['lift_pct']:.0f}% in week 1, {ex['weekly'][3]['lift_pct']:.0f}% in week 4 and about 0% in week 8. "
     f"A straight line through the weekly lifts falls {abs(ex['lift_trend_slope_pp_per_week']):.1f} points per week (p = {ex['lift_trend_p']:.3f}). The 15% headline average is therefore an early-weeks number; "
     "the steady-state effect looks close to zero while the cost (about Rs 3 of margin per assigned user per week) stays constant.", size=9.5)
h('Could this result be wrong?', 2)
for t_ in ['Only 8 weeks: week-8 results are noisy (one week of about 1,700 orders per group), so "zero lift" is a best estimate, not proof.',
           'The Oct-Nov festive period overlaps the window; a seasonal swing could affect both groups, but randomisation should cancel it in the difference.',
           'Per-order margin comparisons use allocated fixed store cost, which depends on total volume; the variable-margin row avoids that and points the same way.',
           'We tested several outcomes; the frequency and margin results are strong enough (p < 0.001) to survive a multiple-testing correction, the conversion result is not significant either way.',
           'The test is user-level but the novelty and spillover (free-delivery users crowding riders and stores for control users) cannot be ruled out from this data.']:
    bullet(t_, size=9)

# ============================ M5 ============================
h('5. Dashboard (M5)', 1)
para("A Streamlit dashboard (app.py in the repository) shows orders, GMV, AOV, margin per order, repeat rate and on-time %, with filters for city, hour band, week and experiment group, "
     "plus a city -> store drill-down, a weekly trend and the experiment view. All numbers come from the same cleaned table as this report. Link: [PASTE LIVE DASHBOARD LINK HERE].", size=9.5)

# ============================ BONUS ============================
h('6. Bonus analyses', 1)
dpu = E['day_orders_per_user']
para(f"Do night users also order more during the day? No. Night users average {ex['day_orders_night_vs_nonnight_users']['true']:.3f} day orders since launch versus {ex['day_orders_night_vs_nonnight_users']['false']:.3f} for non-night users, "
     f"and free delivery did not change day ordering either ({dpu['free']:.3f} vs {dpu['control']:.3f}, p = {dpu['p']:.2f}). There is no visible halo effect on day demand.", bold_lead='Halo effect. ', size=9.5)
fw = M['forecast_weeks']
rows = [['Week starting', 'Forecast night orders', 'Range (about 95%)']] + [[d_, f"{fw[str(k)]['forecast']:,.0f}", f"{fw[str(k)]['low']:,.0f} to {fw[str(k)]['high']:,.0f}"] for k, d_ in zip(range(9, 13), ['23 Nov', '30 Nov', '7 Dec', '14 Dec'])]
para(f"4-week night demand forecast. Method: average of the last 4 weeks (weekly night orders have drifted from {M['weekly_night_orders']['1']:,} to about 3,550) with a day-of-week pattern; "
     f"a backtest (train weeks 1-4, predict weeks 5-8) had a {M['forecast_backtest']['mape_pct']:.1f}% average error. The forecast is flat because the last weeks show no trend; daily numbers are in outputs/forecast_daily.csv.", bold_lead='', size=9.5)
table(rows, widths=[4, 5, 5], size=9)
para('An "ask the data" chat was not built.', size=9, italic=True)

# ============================ M7 ============================
h('7. AI judgment (M7)', 1)
para('Claude (Anthropic) was used throughout: to profile the 340k-row file and spot the planted issues, to write the Python and SQL, to build the dashboard and to draft this report.', bold_lead='Where AI helped. ', size=9.5)
para('Every one of the 12 answers was computed twice, independently: once in pandas (src/answers.py) and once in DuckDB SQL (sql/02_answers.sql), and they match to the cent. Row counts are reconciled step by step from 340,249 to 316,981. '
     'The timezone fix was checked on the 1,547 duplicate pairs that exist once in UTC and once in IST: after adding 5h30m all pairs have identical timestamps. The dashboard was smoke-tested with filters applied.', bold_lead='How it was checked. ', size=9.5)
para('The first version of the store-cost step counted 57 nights since launch instead of 56. It took the last date from all rows, but refund rows are stamped about 6 hours after the order, so refunds for 22 Nov orders landed on 23 Nov and created a phantom night. '
     'That made the fixed cost too high: night margin came out at -22.78 instead of -21.52, and Hyderabad at -53.96 instead of -52.14. It was caught by checking the last dates in the data and the 896 store-nights (16 x 56), and fixed by taking the last date from delivered orders only. '
     'A second slip: DuckDB silently read the mixed timestamp column as a timezone-aware type, which broke the UTC detection until the column was read as text.', bold_lead='One place AI was wrong. ', size=9.5)
para('The Rs 2,300 store cost is a fixed cost; the 10-store scenario and any forecast are assumptions that need a pilot. Treat the AI output as analyst-grade work to be checked, not as ground truth.', bold_lead='Limits. ', size=9.5)

# ============================ APPENDIX ============================
h('Appendix: definitions and repository map', 1)
for t_ in ['Night = hour of IST timestamp 0 to 3. Since launch = 28 Sep 2026 00:00 IST or later. Data runs to 22 Nov 2026 (56 nights since launch).',
           'Net revenue = 22% x (GMV - discount) + delivery fee. Contribution = net revenue - rider cost by hour - Rs 7 packaging - night store cost allocated over the orders of each store-night (night orders only).',
           'Refunded GMV = the negative -R rows, attached to the original order. Net GMV = GMV - refunded GMV. Refund rate = refunded GMV / GMV.',
           'Repository: src/clean.py (cleaning), src/answers.py (12 answers), src/experiment.py (M4), src/margin.py (M2 + forecast), sql/ (DuckDB SQL), app.py (dashboard), report/ (this report).']:
    bullet(t_, size=9)
doc.save(f'{REP}/Zippto_Night_Owl_Report.docx'); print('saved')
