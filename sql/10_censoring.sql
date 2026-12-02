-- Right-censoring check. The order data stops before the last deal was won, so a
-- late deal can look un-activated only because there was no time left to observe it.
-- This re-states activation on deals that had a full 60 and 90 day window.
CREATE OR REPLACE TABLE rpt_activation_window AS
WITH b AS (SELECT CAST(MAX(purchased_at) AS DATE) AS last_order FROM stg_order_lines)
SELECT
    w.window_days,
    COUNT(*)                                                            AS won_with_full_window,
    COUNT(*) FILTER (WHERE r.orders > 0)                                AS activated_ever,
    ROUND(100.0 * COUNT(*) FILTER (WHERE r.orders > 0) / COUNT(*), 1)    AS activation_pct,
    COUNT(*) FILTER (WHERE r.days_to_first_order <= w.window_days)       AS activated_in_window,
    ROUND(100.0 * COUNT(*) FILTER (WHERE r.days_to_first_order <= w.window_days)
          / COUNT(*), 1)                                                AS activation_in_window_pct
FROM (SELECT * FROM (VALUES (60), (90), (180)) AS t(window_days)) w
CROSS JOIN b
JOIN stg_deals d ON d.won_date <= b.last_order - w.window_days
LEFT JOIN seller_revenue r ON r.seller_id = d.seller_id
GROUP BY w.window_days
ORDER BY w.window_days;

-- Deals won after the order data ends: these can never show revenue.
CREATE OR REPLACE TABLE rpt_censored_deals AS
WITH b AS (SELECT CAST(MAX(purchased_at) AS DATE) AS last_order FROM stg_order_lines)
SELECT
    (SELECT last_order FROM b)                                    AS last_order_date,
    MAX(d.won_date)                                               AS last_won_date,
    COUNT(*)                                                      AS won_deals,
    COUNT(*) FILTER (WHERE d.won_date > (SELECT last_order FROM b)) AS won_after_data_ends,
    COUNT(*) FILTER (WHERE d.won_date > (SELECT last_order FROM b) - 60) AS won_with_under_60_days
FROM stg_deals d;
