-- Memundurkan data latihan ke saat backup dibuat (:at).
-- Hanya dipakai reset.sh untuk menyiapkan backup.
\set ON_ERROR_STOP on
SET client_min_messages = warning;
SET session_replication_role = replica;  -- lewati pemeriksaan foreign key, agar cepat
BEGIN;
CREATE TEMP TABLE gone AS
SELECT id FROM orders
WHERE created_at >= timestamptz :'at' - interval '3 minutes';
DELETE FROM payments WHERE order_id IN (SELECT id FROM gone);
DELETE FROM order_items WHERE order_id IN (SELECT id FROM gone);
DELETE FROM orders WHERE id IN (SELECT id FROM gone);

-- Pesanan yang sekarang sudah dikirim, saat itu mungkin belum.
UPDATE orders SET status =
  CASE WHEN created_at >= timestamptz :'at' - interval '2 days'
       THEN 'paid' ELSE 'shipped' END
WHERE status <> 'cancelled'
  AND created_at >= timestamptz :'at' - interval '7 days';
COMMIT;
