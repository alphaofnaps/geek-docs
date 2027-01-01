SET timezone = 'Asia/Jakarta';
SELECT
  (SELECT count(*) FROM orders)      AS orders,
  (SELECT count(*) FROM order_items) AS order_items,
  (SELECT count(*) FROM payments)    AS payments,
  (SELECT date_trunc('minute', max(created_at))
     FROM orders)                    AS last_order;
