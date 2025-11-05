-- FreshZone Database Schema
-- PostgreSQL initialization script

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- User Management Tables
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    firebase_uid VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE,
    phone VARCHAR(20) UNIQUE,
    full_name VARCHAR(100),
    profile_image_url TEXT,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),

    -- Zone module specific fields
    bio TEXT,
    community_score INTEGER DEFAULT 0,
    innovation_contributions INTEGER DEFAULT 0,

    -- Admin fields
    role VARCHAR(20) DEFAULT 'customer', -- 'customer', 'admin', 'manager'
    permissions JSONB, -- Admin permissions
    last_login TIMESTAMP WITH TIME ZONE
);

CREATE TABLE user_addresses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    type VARCHAR(20) NOT NULL, -- 'home', 'work', 'other'
    name VARCHAR(100) NOT NULL,
    address_line1 TEXT NOT NULL,
    address_line2 TEXT,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100) NOT NULL,
    postal_code VARCHAR(20) NOT NULL,
    country VARCHAR(100) DEFAULT 'India',
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    is_default BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Product Catalog Tables
CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    parent_id UUID REFERENCES categories(id),
    image_url TEXT,
    sort_order INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    category_id UUID REFERENCES categories(id),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(255) UNIQUE NOT NULL,
    description TEXT,
    brand VARCHAR(100),
    sku VARCHAR(100) UNIQUE,
    barcode VARCHAR(50),
    weight DECIMAL(8, 2), -- in grams
    dimensions JSONB, -- {length, width, height} in cm

    -- Pricing
    regular_price DECIMAL(10, 2) NOT NULL,
    sale_price DECIMAL(10, 2),
    cost_price DECIMAL(10, 2),

    -- Inventory
    stock_quantity INTEGER DEFAULT 0,
    reorder_level INTEGER DEFAULT 10,
    is_track_inventory BOOLEAN DEFAULT true,

    -- Media
    image_urls TEXT[], -- Array of image URLs
    video_url TEXT,

    -- Status
    is_active BOOLEAN DEFAULT true,
    is_featured BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE product_attributes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    attribute_name VARCHAR(100) NOT NULL,
    attribute_value TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Discount and Offer Tables
CREATE TABLE discounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    type VARCHAR(50) NOT NULL, -- 'percentage', 'fixed_amount', 'buy_x_get_y'
    value DECIMAL(10, 2) NOT NULL, -- Discount value (percentage or amount)
    min_order_amount DECIMAL(10, 2), -- Minimum order amount to apply discount
    max_discount_amount DECIMAL(10, 2), -- Maximum discount amount (for percentage discounts)
    applicable_to VARCHAR(50) DEFAULT 'all', -- 'all', 'category', 'product', 'user'
    applicable_ids UUID[], -- Array of category/product/user IDs
    usage_limit INTEGER, -- Total usage limit
    usage_count INTEGER DEFAULT 0, -- Current usage count
    user_limit INTEGER, -- Usage limit per user
    is_active BOOLEAN DEFAULT true,
    is_public BOOLEAN DEFAULT true, -- Show to customers
    start_date TIMESTAMP WITH TIME ZONE,
    end_date TIMESTAMP WITH TIME ZONE,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE flash_sales (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    product_id UUID REFERENCES products(id),
    category_id UUID REFERENCES categories(id),
    original_price DECIMAL(10, 2) NOT NULL,
    sale_price DECIMAL(10, 2) NOT NULL,
    discount_percentage DECIMAL(5, 2) GENERATED ALWAYS AS (
        ((original_price - sale_price) / original_price) * 100
    ) STORED,
    stock_limit INTEGER,
    stock_sold INTEGER DEFAULT 0,
    start_time TIMESTAMP WITH TIME ZONE NOT NULL,
    end_time TIMESTAMP WITH TIME ZONE NOT NULL,
    is_active BOOLEAN DEFAULT true,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE product_discounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    discount_id UUID REFERENCES discounts(id) ON DELETE CASCADE,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(product_id, discount_id)
);

CREATE TABLE bulk_pricing (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id) ON DELETE CASCADE,
    min_quantity INTEGER NOT NULL,
    max_quantity INTEGER,
    discount_type VARCHAR(20) NOT NULL, -- 'percentage', 'fixed_amount'
    discount_value DECIMAL(10, 2) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Inventory Management Tables
