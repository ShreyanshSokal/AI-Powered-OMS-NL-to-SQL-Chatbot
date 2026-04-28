#!/bin/sh
set -eu

: "${OMS_READONLY_PASSWORD:?Set OMS_READONLY_PASSWORD before initializing the OMS database.}"

role_exists="$(psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -tAc "SELECT 1 FROM pg_roles WHERE rolname = 'oms_readonly'")"

if [ "$role_exists" != "1" ]; then
    psql \
        -v ON_ERROR_STOP=1 \
        -v readonly_password="$OMS_READONLY_PASSWORD" \
        --username "$POSTGRES_USER" \
        --dbname "$POSTGRES_DB" \
        -c "CREATE ROLE oms_readonly LOGIN PASSWORD :'readonly_password';"
fi

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<SQL

GRANT CONNECT ON DATABASE oms_read_replica TO oms_readonly;
GRANT USAGE ON SCHEMA public TO oms_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO oms_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO oms_readonly;

ALTER ROLE oms_readonly SET default_transaction_read_only = on;
ALTER ROLE oms_readonly SET statement_timeout = '5s';
SQL
