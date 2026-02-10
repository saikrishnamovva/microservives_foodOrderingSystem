#!/usr/bin/env bash
set -euo pipefail

# Create the DBs. This runs only on first init of the postgres volume.
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "postgres" <<'EOSQL'
CREATE DATABASE gateway_db;
CREATE DATABASE users_db;
CREATE DATABASE menu_db;
CREATE DATABASE orders_db;
CREATE DATABASE payments_db;
CREATE DATABASE notifications_db;
EOSQL
