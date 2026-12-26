-- Data fiktif Sudut Dapur. Semua orang, alamat, dan pesanan di sini karangan.
-- Toko ramai (bawaan): psql -f data-fiktif.sql
-- Toko kecil:          psql -v kecil=1 -f data-fiktif.sql
-- Skrip menghapus lalu membuat ulang keenam tabel. "Hari ini" di data = 2030-12-01.
\set ON_ERROR_STOP on
\if :{?kecil}
  \set n_products 120
  \set n_customers 2400
  \set n_orders 7000
  \set days 365
  \set per_day 20
\else
  \set n_products 5000
  \set n_customers 80000
  \set n_orders 250000
  \set days 1095
  \set per_day 500
\endif

BEGIN;
SET LOCAL client_min_messages = warning;
SET LOCAL timezone = 'Asia/Jakarta';
SET LOCAL max_parallel_workers_per_gather = 0;  -- agar random() selalu berurutan sama
SELECT setseed(0.42) \g /dev/null

DROP TABLE IF EXISTS payments, order_items, orders, customers, stock, products;

CREATE TABLE products (
  id         integer PRIMARY KEY,
  slug       text NOT NULL UNIQUE,
  name       text NOT NULL,
  category   text NOT NULL,
  price      integer NOT NULL              -- rupiah
);
CREATE TABLE stock (
  product_id integer PRIMARY KEY REFERENCES products,
  quantity   integer NOT NULL
);
CREATE TABLE customers (
  id         integer PRIMARY KEY,
  name       text NOT NULL,
  email      text NOT NULL UNIQUE,
  phone      text NOT NULL,
  address    text NOT NULL,
  created_at timestamptz NOT NULL
);
CREATE TABLE orders (
  id          bigint PRIMARY KEY,
  customer_id integer NOT NULL REFERENCES customers,
  status      text NOT NULL,               -- paid, shipped, completed, cancelled
  discount    integer NOT NULL DEFAULT 0,
  total       integer NOT NULL,
  created_at  timestamptz NOT NULL
);
CREATE TABLE order_items (
  order_id   bigint NOT NULL REFERENCES orders,
  product_id integer NOT NULL REFERENCES products,
  quantity   integer NOT NULL,
  unit_price integer NOT NULL,             -- harga saat dibeli
  PRIMARY KEY (order_id, product_id)
);
CREATE TABLE payments (
  id           bigint PRIMARY KEY,
  order_id     bigint NOT NULL REFERENCES orders,
  method       text NOT NULL,              -- transfer, ewallet, cod
  status       text NOT NULL,              -- paid, failed
  amount       integer NOT NULL,
  provider_ref text,
  created_at   timestamptz NOT NULL
);

INSERT INTO products VALUES
  (1, 'wajan-28-cm',     'Wajan 28 cm',     'Alat masak',   85000),
  (2, 'panci-20-cm',     'Panci 20 cm',     'Alat masak',  120000),
  (3, 'spatula-kayu',    'Spatula kayu',    'Alat masak',   25000),
  (4, 'rak-bumbu',       'Rak bumbu',       'Penyimpanan',  95000),
  (5, 'set-pisau-dapur', 'Set pisau dapur', 'Pisau',       150000);
INSERT INTO products
SELECT i, 'produk-' || lpad(i::text, 5, '0'), 'Produk ' || lpad(i::text, 5, '0'),
       (ARRAY['Alat masak','Penyimpanan','Pisau','Peralatan makan','Kebersihan'])[1 + i % 5],
       15000 + 1000 * floor(235 * random() ^ 3)::int
FROM generate_series(6, :n_products) i;
INSERT INTO stock SELECT id, floor(200 * random())::int FROM products ORDER BY id;

-- Pesanan makin rapat menjelang "hari ini".
CREATE TEMP TABLE o ON COMMIT DROP AS
SELECT row_number() OVER (ORDER BY t, i) AS id, c AS customer_id, n, s, m, t AS created_at
FROM (SELECT i,
             1 + floor(:n_customers * random())::int AS c,
             1 + floor(3 * random())::int AS n,
             random() AS s, random() AS m,
             timestamptz '2030-12-01' - interval '1 day' * :days
               * (1 - (1 - random()) ^ (:n_orders / (:per_day * :days)::float8)) AS t
      FROM generate_series(1, :n_orders) i OFFSET 0) x;

-- Produk ber-id kecil lebih laris. Harga naik 10% setahun terakhir.
CREATE TEMP TABLE l ON COMMIT DROP AS
SELECT x.id AS order_id, x.product_id, min(x.q) AS quantity,
       min(CASE WHEN x.created_at < timestamptz '2030-12-01' - interval '365 days'
                THEN round(p.price * 0.9, -2) ELSE p.price END)::int AS unit_price
FROM (SELECT o.id, o.created_at,
             1 + floor(:n_products * random() ^ 1.5)::int AS product_id,
             CASE WHEN random() < 0.9 THEN 1 ELSE 2 END AS q
      FROM o, generate_series(1, o.n) OFFSET 0) x
JOIN products p ON p.id = x.product_id
GROUP BY 1, 2;

INSERT INTO customers
SELECT i,
       coalesce((ARRAY['Wulan','Hendra','Tika'])[i], 'Pelanggan ' || lpad(i::text, 5, '0')),
       coalesce((ARRAY['wulan','hendra','tika'])[i], 'pelanggan' || lpad(i::text, 5, '0')) || '@example.com',
       '0000-' || lpad((i / 10000)::text, 4, '0') || '-' || lpad((i % 10000)::text, 4, '0'),
       'Jalan Contoh ' || 1 + i % 500 || ', Kota Contoh',
       coalesce(f.t, timestamptz '2030-12-01') - interval '5 minutes'
FROM generate_series(1, :n_customers) i
LEFT JOIN (SELECT customer_id, min(created_at) t FROM o GROUP BY 1) f ON f.customer_id = i
ORDER BY i;

INSERT INTO orders
SELECT o.id, o.customer_id,
       CASE WHEN s < 0.04 THEN 'cancelled'
            WHEN created_at < timestamptz '2030-12-01' - interval '7 days' THEN 'completed'
            WHEN created_at < timestamptz '2030-12-01' - interval '2 days' THEN 'shipped'
            ELSE 'paid' END,
       0, v.total, o.created_at
FROM o JOIN (SELECT order_id, sum(quantity * unit_price) total FROM l GROUP BY 1) v ON v.order_id = o.id
ORDER BY o.id;
INSERT INTO order_items SELECT * FROM l ORDER BY order_id, product_id;
INSERT INTO payments
SELECT r.id, r.id,
       CASE WHEN o.m < 0.5 THEN 'transfer' WHEN o.m < 0.8 THEN 'ewallet' ELSE 'cod' END,
       CASE WHEN r.status = 'cancelled' THEN 'failed' ELSE 'paid' END,
       r.total,
       CASE WHEN o.m < 0.8 THEN 'PAY-' || lpad(r.id::text, 8, '0') END,
       r.created_at + interval '3 minutes'
FROM orders r JOIN o USING (id) ORDER BY r.id;
COMMIT;
VACUUM ANALYZE products, stock, customers, orders, order_items, payments;
