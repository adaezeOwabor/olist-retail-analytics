USE OlistRetailDW;
GO

CREATE OR ALTER VIEW dbo.vw_customer_rfm_features AS
WITH DatasetAnchor AS (
    SELECT MAX(order_purchase_timestamp) AS max_order_date
    FROM dbo.vw_clean_orders
),
PaymentBehavior AS (
    -- Summarize installment and voucher usage per human customer
    SELECT 
        c.customer_unique_id,
        AVG(CAST(p.payment_installments AS FLOAT)) AS avg_installments,
        SUM(CASE WHEN p.payment_type = 'voucher' THEN 1 ELSE 0 END) AS voucher_payments_count
    FROM dbo.olist_order_payments p
    INNER JOIN dbo.olist_orders o ON p.order_id = o.order_id
    INNER JOIN dbo.olist_customers c ON o.customer_id = c.customer_id
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
    GROUP BY c.customer_unique_id
),
CustomerOrders AS (
    -- Aggregate order history, CLV, AOV, shipping delays, reviews, and macro context per human
    SELECT 
        o.customer_unique_id,
        MAX(o.customer_state) AS customer_state,
        MAX(o.customer_city) AS customer_city,
        COUNT(DISTINCT o.order_id) AS purchase_frequency,
        SUM(o.total_order_value) AS historical_clv,
        AVG(o.total_order_value) AS avg_order_value,
        SUM(o.total_items) AS total_items_purchased,
        MIN(o.order_purchase_timestamp) AS first_order_date,
        MAX(o.order_purchase_timestamp) AS last_order_date,
        AVG(CAST(o.delivery_delay_days AS FLOAT)) AS avg_delivery_delay_days,
        AVG(o.avg_review_score) AS avg_review_score,
        AVG(m.brl_usd_rate) AS avg_brl_usd_at_purchase,
        AVG(m.ipca_monthly_inflation_pct) AS avg_inflation_at_purchase
    FROM dbo.vw_clean_orders o
    LEFT JOIN dbo.macro_economic_indicators m
        ON o.order_year_month = m.year_month
    GROUP BY o.customer_unique_id
),
ScoredCustomers AS (
    SELECT 
        co.*,
        DATEDIFF(DAY, co.last_order_date, da.max_order_date) AS recency_days,
        COALESCE(pb.avg_installments, 1) AS avg_installments,
        COALESCE(pb.voucher_payments_count, 0) AS voucher_payments_count,
        -- Score Recency (1 = oldest/least recent, 4 = most recent) and Monetary (1 = lowest spend, 4 = highest spend)
        NTILE(4) OVER (ORDER BY DATEDIFF(DAY, co.last_order_date, da.max_order_date) DESC) AS r_score,
        NTILE(4) OVER (ORDER BY co.historical_clv ASC) AS m_score
    FROM CustomerOrders co
    CROSS JOIN DatasetAnchor da
    LEFT JOIN PaymentBehavior pb
        ON co.customer_unique_id = pb.customer_unique_id
)
SELECT 
    customer_unique_id,
    customer_state,
    customer_city,
    recency_days,
    purchase_frequency,
    CAST(historical_clv AS DECIMAL(10,2)) AS historical_clv,
    CAST(avg_order_value AS DECIMAL(10,2)) AS avg_order_value,
    total_items_purchased,
    CAST(avg_delivery_delay_days AS DECIMAL(6,2)) AS avg_delivery_delay_days,
    CAST(avg_review_score AS DECIMAL(4,2)) AS avg_review_score,
    CAST(avg_installments AS DECIMAL(4,2)) AS avg_installments,
    voucher_payments_count,
    CAST(avg_brl_usd_at_purchase AS DECIMAL(6,2)) AS avg_brl_usd_at_purchase,
    CAST(avg_inflation_at_purchase AS DECIMAL(6,3)) AS avg_inflation_at_purchase,
    r_score,
    m_score,
    -- Assign Business Customer Segments
    CASE 
        WHEN purchase_frequency >= 2 AND r_score >= 3 THEN 'Loyal Repeat Champions'
        WHEN purchase_frequency >= 2 AND r_score <= 2 THEN 'At-Risk Repeat Buyers'
        WHEN purchase_frequency = 1 AND m_score >= 3 AND r_score <= 2 THEN 'At-Risk High-Value One-Timers'
        WHEN purchase_frequency = 1 AND (avg_installments >= 4 OR voucher_payments_count >= 1) THEN 'Installment / Voucher Driven'
        WHEN purchase_frequency = 1 AND r_score = 4 THEN 'Recent New Buyers'
        ELSE 'Standard One-Time Buyers'
    END AS customer_segment
FROM ScoredCustomers;
GO

-- Check the segment breakdown right away!
SELECT 
    customer_segment,
    COUNT(*) AS customer_count,
    CAST(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER() AS DECIMAL(5,2)) AS pct_customers,
    CAST(SUM(historical_clv) AS DECIMAL(12,2)) AS total_segment_revenue,
    CAST(AVG(historical_clv) AS DECIMAL(10,2)) AS avg_clv,
    CAST(AVG(avg_review_score) AS DECIMAL(4,2)) AS avg_review
FROM dbo.vw_customer_rfm_features
GROUP BY customer_segment
ORDER BY total_segment_revenue DESC;
GO