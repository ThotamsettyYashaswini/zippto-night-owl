-- Zippto Night Owl | 01 cleaning + margin model (DuckDB SQL)
-- {RAW} is replaced by the folder holding the unzipped dataset.

CREATE OR REPLACE TABLE raw_orders AS SELECT * FROM read_csv_auto('{RAW}/orders.csv', types={'created_at': 'VARCHAR'});

-- M1.1 / Q11: legacy_pos rows carry UTC timestamps (they end with 'Z'). App rows are IST.
-- M1.2: 13 city spellings -> 4 cities. M1.3: convert everything to IST (+05:30).
CREATE OR REPLACE TABLE orders_ist AS
SELECT *,
  CASE WHEN created_at LIKE '%Z'
       THEN strptime(replace(replace(created_at,'T',' '),'Z',''), '%Y-%m-%d %H:%M:%S') + INTERVAL 330 MINUTE
       ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S') END AS ts_ist,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city_clean
FROM raw_orders;

-- M1.4 / Q10: duplicates = same order_id twice (an app copy and a legacy_pos copy, or a repeated row). Keep one.
CREATE OR REPLACE TABLE orders_dedup AS
SELECT * EXCLUDE (rn) FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY (source_system = 'app') DESC) AS rn FROM orders_ist)
WHERE rn = 1;

-- M1.5: refunds are separate negative rows whose id ends in -R. Fold them back onto the original order.
CREATE OR REPLACE TABLE refunds AS
SELECT substr(order_id, 1, length(order_id) - 2) AS order_id, -sum(gmv) AS refund_gmv
FROM orders_dedup WHERE order_id LIKE '%-R' AND NOT is_test GROUP BY 1;

-- M1.6: test orders (is_test, customer C_TEST_QA) are dropped; cancelled orders are dropped (delivered only).
CREATE OR REPLACE TABLE sales AS
SELECT o.*, coalesce(r.refund_gmv, 0) AS refund_gmv,
  hour(o.ts_ist) AS hr, hour(o.ts_ist) < 4 AS is_night,
  o.ts_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
  CAST(o.ts_ist AS DATE) AS dt,
  o.delivered_minutes <= o.promised_minutes AS on_time
FROM orders_dedup o LEFT JOIN refunds r USING (order_id)
WHERE o.status = 'DELIVERED' AND NOT o.is_test AND o.order_id NOT LIKE '%-R';

-- Costs (cost_sheet.json: 22% margin on goods, Rs 7 packaging, Rs 2,300 per night-enabled store per night)
CREATE OR REPLACE TABLE rider_cost AS SELECT * FROM read_csv_auto('{RAW}/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv_auto('{RAW}/stores.csv');

-- every night-enabled store x every night since launch (56 nights, 16 stores = 896 store-nights), even with zero orders
CREATE OR REPLACE TABLE store_nights AS
SELECT s.store_id, s.city, CAST(d.dt AS DATE) AS dt, 2300.0 AS store_night_cost
FROM stores s,
     (SELECT unnest(generate_series(DATE '2026-09-28', (SELECT max(dt) FROM sales), INTERVAL 1 DAY)) AS dt) d
WHERE s.night_enabled;

CREATE OR REPLACE TABLE store_night_orders AS
SELECT sn.*, coalesce(c.n, 0) AS n_orders
FROM store_nights sn LEFT JOIN (
  SELECT store_id, dt, count(*) AS n FROM sales WHERE is_night AND since_launch GROUP BY 1, 2) c USING (store_id, dt);

-- one row per delivered order with the full margin build-up
CREATE OR REPLACE TABLE fact AS
SELECT s.order_id, s.customer_id, s.store_id, s.city_clean AS city, s.ts_ist, s.hr, s.dt,
  CASE WHEN s.is_night THEN 'Night' ELSE 'Day' END AS band, s.is_night, s.since_launch,
  s.gmv, s.discount, s.delivery_fee, s.refund_gmv, s.on_time,
  0.22 * (s.gmv - s.discount) + s.delivery_fee AS net_revenue,
  rc.rider_cost_per_order AS rider_cost, 7.0 AS packaging_cost,
  CASE WHEN s.is_night AND s.since_launch AND sno.n_orders > 0 THEN 2300.0 / sno.n_orders ELSE 0 END AS night_store_cost
FROM sales s
JOIN rider_cost rc ON rc.hour = s.hr
LEFT JOIN store_night_orders sno ON sno.store_id = s.store_id AND sno.dt = s.dt;

ALTER TABLE fact ADD COLUMN contribution DOUBLE;
UPDATE fact SET contribution = net_revenue - rider_cost - packaging_cost - night_store_cost;