CREATE TABLE inventory_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id),
    operation VARCHAR(20) NOT NULL, -- 'stock_in', 'stock_out', 'adjustment', 'sale'
    quantity INTEGER NOT NULL, -- Positive for stock in, negative for stock out
    previous_stock INTEGER,
    new_stock INTEGER,
    reason TEXT,
    reference_type VARCHAR(50), -- 'order', 'adjustment', 'return', 'purchase'
    reference_id UUID,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE stock_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id UUID REFERENCES products(id),
    alert_type VARCHAR(20) NOT NULL, -- 'low_stock', 'out_of_stock', 'overstock'
    threshold_value INTEGER, -- Reorder level or other threshold
    current_stock INTEGER,
    is_resolved BOOLEAN DEFAULT false,
    resolved_at TIMESTAMP WITH TIME ZONE,
    resolved_by UUID REFERENCES users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Admin Activity Logs
CREATE TABLE admin_activity_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    admin_user_id UUID REFERENCES users(id),
    action VARCHAR(50) NOT NULL, -- 'create_product', 'update_price', 'update_stock', 'create_discount'
    entity_type VARCHAR(50) NOT NULL, -- 'product', 'category', 'discount', 'order'
    entity_id UUID,
    old_values JSONB,
    new_values JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Order Management Tables
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_number VARCHAR(50) UNIQUE NOT NULL,
    user_id UUID REFERENCES users(id),

    -- Delivery Information
    delivery_address_id UUID REFERENCES user_addresses(id),
    delivery_slot_start TIMESTAMP WITH TIME ZONE,
    delivery_slot_end TIMESTAMP WITH TIME ZONE,
    delivery_instructions TEXT,

    -- Order Status
    status VARCHAR(20) NOT NULL DEFAULT 'placed', -- placed, confirmed, packed, out_for_delivery, delivered, cancelled
    payment_status VARCHAR(20) NOT NULL DEFAULT 'pending', -- pending, paid, failed, refunded

    -- Financials
    subtotal DECIMAL(10, 2) NOT NULL,
    delivery_fee DECIMAL(10, 2) NOT NULL DEFAULT 0,
    tax_amount DECIMAL(10, 2) NOT NULL DEFAULT 0,
    discount_amount DECIMAL(10, 2) NOT NULL DEFAULT 0,
    tip_amount DECIMAL(10, 2) NOT NULL DEFAULT 0,
    total_amount DECIMAL(10, 2) NOT NULL,

    -- Timestamps
    placed_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    confirmed_at TIMESTAMP WITH TIME ZONE,
    packed_at TIMESTAMP WITH TIME ZONE,
    out_for_delivery_at TIMESTAMP WITH TIME ZONE,
    delivered_at TIMESTAMP WITH TIME ZONE,
    cancelled_at TIMESTAMP WITH TIME ZONE,

    -- Notes
    cancellation_reason TEXT,
    internal_notes TEXT
);

CREATE TABLE order_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    product_id UUID REFERENCES products(id),
    quantity INTEGER NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    total_price DECIMAL(10, 2) NOT NULL,
    product_snapshot JSONB, -- Product data snapshot at time of order
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Payment & Transactions Tables
CREATE TABLE transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id),
    transaction_id VARCHAR(100) UNIQUE NOT NULL, -- Razorpay transaction ID
    payment_method VARCHAR(50) NOT NULL, -- upi, card, wallet, net_banking
    payment_provider VARCHAR(50) NOT NULL DEFAULT 'razorpay',
    amount DECIMAL(10, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'INR',
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- pending, success, failed, refunded
    gateway_response JSONB, -- Raw response from payment gateway
    refund_amount DECIMAL(10, 2) DEFAULT 0,
    refund_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Delivery Management Tables
CREATE TABLE delivery_partners (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    partner_code VARCHAR(50) UNIQUE NOT NULL,
    vehicle_type VARCHAR(50), -- bike, car, bicycle
    vehicle_number VARCHAR(20),
    is_available BOOLEAN DEFAULT true,
    current_latitude DECIMAL(10, 8),
    current_longitude DECIMAL(11, 8),
    last_location_update TIMESTAMP WITH TIME ZONE,
    rating DECIMAL(3, 2) DEFAULT 0.0,
    total_deliveries INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE delivery_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id),
    delivery_partner_id UUID REFERENCES delivery_partners(id),
    assigned_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    picked_up_at TIMESTAMP WITH TIME ZONE,
    delivered_at TIMESTAMP WITH TIME ZONE,
    notes TEXT
);

