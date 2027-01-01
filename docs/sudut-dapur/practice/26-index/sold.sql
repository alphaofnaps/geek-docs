\set id random(1, 5000)
SELECT sum(quantity)::int AS sold
FROM order_items WHERE product_id = :id;
