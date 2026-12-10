USE OlistRetailDW;
GO

-- 1. Clean Products View (Handles the 610 NULLs and 13 untranslated categories)
CREATE OR ALTER VIEW dbo.vw_clean_products AS
SELECT 
    p.product_id,
    COALESCE(t.product_category_name_english, p.product_category_name, 'uncategorized') AS category_english,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm
FROM dbo.olist_products p
LEFT JOIN dbo.product_category_translation t
    ON p.product_category_name = t.product_category_name;
GO

-- 2. Clean Geolocation View (1 row per ZIP prefix so joins never duplicate orders)
CREATE OR ALTER VIEW dbo.vw_clean_geolocation AS
SELECT 
    geolocation_zip_code_prefix AS zip_code_prefix,
    AVG(geolocation_lat) AS avg_lat,
    AVG(geolocation_lng) AS avg_lng,
    MAX(geolocation_city) AS city,
    MAX(geolocation_state) AS state
FROM dbo.olist_geolocation
GROUP BY geolocation_zip_code_prefix;
GO

-- 3. Clean Orders View (Links actual human customer_unique_id, excludes canceled/unavailable, adds review & shipping metrics)
CREATE OR ALTER VIEW dbo.vw_clean_orders AS
WITH DeduplicatedReviews AS (
    SELECT 
        order_id,
        AVG(CAST(review_score AS FLOAT)) AS avg_review_score,
        COUNT(review_id) AS review_count
    FROM dbo.olist_order_reviews
    GROUP BY order_id
),
OrderFinancials AS (
    SELECT 
        order_id,
        COUNT(order_item_id) AS total_items,
        SUM(price) AS items_revenue,
        SUM(freight_value) AS freight_revenue,
        SUM(price + freight_value) AS total_order_value
    FROM dbo.olist_order_items
    GROUP BY order_id
)
SELECT 
    o.order_id,
    c.customer_unique_id,
    c.customer_zip_code_prefix,
    c.customer_city,
    c.customer_state,
    o.order_status,
    o.order_purchase_timestamp,
    FORMAT(o.order_purchase_timestamp, 'yyyy-MM') AS order_year_month,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    -- Positive number = delivered late; Negative = delivered early
    DATEDIFF(DAY, o.order_estimated_delivery_date, o.order_delivered_customer_date) AS delivery_delay_days,
    COALESCE(f.total_items, 0) AS total_items,
    COALESCE(f.items_revenue, 0) AS items_revenue,
    COALESCE(f.freight_revenue, 0) AS freight_revenue,
    COALESCE(f.total_order_value, 0) AS total_order_value,
    r.avg_review_score
FROM dbo.olist_orders o
INNER JOIN dbo.olist_customers c 
    ON o.customer_id = c.customer_id
LEFT JOIN OrderFinancials f 
    ON o.order_id = f.order_id
LEFT JOIN DeduplicatedReviews r 
    ON o.order_id = r.order_id
WHERE o.order_status NOT IN ('canceled', 'unavailable');
GO

-- Quick verification check:
SELECT TOP 5 * FROM dbo.vw_clean_orders;
GO