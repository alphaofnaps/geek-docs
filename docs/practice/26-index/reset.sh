#!/bin/sh
# Mengulang Praktik dari awal: database latihan dihapus, lalu data toko
# ramai dimuat lagi, tanpa index tambahan. File lain tidak disentuh.
set -eu
cd "$(dirname "$0")"

docker compose down -v
docker compose up -d --wait
docker compose exec -T db \
  psql -q -U postgres -d toko < data-fiktif.sql
echo "Siap. Database toko berisi data awal."
