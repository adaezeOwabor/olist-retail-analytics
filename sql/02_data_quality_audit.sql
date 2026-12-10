USE OlistRetailDW;
GO

-- Check 1: Total orders vs. actual unique human customers
SELECT 
    COUNT(*) AS total_order_rows,
    COUNT(DISTINCT customer_id) AS unique_order_customer_ids,
    COUNT(DISTINCT customer_unique_id) AS actual_unique_humans
FROM dbo.olist_customers;

-- Check 2: Breakdown of order statuses (how many are canceled, unavailable, etc.?)
SELECT 
    order_status,
    COUNT(*) AS order_count,
    CAST(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER() AS DECIMAL(5,2)) AS pct_of_total
FROM dbo.olist_orders
GROUP BY order_status
ORDER BY order_count DESC;

-- Check 3: Products missing a category name or English translation
SELECT 
    COUNT(*) AS total_products,
    SUM(CASE WHEN p.product_category_name IS NULL THEN 1 ELSE 0 END) AS missing_portuguese_category,
    SUM(CASE WHEN p.product_category_name IS NOT NULL AND t.product_category_name_english IS NULL THEN 1 ELSE 0 END) AS missing_english_translation
FROM dbo.olist_products p
LEFT JOIN dbo.product_category_translation t
    ON p.product_category_name = t.product_category_name;

-- Check 4: Duplicate review_ids in olist_order_reviews
SELECT 
    COUNT(*) AS total_review_rows,
    COUNT(DISTINCT review_id) AS distinct_review_ids,
    COUNT(*) - COUNT(DISTINCT review_id) AS duplicate_review_rows
FROM dbo.olist_order_reviews;

-- Check 5: Orders with missing delivery dates despite being marked 'delivered'
SELECT 
    COUNT(*) AS delivered_without_timestamp
FROM dbo.olist_orders
WHERE order_status = 'delivered' 
  AND order_delivered_customer_date IS NULL;