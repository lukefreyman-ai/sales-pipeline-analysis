-- Staging: typed views over the raw Olist CSVs.
-- One row per marketing-qualified lead, per closed deal, per order line.

CREATE OR REPLACE VIEW stg_mql AS
SELECT
    mql_id,
    CAST(first_contact_date AS DATE)            AS first_contact_date,
    landing_page_id,
    COALESCE(NULLIF(TRIM(origin), ''), 'unknown') AS origin
FROM read_csv_auto('data/raw/mql.csv', header = true);

CREATE OR REPLACE VIEW stg_deals AS
SELECT
    mql_id,
    seller_id,
    sdr_id,
    sr_id,
    CAST(won_date AS TIMESTAMP)                                  AS won_at,
    CAST(won_date AS DATE)                                       AS won_date,
    DATE_TRUNC('month', CAST(won_date AS DATE))                  AS won_month,
    COALESCE(NULLIF(TRIM(business_segment), ''), 'unknown')      AS business_segment,
    COALESCE(NULLIF(TRIM(lead_type), ''), 'unknown')             AS lead_type,
    COALESCE(NULLIF(TRIM(business_type), ''), 'unknown')         AS business_type,
    COALESCE(NULLIF(TRIM(lead_behaviour_profile), ''), 'unknown') AS lead_behaviour_profile,
    TRY_CAST(declared_monthly_revenue AS DOUBLE)                 AS declared_monthly_revenue,
    TRY_CAST(declared_product_catalog_size AS DOUBLE)            AS declared_catalog_size,
    has_company,
    has_gtin
FROM read_csv_auto('data/raw/closed_deals.csv', header = true);

-- Order lines, excluding cancelled and unavailable orders so revenue is bookable.
CREATE OR REPLACE VIEW stg_order_lines AS
SELECT
    i.order_id,
    i.order_item_id,
    i.seller_id,
    i.product_id,
    CAST(i.price AS DOUBLE)                                       AS price,
    CAST(i.freight_value AS DOUBLE)                               AS freight_value,
    o.order_status,
    CAST(o.order_purchase_timestamp AS TIMESTAMP)                 AS purchased_at,
    DATE_TRUNC('month', CAST(o.order_purchase_timestamp AS DATE)) AS purchase_month
FROM read_csv_auto('data/raw/order_items.csv', header = true) i
JOIN read_csv_auto('data/raw/orders.csv', header = true) o USING (order_id)
WHERE o.order_status NOT IN ('canceled', 'unavailable');

-- The pipeline spine: every lead, whether it closed, and when.
CREATE OR REPLACE VIEW pipeline AS
SELECT
    m.mql_id,
    m.first_contact_date,
    m.origin,
    m.landing_page_id,
    d.seller_id,
    d.sr_id,
    d.sdr_id,
    d.won_date,
    d.won_month,
    d.business_segment,
    d.lead_type,
    d.business_type,
    d.declared_monthly_revenue,
    d.seller_id IS NOT NULL                                   AS is_won,
    DATE_DIFF('day', m.first_contact_date, d.won_date)        AS cycle_days
FROM stg_mql m
LEFT JOIN stg_deals d USING (mql_id);

-- Revenue actually booked by each won seller, and when it started.
CREATE OR REPLACE VIEW seller_revenue AS
SELECT
    d.seller_id,
    d.won_date,
    d.won_month,
    MIN(l.purchased_at)                                        AS first_order_at,
    DATE_DIFF('day', d.won_date, CAST(MIN(l.purchased_at) AS DATE)) AS days_to_first_order,
    COUNT(DISTINCT l.order_id)                                 AS orders,
    COUNT(*)                                                   AS items,
    SUM(l.price)                                               AS gmv,
    SUM(l.freight_value)                                       AS freight
FROM stg_deals d
LEFT JOIN stg_order_lines l ON l.seller_id = d.seller_id
GROUP BY 1, 2, 3;
