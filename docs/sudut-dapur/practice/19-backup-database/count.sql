SELECT
  (SELECT count(*) FROM orders)      AS orders,
  (SELECT count(*) FROM order_items) AS order_items,
  (SELECT count(*) FROM payments)    AS payments,
  (SELECT sum(total) FROM orders)    AS total;
