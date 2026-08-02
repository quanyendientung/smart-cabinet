#!/bin/bash
# Smart Cabinet Database Restore Script

set -e

# Configuration
BACKUP_FILE="$1"
POSTGRES_HOST="${POSTGRES_HOST:-postgres}"
POSTGRES_DB="${POSTGRES_DB:-smartcabinet}"
POSTGRES_USER="${POSTGRES_USER:-postgres}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD}"

if [ -z "$BACKUP_FILE" ]; then
    echo "Usage: $0 <backup_file.sql.gz>"
    echo ""
    echo "Available backups:"
    ls -la /backups/db_backup_*.sql.gz 2>/dev/null || echo "No backups found in /backups"
    exit 1
fi

if [ ! -f "$BACKUP_FILE" ]; then
    echo "[ERROR] Backup file not found: $BACKUP_FILE"
    exit 1
fi

echo "[RESTORE] Starting database restore"
echo "[RESTORE] Database: ${POSTGRES_DB}"
echo "[RESTORE] Host: ${POSTGRES_HOST}"
echo "[RESTORE] File: ${BACKUP_FILE}"

# Stop backend to prevent writes
echo "[RESTORE] Stopping backend service..."
docker-compose stop backend || true

# Export PGPASSWORD
export PGPASSWORD="${POSTGRES_PASSWORD}"

# Drop existing connections
echo "[RESTORE] Dropping existing connections..."
psql -h "${POSTGRES_HOST}" -U "${POSTGRES_USER}" -d postgres -c \
    "SELECT pg_terminate_backend(pg_stat_activity.pid) FROM pg_stat_activity WHERE pg_stat_activity.datname = '${POSTGRES_DB}' AND pid <> pg_backend_pid();"

# Drop and recreate database
echo "[RESTORE] Recreating database..."
psql -h "${POSTGRES_HOST}" -U "${POSTGRES_USER}" -d postgres -c "DROP DATABASE IF EXISTS ${POSTGRES_DB};"
psql -h "${POSTGRES_HOST}" -U "${POSTGRES_USER}" -d postgres -c "CREATE DATABASE ${POSTGRES_DB};"

# Restore backup
echo "[RESTORE] Restoring data..."
gunzip -c "$BACKUP_FILE" | psql -h "${POSTGRES_HOST}" -U "${POSTGRES_USER}" -d "${POSTGRES_DB}"

# Verify restore
echo "[RESTORE] Verifying restore..."
TABLE_COUNT=$(psql -h "${POSTGRES_HOST}" -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';" | tr -d ' ')
echo "[RESTORE] Tables restored: ${TABLE_COUNT}"

# Restart backend
echo "[RESTORE] Starting backend service..."
docker-compose start backend

echo "[RESTORE] Database restore completed successfully!"
