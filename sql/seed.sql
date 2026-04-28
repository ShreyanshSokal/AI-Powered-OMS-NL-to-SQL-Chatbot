INSERT INTO users (email, full_name, segment) VALUES
('ava@example.com', 'Ava Sharma', 'retail'),
('noah@example.com', 'Noah Patel', 'retail'),
('mia@example.com', 'Mia Johnson', 'wholesale'),
('liam@example.com', 'Liam Chen', 'retail')
ON CONFLICT (email) DO NOTHING;

INSERT INTO products (sku, name, category, unit_price) VALUES
('SKU-HEAD-001', 'Noise Canceling Headphones', 'Electronics', 149.00),
('SKU-CAM-002', 'Action Camera', 'Electronics', 219.00),
('SKU-SHOE-003', 'Trail Running Shoes', 'Footwear', 92.00),
('SKU-BAG-004', 'Commuter Backpack', 'Accessories', 68.00),
('SKU-MUG-005', 'Insulated Travel Mug', 'Home', 28.00),
('SKU-LAMP-006', 'Desk Lamp', 'Home', 44.00)
ON CONFLICT (sku) DO NOTHING;

INSERT INTO inventory (product_id, quantity_available, reorder_threshold)
SELECT id, CASE sku
    WHEN 'SKU-HEAD-001' THEN 18
    WHEN 'SKU-CAM-002' THEN 6
    WHEN 'SKU-SHOE-003' THEN 35
    WHEN 'SKU-BAG-004' THEN 12
    WHEN 'SKU-MUG-005' THEN 50
    ELSE 4
END, 10
FROM products
ON CONFLICT (product_id) DO UPDATE SET quantity_available = EXCLUDED.quantity_available;

INSERT INTO orders (order_number, user_id, status, order_date, total_amount)
SELECT 'OMS-1001', u.id, 'delivered', CURRENT_DATE - INTERVAL '10 days', 298.00 FROM users u WHERE u.email = 'ava@example.com'
ON CONFLICT (order_number) DO NOTHING;
INSERT INTO orders (order_number, user_id, status, order_date, total_amount)
SELECT 'OMS-1002', u.id, 'delivered', CURRENT_DATE - INTERVAL '9 days', 219.00 FROM users u WHERE u.email = 'noah@example.com'
ON CONFLICT (order_number) DO NOTHING;
INSERT INTO orders (order_number, user_id, status, order_date, total_amount)
SELECT 'OMS-1003', u.id, 'shipped', CURRENT_DATE - INTERVAL '8 days', 184.00 FROM users u WHERE u.email = 'mia@example.com'
ON CONFLICT (order_number) DO NOTHING;
INSERT INTO orders (order_number, user_id, status, order_date, total_amount)
SELECT 'OMS-1004', u.id, 'delivered', CURRENT_DATE - INTERVAL '6 days', 136.00 FROM users u WHERE u.email = 'liam@example.com'
ON CONFLICT (order_number) DO NOTHING;
INSERT INTO orders (order_number, user_id, status, order_date, total_amount)
SELECT 'OMS-1005', u.id, 'paid', CURRENT_DATE - INTERVAL '4 days', 84.00 FROM users u WHERE u.email = 'ava@example.com'
ON CONFLICT (order_number) DO NOTHING;
INSERT INTO orders (order_number, user_id, status, order_date, total_amount)
SELECT 'OMS-1006', u.id, 'paid', CURRENT_DATE - INTERVAL '2 days', 149.00 FROM users u WHERE u.email = 'noah@example.com'
ON CONFLICT (order_number) DO NOTHING;
INSERT INTO orders (order_number, user_id, status, order_date, total_amount)
SELECT 'OMS-1007', u.id, 'cancelled', CURRENT_DATE - INTERVAL '1 day', 219.00 FROM users u WHERE u.email = 'mia@example.com'
ON CONFLICT (order_number) DO NOTHING;

INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 2, 149.00 FROM orders o, products p WHERE o.order_number = 'OMS-1001' AND p.sku = 'SKU-HEAD-001'
ON CONFLICT DO NOTHING;
INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 1, 219.00 FROM orders o, products p WHERE o.order_number = 'OMS-1002' AND p.sku = 'SKU-CAM-002'
ON CONFLICT DO NOTHING;
INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 2, 92.00 FROM orders o, products p WHERE o.order_number = 'OMS-1003' AND p.sku = 'SKU-SHOE-003'
ON CONFLICT DO NOTHING;
INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 2, 68.00 FROM orders o, products p WHERE o.order_number = 'OMS-1004' AND p.sku = 'SKU-BAG-004'
ON CONFLICT DO NOTHING;
INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 3, 28.00 FROM orders o, products p WHERE o.order_number = 'OMS-1005' AND p.sku = 'SKU-MUG-005'
ON CONFLICT DO NOTHING;
INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 1, 149.00 FROM orders o, products p WHERE o.order_number = 'OMS-1006' AND p.sku = 'SKU-HEAD-001'
ON CONFLICT DO NOTHING;
INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT o.id, p.id, 1, 219.00 FROM orders o, products p WHERE o.order_number = 'OMS-1007' AND p.sku = 'SKU-CAM-002'
ON CONFLICT DO NOTHING;

INSERT INTO payments (order_id, provider, status, amount, paid_at)
SELECT id, 'stripe', CASE WHEN status = 'cancelled' THEN 'refunded' ELSE 'captured' END, total_amount, order_date + INTERVAL '5 minutes'
FROM orders
ON CONFLICT (order_id) DO NOTHING;
