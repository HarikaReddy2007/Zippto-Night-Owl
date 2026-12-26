
-- ZIPPTO NIGHT OWL
-- M3: BUSINESS ANALYSIS SQL QUERIES
-- Database: PostgreSQL
-- Data: Cleaned delivered orders and refunds

-- Q1. Total delivered orders across 16 weeks
SELECT COUNT(*) AS total_delivered_orders
FROM cleaned_delivered;


-- Q2. Net GMV by city since launch
-- Refunds are linked to original orders using the -R suffix.

WITH linked_refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS original_order_id,
        SUM(ABS(gmv)) AS refunded_gmv
    FROM cleaned_refunds
    GROUP BY REPLACE(order_id, '-R', '')
),
city_gmv AS (
    SELECT
        d.city,
        SUM(d.gmv) AS delivered_gmv,
        SUM(COALESCE(r.refunded_gmv, 0)) AS refunded_gmv
    FROM cleaned_delivered d
    LEFT JOIN linked_refunds r
        ON d.order_id = r.original_order_id
    WHERE d.created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
    GROUP BY d.city
)
SELECT
    city,
    delivered_gmv,
    refunded_gmv,
    delivered_gmv - refunded_gmv AS net_gmv
FROM city_gmv
ORDER BY net_gmv DESC;


-- Q3. Night order share since launch
SELECT
    COUNT(*) FILTER (
        WHERE EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
    ) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_order_share_percent
FROM cleaned_delivered
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30';


-- Q4. Average order value: night vs day
SELECT
    CASE
        WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
        THEN 'Night'
        ELSE 'Day'
    END AS time_band,
    COUNT(*) AS total_orders,
    SUM(gmv) AS total_gmv,
    ROUND(SUM(gmv) / NULLIF(COUNT(*), 0), 2) AS aov
FROM cleaned_delivered
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY time_band
ORDER BY time_band;


-- Q5. On-time delivery percentage: night vs day
SELECT
    CASE
        WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
        THEN 'Night'
        ELSE 'Day'
    END AS time_band,
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS on_time_percentage
FROM cleaned_delivered
WHERE created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30'
GROUP BY time_band
ORDER BY time_band;

-- Q6. Contribution margin: Night vs Day

WITH order_costs AS (
    SELECT
        CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
             THEN 'Night' ELSE 'Day' END AS time_period,
        gmv, discount, delivery_fee,
        CASE
            WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3 THEN 58
            WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 4 AND 5 THEN 42
            WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 6 AND 21 THEN 34
            ELSE 42
        END AS rider_cost
    FROM cleaned_delivered
    WHERE created_at_ist >= '2026-09-28 00:00:00+05:30'
)
SELECT
    time_period,
    COUNT(*) AS total_orders,
    ROUND(SUM(0.22*(gmv-discount)+delivery_fee),2) AS net_revenue,
    SUM(rider_cost) AS rider_cost,
    COUNT(*)*7 AS packaging_cost,
    ROUND(
        SUM(0.22*(gmv-discount)+delivery_fee)
        - SUM(rider_cost) - COUNT(*)*7
        - CASE WHEN time_period='Night' THEN 2060800 ELSE 0 END,
        2
    ) AS contribution_margin
FROM order_costs
GROUP BY time_period
ORDER BY time_period;


-- Q7. Most loss-making city per night order

WITH night_city AS (
    SELECT
        city,
        COUNT(*) AS night_orders,
        SUM(0.22*(gmv-discount)+delivery_fee-58-7)
            AS variable_contribution
    FROM cleaned_delivered
    WHERE created_at_ist >= '2026-09-28 00:00:00+05:30'
      AND EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
    GROUP BY city
)
SELECT
    city,
    night_orders,
    ROUND(variable_contribution,2) AS variable_contribution,
    515200 AS allocated_store_cost,
    ROUND(variable_contribution-515200,2) AS total_contribution_margin,
    ROUND((variable_contribution-515200)/night_orders,2)
        AS contribution_margin_per_order
FROM night_city
ORDER BY contribution_margin_per_order ASC;


-- Q8. Night repeat customer rate

WITH customer_night_orders AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM cleaned_delivered
    WHERE created_at_ist >= '2026-09-28 00:00:00+05:30'
      AND EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    COUNT(*) FILTER (WHERE night_orders > 1) AS repeat_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE night_orders > 1) / COUNT(*), 2
    ) AS night_repeat_rate
FROM customer_night_orders;


-- Q9. Refund rate: Night vs Day

WITH order_refunds AS (
    SELECT
        d.order_id,
        CASE WHEN EXTRACT(HOUR FROM d.created_at_ist) BETWEEN 0 AND 3
             THEN 'Night' ELSE 'Day' END AS time_period,
        d.gmv,
        COALESCE(SUM(ABS(r.gmv)),0) AS refunded_gmv
    FROM cleaned_delivered d
    LEFT JOIN cleaned_refunds r
        ON d.order_id = REGEXP_REPLACE(r.order_id, '-R$', '')
    WHERE d.created_at_ist >= '2026-09-28 00:00:00+05:30'
    GROUP BY d.order_id, d.created_at_ist, d.gmv
)
SELECT
    time_period,
    ROUND(SUM(gmv),2) AS total_gmv,
    ROUND(SUM(refunded_gmv),2) AS refunded_gmv,
    ROUND(100.0*SUM(refunded_gmv)/SUM(gmv),2)
        AS refund_rate_percentage
FROM order_refunds
GROUP BY time_period
ORDER BY time_period;

-- Q10. Duplicate order rows removed

-- Verify that no duplicate order IDs remain after cleaning.
SELECT
    COUNT(*) AS total_cleaned_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS remaining_duplicate_rows
FROM cleaned_transactions;

-- Raw cleaning audit:
-- Additional duplicate order-ID rows removed: 3,702
-- Exact duplicate rows: 1,133 (included in the 3,702)


-- Q11. Raw rows with UTC timestamps

-- Raw-data audit result:
-- UTC timestamp rows in the original orders.csv: 102,224
-- These were legacy_pos records converted from UTC to IST.
-- The original raw orders.csv has not been imported into PostgreSQL,
-- so this count comes from the Python data-quality audit.


-- Q12: Experiment analysis - Night orders per assigned user

WITH night_orders AS (
    SELECT customer_id, COUNT(*) AS night_order_count
    FROM cleaned_delivered
    WHERE created_at_ist >= '2026-09-28 00:00:00+05:30'
      AND EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
),
group_metrics AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS assigned_users,
        COUNT(*) FILTER (
            WHERE COALESCE(n.night_order_count, 0) > 0
        ) AS converted_users,
        SUM(COALESCE(n.night_order_count, 0)) AS total_night_orders,
        AVG(COALESCE(n.night_order_count, 0)) AS orders_per_assigned_user
    FROM experiment_assignment e
    LEFT JOIN night_orders n
        ON e.customer_id = n.customer_id
    GROUP BY e.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    converted_users,
    total_night_orders,
    ROUND(orders_per_assigned_user::numeric, 4)
        AS orders_per_assigned_user
FROM group_metrics
ORDER BY experiment_group;

-- Experiment lift: +14.85%