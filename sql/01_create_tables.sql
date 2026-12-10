USE OlistRetailDW;
GO

-- 1. Customers
CREATE TABLE dbo.olist_customers (
    customer_id VARCHAR(50) NOT NULL PRIMARY KEY,
    customer_unique_id VARCHAR(50) NOT NULL,
    customer_zip_code_prefix VARCHAR(10) NULL,
    customer_city NVARCHAR(100) NULL,
    customer_state CHAR(2) NULL
);

-- 2. Sellers
CREATE TABLE dbo.olist_sellers (
    seller_id VARCHAR(50) NOT NULL PRIMARY KEY,
    seller_zip_code_prefix VARCHAR(10) NULL,
    seller_city NVARCHAR(100) NULL,
    seller_state CHAR(2) NULL
);

-- 3. Category Translation
CREATE TABLE dbo.product_category_translation (
    product_category_name NVARCHAR(100) NOT NULL PRIMARY KEY,
    product_category_name_english NVARCHAR(100) NULL
);

-- 4. Products
CREATE TABLE dbo.olist_products (
    product_id VARCHAR(50) NOT NULL PRIMARY KEY,
    product_category_name NVARCHAR(100) NULL,
    product_name_lenght INT NULL,
    product_description_lenght INT NULL,
    product_photos_qty INT NULL,
    product_weight_g DECIMAL(10, 2) NULL,
    product_length_cm DECIMAL(10, 2) NULL,
    product_height_cm DECIMAL(10, 2) NULL,
    product_width_cm DECIMAL(10, 2) NULL
);

-- 5. Orders
CREATE TABLE dbo.olist_orders (
    order_id VARCHAR(50) NOT NULL PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    order_status VARCHAR(30) NULL,
    order_purchase_timestamp DATETIME2 NULL,
    order_approved_at DATETIME2 NULL,
    order_delivered_carrier_date DATETIME2 NULL,
    order_delivered_customer_date DATETIME2 NULL,
    order_estimated_delivery_date DATETIME2 NULL
);

-- 6. Order Items
CREATE TABLE dbo.olist_order_items (
    order_id VARCHAR(50) NOT NULL,
    order_item_id INT NOT NULL,
    product_id VARCHAR(50) NOT NULL,
    seller_id VARCHAR(50) NOT NULL,
    shipping_limit_date DATETIME2 NULL,
    price DECIMAL(10, 2) NULL,
    freight_value DECIMAL(10, 2) NULL,
    CONSTRAINT PK_OrderItems PRIMARY KEY (order_id, order_item_id)
);

-- 7. Order Payments
CREATE TABLE dbo.olist_order_payments (
    order_id VARCHAR(50) NOT NULL,
    payment_sequential INT NOT NULL,
    payment_type VARCHAR(30) NULL,
    payment_installments INT NULL,
    payment_value DECIMAL(10, 2) NULL,
    CONSTRAINT PK_OrderPayments PRIMARY KEY (order_id, payment_sequential)
);

-- 8. Order Reviews
CREATE TABLE dbo.olist_order_reviews (
    review_id VARCHAR(50) NOT NULL,
    order_id VARCHAR(50) NOT NULL,
    review_score INT NULL,
    review_comment_title NVARCHAR(255) NULL,
    review_comment_message NVARCHAR(MAX) NULL,
    review_creation_date DATETIME2 NULL,
    review_answer_timestamp DATETIME2 NULL
);

-- 9. Geolocation
CREATE TABLE dbo.olist_geolocation (
    geolocation_zip_code_prefix VARCHAR(10) NULL,
    geolocation_lat DECIMAL(12, 8) NULL,
    geolocation_lng DECIMAL(12, 8) NULL,
    geolocation_city NVARCHAR(100) NULL,
    geolocation_state CHAR(2) NULL
);
GO