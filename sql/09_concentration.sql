-- How concentrated the revenue from won deals is.
CREATE OR REPLACE TABLE rpt_concentration AS
WITH ranked AS (
    SELECT
        seller_id,
        COALESCE(gmv, 0) AS gmv,
        ROW_NUMBER() OVER (ORDER BY COALESCE(gmv, 0) DESC) AS rn,
        COUNT(*) OVER ()                                   AS n,
        SUM(COALESCE(gmv, 0)) OVER ()                      AS total_gmv
    FROM seller_revenue
)
SELECT
    bucket,
    COUNT(*)                                       AS sellers,
    ROUND(SUM(gmv), 0)                             AS gmv_brl,
    ROUND(100.0 * SUM(gmv) / MAX(total_gmv), 1)    AS pct_of_gmv
FROM (
    SELECT *, CASE WHEN rn <= CEIL(n * 0.05)  THEN 'top 5%'
                   WHEN rn <= CEIL(n * 0.20) THEN 'next 15%'
                   WHEN rn <= CEIL(n * 0.50) THEN 'next 30%'
                   ELSE 'bottom 50%' END AS bucket
    FROM ranked
)
GROUP BY bucket
ORDER BY gmv_brl DESC;
