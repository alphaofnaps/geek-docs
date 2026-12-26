#!/bin/sh
# Mengulang Praktik dari awal: database latihan dan file backup di folder ini
# dihapus, lalu data toko kecil dimuat lagi. File lain tidak disentuh.
set -eu
cd "$(dirname "$0")"

docker compose down -v
rm -f toko.dump
docker compose up -d --wait
docker compose exec -T db \
  psql -q -U postgres -d toko -v small=1 < sample-data.sql
echo "Siap. Database toko berisi data awal."
