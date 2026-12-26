#!/bin/sh
# Mengulang Praktik dari awal: RabbitMQ latihan dan semua pesannya dihapus,
# lalu tiga penerima dinyalakan lagi. File di folder ini tidak disentuh.
set -eu
cd "$(dirname "$0")"

export COMPOSE_PROGRESS=quiet
docker compose --profile extra down -v
docker compose build warehouse
docker compose up -d --wait
echo "Siap. RabbitMQ kosong, tiga penerima menunggu kabar."
