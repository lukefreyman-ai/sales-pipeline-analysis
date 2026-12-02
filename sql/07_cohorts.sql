-- Cohort revenue. Each won deal belongs to the month it closed; months_since_won
-- counts calendar months from the close month. Only cohort-months that were fully
-- observable in the order data are kept, so curves are not truncated unevenly.
CREATE OR REPLACE TABLE rpt_cohort AS
WITH bounds AS (
    SELECT DATE_TRUNC('month', MAX(purchased_at)) AS last_full_month FROM stg_order_lines
), lines AS (
    SELECT
        d.seller_id,
        d.won_month,
        DATE_DIFF('month', d.won_month, DATE_TRUNC('month', l.purchased_at)) AS months_since_won,
        l.order_id,
        l.price
    FROM stg_deals d
    JOIN stg_order_lines l ON l.seller_id = d.seller_id
    WHERE l.purchased_at >= d.won_at
), cohort_size AS (
    SELECT won_month, COUNT(*) AS won_deals FROM stg_deals GROUP BY 1
)
SELECT
    c.won_month,
    c.won_deals,
    l.months_since_won,
    COUNT(DISTINCT l.seller_id)                                        AS active_sellers,
    ROUND(100.0 * COUNT(DISTINCT l.seller_id) / c.won_deals, 1)        AS pct_cohort_active,
    ROUND(SUM(l.price), 0)                                             AS gmv_brl,
    ROUND(SUM(l.price) / c.won_deals, 0)                               AS gmv_per_won_deal_brl
FROM cohort_size c
JOIN lines l USING (won_month)
WHERE l.months_since_won >= 0
  AND DATE_ADD(c.won_month, INTERVAL (l.months_since_won) MONTH) <= (SELECT last_full_month FROM bounds)
GROUP BY 1, 2, 3
ORDER BY 1, 3;

-- Average curve across cohorts, weighted by deals, for cohorts with 3+ months observed.
CREATE OR REPLACE TABLE rpt_cohort_curve AS
WITH obs AS (
    SELECT won_month, MAX(months_since_won) AS months_observed FROM rpt_cohort GROUP BY 1
)
SELECT
    c.months_since_won,
    SUM(c.won_deals)                                        AS cohort_deals,
    SUM(c.active_sellers)                                   AS active_sellers,
    ROUND(100.0 * SUM(c.active_sellers) / SUM(c.won_deals), 1) AS pct_active,
    ROUND(SUM(c.gmv_brl) / SUM(c.won_deals), 0)             AS gmv_per_won_deal_brl
FROM rpt_cohort c
JOIN obs o USING (won_month)
WHERE o.months_observed >= 3
GROUP BY 1
ORDER BY 1;
