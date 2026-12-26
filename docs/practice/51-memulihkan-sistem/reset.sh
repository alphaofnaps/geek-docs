#!/bin/sh
# Memulai atau mengulang Praktik. Yang dihapus hanya database latihan ini
# dan folder backups/ di sini. File lain tidak disentuh.
set -eu
cd "$(dirname "$0")"

docker compose down -v
rm -rf backups
mkdir -p backups/online backups/disk-b
docker compose up -d --wait

sql() { docker compose exec -T check psql -q -U postgres "$@"; }
dump() { docker compose exec -T check pg_dump -U postgres -Fc toko; }

echo "Menyiapkan data. Biasanya kurang dari dua menit."
sql -d toko < sample-data.sql

# Daftar milik penyedia pembayaran, dua bulan terakhir.
sql -d toko -c "COPY (
  SELECT provider_ref, amount, created_at FROM payments
  WHERE status = 'paid' AND provider_ref IS NOT NULL
    AND created_at >= timestamptz '2030-10-01 00:00+07'
    AND created_at <  timestamptz '2030-12-01 00:00+07'
  ORDER BY created_at) TO STDOUT CSV HEADER" \
  > backups/provider-payments.csv

# 1. Terbaru: bagian awal filenya hilang, jadi tidak bisa dibuka.
dump > backups/whole.dump
tail -c +4097 backups/whole.dump \
  > backups/online/toko-20301130T190000Z.dump
rm backups/whole.dump

sql -d postgres -c 'CREATE DATABASE thursday TEMPLATE toko'

# 2. Tengah: bisa dibuka, tetapi pesanan lamanya dibuang.
sql -d toko -v at='2030-11-29 19:00+00' < rewind.sql
sql -d toko -c "SET session_replication_role = replica;
  CREATE TEMP TABLE gone AS SELECT id FROM orders
    WHERE created_at < timestamptz '2030-11-01 00:00+07';
  DELETE FROM payments WHERE order_id IN (SELECT id FROM gone);
  DELETE FROM order_items WHERE order_id IN (SELECT id FROM gone);
  DELETE FROM orders WHERE id IN (SELECT id FROM gone);"
dump > backups/online/toko-20301129T190000Z.dump

# 3. Tertua: utuh, dari disk yang tidak tersambung.
sql -d thursday -v at='2030-11-27 19:00+00' < rewind.sql
docker compose exec -T check pg_dump -U postgres -Fc thursday \
  > backups/disk-b/toko-20301127T190000Z.dump
docker compose exec -T check sh -c \
  'cd /backups/disk-b && sha256sum *.dump' \
  > backups/disk-b/SHA256SUMS

# Server pemeriksa dikosongkan lagi.
sql -d postgres -c 'DROP DATABASE thursday' -c 'DROP DATABASE toko'
echo "Siap. Tiga backup ada di folder backups."
