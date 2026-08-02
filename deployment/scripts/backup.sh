#!/bin/bash
# Smart Cabinet Database Backup Script

set -e

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/backups}"
POSTGRES_HOST="${POSTGRES_HOST:-postgres}"
POSTGRES_DB="${POSTGRES_DB:-smartcabinet}"
POSTGRES_USER="${POSTGRES_USER:-postgres}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/db_backup_${TIMESTAMP}.sql"
RETENTION_DAYS="${RETENTION_DAYS:-7}"

# Create backup directory
mkdir -p "${BACKUP_DIR}"

echo "[BACKUP] Starting database backup at ${TIMESTAMP}"
echo "[BACKUP] Database: ${POSTGRES_DB}"
echo "[BACKUP] Host: ${POSTGRES_HOST}"

# Export PGPASSWORD
export PGPASSWORD="${POSTGRES_PASSWORD}"

# Perform backup
pg_dump \
    -h "${POSTGRES_HOST}" \
    -U "${POSTGRES_USER}" \
    -d "${POSTGRES_DB}" \
    -F p \
    -b \
    -v \
    -f "${BACKUP_FILE}"

# Compress backup
gzip "${BACKUP_FILE}"
COMPRESSED_FILE="${BACKUP_FILE}.gz"

# Get file size
FILE_SIZE=$(du -h "${COMPRESSED_FILE}" | cut -f1)

echo "[BACKUP] Backup completed: ${COMPRESSED_FILE}"
echo "[BACKUP] Size: ${FILE_SIZE}"

# Upload to remote storage (if configured)
if [ -n "${BACKUP_S3_BUCKET}" ]; then
    echo "[BACKUP] Uploading to S3..."
    aws s3 cp "${COMPRESSED_FILE}" "s3://${BACKUP_S3_BUCKET}/backups/"
fi

# Cleanup old backups
echo "[BACKUP] Cleaning up backups older than ${RETENTION_DAYS} days..."
find "${BACKUP_DIR}" -name "db_backup_*.sql.gz" -mtime +${RETENTION_DAYS} -delete

# List remaining backups
echo "[BACKUP] Current backups:"
ls -lh "${BACKUP_DIR}"/db_backup_*.sql.gz 2>/dev/null || echo "[BACKUP] No backups found"

echo "[BACKUP] Done!"