-- Zone Module Tables
CREATE TABLE features (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    category VARCHAR(100), -- 'fresh', 'zone', 'infrastructure'
    status VARCHAR(20) DEFAULT 'planned', -- planned, in_progress, beta, launched
    priority INTEGER DEFAULT 0,
    expected_completion DATE,
    mockup_urls TEXT[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE feature_votes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    feature_id UUID REFERENCES features(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    vote_type VARCHAR(10) NOT NULL, -- 'up', 'down'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(feature_id, user_id)
);

CREATE TABLE feedback_submissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    type VARCHAR(50) NOT NULL, -- 'bug_report', 'feature_request', 'general_feedback'
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    category VARCHAR(100),
    status VARCHAR(20) DEFAULT 'new', -- new, reviewed, in_progress, resolved, closed
    admin_response TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE beta_features (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    feature_id UUID REFERENCES features(id),
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    is_active BOOLEAN DEFAULT true,
    max_testers INTEGER,
    current_testers INTEGER DEFAULT 0,
    start_date TIMESTAMP WITH TIME ZONE,
    end_date TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE beta_testers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    beta_feature_id UUID REFERENCES beta_features(id) ON DELETE CASCADE,
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    joined_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    feedback_submitted INTEGER DEFAULT 0,
    UNIQUE(beta_feature_id, user_id)
);

-- Community & Charity Tables
CREATE TABLE charitable_campaigns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    organization_name VARCHAR(255) NOT NULL,
    category VARCHAR(100), -- 'community_workers', 'animal_shelter', 'homeless_aid', 'education'
    target_amount DECIMAL(10, 2),
    raised_amount DECIMAL(10, 2) DEFAULT 0,
    start_date DATE,
    end_date DATE,
    is_active BOOLEAN DEFAULT true,
    images TEXT[],
    thank_you_message TEXT,
    impact_report TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE donations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id UUID REFERENCES charitable_campaigns(id),
    user_id UUID REFERENCES users(id),
    amount DECIMAL(10, 2) NOT NULL,
    transaction_id UUID REFERENCES transactions(id),
    is_anonymous BOOLEAN DEFAULT false,
    message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Wallet Management Tables
CREATE TABLE user_wallets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    current_balance DECIMAL(10, 2) DEFAULT 0.00,
    total_added DECIMAL(10, 2) DEFAULT 0.00,
    total_spent DECIMAL(10, 2) DEFAULT 0.00,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE wallet_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    transaction_type VARCHAR(20) NOT NULL, -- 'top_up', 'order_payment', 'refund', 'withdrawal'
    amount DECIMAL(10, 2) NOT NULL,
    balance_before DECIMAL(10, 2) NOT NULL,
    balance_after DECIMAL(10, 2) NOT NULL,
    reference_id UUID, -- Can reference order_id, transaction_id, etc.
    reference_type VARCHAR(50), -- 'order', 'refund', 'withdrawal', 'top_up'
    description TEXT,
    payment_method VARCHAR(50), -- 'upi', 'card', 'wallet', 'razorpay'
    gateway_transaction_id VARCHAR(100), -- External transaction ID
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- 'pending', 'success', 'failed', 'refunded'
    metadata JSONB, -- Additional transaction metadata
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Platform Fee Structure
CREATE TABLE platform_fee_structure (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    min_amount DECIMAL(10, 2) NOT NULL,
    max_amount DECIMAL(10, 2),
    fee_percentage DECIMAL(5, 2) NOT NULL, -- Percentage fee
    fixed_fee DECIMAL(10, 2) DEFAULT 0.00, -- Fixed fee amount
    fee_type VARCHAR(20) NOT NULL DEFAULT 'percentage', -- 'percentage', 'fixed', 'hybrid'
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE platform_fees (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id UUID REFERENCES orders(id) ON DELETE CASCADE,
    order_amount DECIMAL(10, 2) NOT NULL,
    fee_amount DECIMAL(10, 2) NOT NULL,
    fee_percentage DECIMAL(5, 2),
    fee_structure_id UUID REFERENCES platform_fee_structure(id),
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- 'pending', 'collected', 'refunded'
    collected_at TIMESTAMP WITH TIME ZONE,
    settled_at TIMESTAMP WITH TIME ZONE,
    settled_to_account_id UUID,
    transaction_id UUID REFERENCES transactions(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Account Management Tables
CREATE TABLE bank_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    account_holder_name VARCHAR(255) NOT NULL,
    account_number VARCHAR(50) NOT NULL,
    ifsc_code VARCHAR(11) NOT NULL, -- Indian Financial System Code
    bank_name VARCHAR(255) NOT NULL,
    branch_name VARCHAR(255),
    account_type VARCHAR(50) DEFAULT 'savings', -- 'savings', 'current', 'salary'
    is_default BOOLEAN DEFAULT false,
    is_verified BOOLEAN DEFAULT false,
    verification_status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'verified', 'failed'
    verification_document_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE upi_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    upi_id VARCHAR(255) NOT NULL, -- Virtual Payment Address
    upi_name VARCHAR(255) NOT NULL,
    is_default BOOLEAN DEFAULT false,
    is_verified BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE SETTLEMENT_ACCOUNTS (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    admin_user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    account_type VARCHAR(20) NOT NULL, -- 'bank', 'upi'
    account_holder_name VARCHAR(255) NOT NULL,
    account_number VARCHAR(50), -- Bank account number or UPI ID
    ifsc_code VARCHAR(11), -- For bank accounts
    bank_name VARCHAR(255), -- For bank accounts
    upi_id VARCHAR(255), -- For UPI accounts
    is_active BOOLEAN DEFAULT true,
    is_default BOOLEAN DEFAULT false,
    verification_status VARCHAR(20) DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(admin_user_id, account_number, ifsc_code)
);

CREATE TABLE settlements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    settlement_batch_id VARCHAR(100) UNIQUE NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    platform_fee_amount DECIMAL(10,2) NOT NULL,
    vendor_payout_amount DECIMAL(10,2) NOT NULL,
    admin_payout_amount DECIMAL(10,2) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending', -- 'pending', 'processing', 'completed', 'failed'
    settlement_date TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE settlement_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    settlement_id UUID REFERENCES settlements(id) ON DELETE CASCADE,
    order_id UUID REFERENCES orders(id),
    platform_fee_amount DECIMAL(10, 2) NOT NULL,
    vendor_payout_amount DECIMAL(10, 2) NOT NULL,
    admin_payout_amount DECIMAL(10, 2) NOT NULL,
    settlement_account_id UUID REFERENCES SETTLEMENT_ACCOUNTS(id),
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    utr_number VARCHAR(50), -- UTR for UPI settlements
    transaction_reference VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- System & Analytics Tables
CREATE TABLE user_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    session_token VARCHAR(255) UNIQUE NOT NULL,
    device_info JSONB,
    last_activity TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    table_name VARCHAR(100) NOT NULL,
    record_id UUID NOT NULL,
    operation VARCHAR(20) NOT NULL, -- 'INSERT', 'UPDATE', 'DELETE'
    old_values JSONB,
    new_values JSONB,
    user_id UUID REFERENCES users(id),
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create Indexes for Performance
CREATE INDEX idx_users_firebase_uid ON users(firebase_uid);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_phone ON users(phone);
CREATE INDEX idx_products_category_id ON products(category_id);
CREATE INDEX idx_products_is_active ON products(is_active);
CREATE INDEX idx_products_name ON products USING gin(to_tsvector('english', name));
CREATE INDEX idx_products_brand ON products(brand);
CREATE INDEX idx_orders_user_id ON orders(user_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_created_at ON orders(placed_at);
CREATE INDEX idx_transactions_order_id ON transactions(order_id);
CREATE INDEX idx_transactions_status ON transactions(status);
CREATE INDEX idx_features_status ON features(status);
CREATE INDEX idx_feedback_submissions_user_id ON feedback_submissions(user_id);
CREATE INDEX idx_feedback_submissions_status ON feedback_submissions(status);

-- Admin and Discount Indexes
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_discounts_is_active ON discounts(is_active);
CREATE INDEX idx_discounts_dates ON discounts(start_date, end_date);
CREATE INDEX idx_flash_sales_product_id ON flash_sales(product_id);
CREATE INDEX idx_flash_sales_dates ON flash_sales(start_time, end_time);
CREATE INDEX idx_flash_sales_is_active ON flash_sales(is_active);
CREATE INDEX idx_inventory_logs_product_id ON inventory_logs(product_id);
CREATE INDEX idx_inventory_logs_created_at ON inventory_logs(created_at);
CREATE INDEX idx_stock_alerts_product_id ON stock_alerts(product_id);
CREATE INDEX idx_stock_alerts_is_resolved ON stock_alerts(is_resolved);
CREATE INDEX idx_admin_activity_logs_admin_user_id ON admin_activity_logs(admin_user_id);
CREATE INDEX idx_admin_activity_logs_created_at ON admin_activity_logs(created_at);

-- Wallet and Transaction Indexes
CREATE INDEX idx_user_wallets_user_id ON user_wallets(user_id);
CREATE INDEX idx_wallet_transactions_user_id ON wallet_transactions(user_id);
CREATE INDEX idx_wallet_transactions_status ON wallet_transactions(status);
CREATE INDEX idx_wallet_transactions_created_at ON wallet_transactions(created_at);
CREATE INDEX idx_wallet_transactions_transaction_type ON wallet_transactions(transaction_type);
CREATE INDEX idx_platform_fees_order_id ON platform_fees(order_id);
CREATE INDEX idx_platform_fees_status ON platform_fees(status);
CREATE INDEX idx_platform_fees_created_at ON platform_fees(created_at);
CREATE INDEX idx_platform_fees_collected_at ON platform_fees(collected_at);

-- Account Management Indexes
CREATE INDEX idx_bank_accounts_user_id ON bank_accounts(user_id);
CREATE INDEX idx_bank_accounts_is_default ON bank_accounts(is_default);
CREATE INDEX idx_bank_accounts_is_verified ON bank_accounts(is_verified);
CREATE INDEX idx_upi_accounts_user_id ON upi_accounts(user_id);
CREATE INDEX idx_upi_accounts_is_default ON upi_accounts(is_default);
CREATE INDEX idx_settlement_accounts_admin_user_id ON settlement_accounts(admin_user_id);
CREATE INDEX idx_settlement_accounts_is_active ON settlement_accounts(is_active);
CREATE INDEX idx_settlement_accounts_is_default ON settlement_accounts(is_default);
CREATE INDEX idx_settlements_batch_id ON settlements(settlement_batch_id);
CREATE INDEX idx_settlements_status ON settlements(status);
CREATE INDEX idx_settlements_created_at ON settlements(created_at);
CREATE INDEX idx_settlement_transactions_settlement_id ON settlement_transactions(settlement_id);
CREATE INDEX idx_settlement_transactions_status ON settlement_transactions(status);

-- Insert Sample Data
INSERT INTO categories (name, slug, description, sort_order) VALUES
('Dairy Products', 'dairy', 'Fresh dairy products including milk, cheese, and yogurt', 1),
('Fruits & Vegetables', 'fruits-vegetables', 'Fresh fruits and vegetables', 2),
('Grocery Staples', 'grocery-staples', 'Essential grocery items', 3),
('Household Items', 'household', 'Cleaning and household maintenance items', 4);

INSERT INTO products (category_id, name, slug, description, regular_price, stock_quantity, image_urls) VALUES
((SELECT id FROM categories WHERE slug = 'dairy'), 'Fresh Milk', 'fresh-milk', 'Pure and fresh cow milk', 45.00, 100, ARRAY['https://example.com/milk.jpg']),
((SELECT id FROM categories WHERE slug = 'dairy'), 'Greek Yogurt', 'greek-yogurt', 'Creamy Greek yogurt', 80.00, 50, ARRAY['https://example.com/yogurt.jpg']),
((SELECT id FROM categories WHERE slug = 'fruits-vegetables'), 'Fresh Apples', 'fresh-apples', 'Crisp and sweet red apples', 120.00, 200, ARRAY['https://example.com/apples.jpg']),
((SELECT id FROM categories WHERE slug = 'grocery-staples'), 'Basmati Rice', 'basmati-rice', 'Premium quality basmati rice', 150.00, 150, ARRAY['https://example.com/rice.jpg']);

INSERT INTO features (title, description, category, status, priority) VALUES
('Real-time Order Tracking', 'Track your orders in real-time with GPS location of delivery partner', 'fresh', 'in_progress', 1),
('Smart Recommendations', 'AI-powered product recommendations based on your shopping history', 'fresh', 'planned', 2),
('Community Voting', 'Vote on new features and improvements for FreshZone', 'zone', 'beta', 3);

INSERT INTO charitable_campaigns (title, description, organization_name, category, target_amount) VALUES
('Feed the Hungry', 'Provide meals to homeless and needy people in local communities', 'Community Food Bank', 'community_workers', 100000.00),
('Animal Shelter Support', 'Support local animal shelters with food and medical supplies', 'Paws & Care Shelter', 'animal_shelter', 75000.00);

-- Insert Admin User
INSERT INTO users (firebase_uid, email, full_name, role, permissions, is_active) VALUES
('admin_freshzone_123', 'admin@freshzone.com', 'FreshZone Admin', 'admin',
 '{"products": ["create", "read", "update", "delete"], "categories": ["create", "read", "update", "delete"], "orders": ["read", "update"], "discounts": ["create", "read", "update", "delete"], "users": ["read"], "analytics": ["read"]}',
 true);

-- Insert Sample Discounts
INSERT INTO discounts (name, description, type, value, min_order_amount, is_active, is_public, start_date, created_by) VALUES
('Welcome Discount', 'Special discount for new customers', 'percentage', 10.00, 500.00, true, true, NOW(), (SELECT id FROM users WHERE email = 'admin@freshzone.com')),
('Weekend Special', 'Weekend discount on all products', 'fixed_amount', 50.00, 300.00, true, true, NOW(), (SELECT id FROM users WHERE email = 'admin@freshzone.com')),
('Bulk Purchase', 'Discount on bulk orders', 'percentage', 15.00, 1000.00, true, true, NOW(), (SELECT id FROM users WHERE email = 'admin@freshzone.com'));

-- Insert Sample Flash Sale
INSERT INTO flash_sales (name, description, product_id, original_price, sale_price, stock_limit, start_time, end_time, created_by) VALUES
('Mega Sale - Fresh Milk', 'Limited time offer on fresh milk', (SELECT id FROM products WHERE slug = 'fresh-milk'), 45.00, 35.00, 50, NOW(), NOW() + INTERVAL '7 days', (SELECT id FROM users WHERE email = 'admin@freshzone.com'));

-- Insert Bulk Pricing
INSERT INTO bulk_pricing (product_id, min_quantity, max_quantity, discount_type, discount_value) VALUES
((SELECT id FROM products WHERE slug = 'fresh-milk'), 5, 10, 'percentage', 5.00),
((SELECT id FROM products WHERE slug = 'fresh-milk'), 11, NULL, 'percentage', 10.00),
((SELECT id FROM products WHERE slug = 'greek-yogurt'), 3, 5, 'fixed_amount', 10.00);

-- Insert Platform Fee Structure
INSERT INTO platform_fee_structure (min_amount, max_amount, fee_percentage, fixed_fee, fee_type, is_active) VALUES
(0.01, 49.99, 20.00, 0.00, 'percentage', true),
(50.00, 99.99, 15.00, 0.00, 'percentage', true),
(100.00, 499.99, 10.00, 0.00, 'percentage', true),
(500.00, 99999999.99, 0.00, 0.00, 'fixed', true);

-- Create Admin Settlement Account (for receiving platform fees)
INSERT INTO settlement_accounts (admin_user_id, account_type, account_holder_name, account_number, ifsc_code, bank_name, is_active, is_default)
SELECT id, 'bank', 'FreshZone Admin', '9876543210', 'KKBK000000', 'FreshZone Bank', true, true
FROM users WHERE email = 'admin@freshzone.com';