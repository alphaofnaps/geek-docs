#!/bin/sh
# Mengirim satu kabar, misalnya: ./send.sh paid 6000301
cd "$(dirname "$0")"
COMPOSE_PROGRESS=quiet docker compose run --rm send "$@"
