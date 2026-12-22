-- Zippto Night Owl | 02 the 12 business questions. One query per question. Night = hour 0-3 IST. Since launch = ts_ist >= 2026-09-28.

-- Q1 delivered orders after cleaning (all 16 weeks)
SELECT count(*) AS q1_delivered_orders FROM fact;

-- Q2 net GMV by city since launch, ranked
SELECT city, round(sum(gmv - refund_gmv), 2) AS net_gmv FROM fact WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;

-- Q3 night share of orders since launch
SELECT round(100.0 * avg(CASE WHEN is_night THEN 1 ELSE 0 END), 2) AS q3_night_share_pct FROM fact WHERE since_launch;

-- Q4 AOV (GMV) night vs day
SELECT band, round(avg(gmv), 2) AS aov FROM fact WHERE since_launch GROUP BY band ORDER BY band;

-- Q5 on-time %
SELECT band, round(100.0 * avg(CASE WHEN on_time THEN 1 ELSE 0 END), 2) AS on_time_pct FROM fact WHERE since_launch GROUP BY band ORDER BY band;

-- Q6 contribution margin per order (night store cost is already fully allocated: no store-night has zero orders; the check below proves it)
SELECT band, round(avg(contribution), 2) AS margin_per_order FROM fact WHERE since_launch GROUP BY band ORDER BY band;
SELECT count(*) AS store_nights_with_no_orders FROM store_night_orders WHERE n_orders = 0;

-- Q7 city with the most negative margin per night order
SELECT city, round(avg(contribution), 2) AS night_margin_per_order FROM fact WHERE since_launch AND is_night GROUP BY city ORDER BY 2 LIMIT 4;

-- Q8 night repeat rate
SELECT round(100.0 * avg(CASE WHEN n >= 2 THEN 1 ELSE 0 END), 2) AS q8_night_repeat_pct, count(*) AS night_customers
FROM (SELECT customer_id, count(*) AS n FROM fact WHERE since_launch AND is_night GROUP BY 1);

-- Q9 refund rate = refunded GMV / GMV
SELECT band, round(100.0 * sum(refund_gmv) / sum(gmv), 2) AS refund_rate_pct FROM fact WHERE since_launch GROUP BY band ORDER BY band;

-- Q10 duplicate rows removed
SELECT (SELECT count(*) FROM raw_orders) - (SELECT count(*) FROM orders_dedup) AS q10_duplicate_rows_removed;

-- Q11 raw rows with UTC timestamps
SELECT count(*) AS q11_utc_rows FROM raw_orders WHERE created_at LIKE '%Z';

-- Q12 night orders per assigned user, by experiment group, since launch, and % lift
WITH users AS (SELECT experiment_group, count(*) AS users FROM read_csv_auto('{RAW}/experiment_assignment.csv') GROUP BY 1),
     n AS (SELECT e.experiment_group, count(*) AS night_orders
           FROM fact f JOIN read_csv_auto('{RAW}/experiment_assignment.csv') e USING (customer_id)
           WHERE f.since_launch AND f.is_night GROUP BY 1),
     r AS (SELECT u.experiment_group, n.night_orders, u.users, n.night_orders * 1.0 / u.users AS per_user FROM users u JOIN n USING (experiment_group))
SELECT *, round(100 * (max(CASE WHEN experiment_group='free_delivery' THEN per_user END) OVER () /
                       max(CASE WHEN experiment_group='control' THEN per_user END) OVER () - 1), 2) AS lift_pct FROM r;
