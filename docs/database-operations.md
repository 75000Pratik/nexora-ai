# Nexora AI — Database Operations Runbook

## 1. Safety Rules
- Never test migration downgrades against production.
- Always verify a backup before database maintenance.
- Use an isolated temporary database for restore and rollback tests.
- Never run `docker compose down -v`.
- Never expose database passwords or JWT secrets.
- Keep verified backups until a newer backup is verified.

## 2. Create a Backup
From the project root:

    .\scripts\backup_database.ps1

Verify the generated archive:

    pg_restore --list .\nexora_backup_YYYY-MM-DD_HHMMSS.dump

Replace the example filename with the actual backup filename.

## 3. Restore Verification
Restore backups only into a separate temporary database.

Create the database:

    docker exec nexora-ai-postgres-1 psql -U nexora -d postgres -c "CREATE DATABASE nexora_restore_test OWNER nexora;"

Copy and restore the backup:

    docker cp .\BACKUP_FILENAME.dump nexora-ai-postgres-1:/tmp/restore_test.dump
    docker exec nexora-ai-postgres-1 pg_restore -U nexora -d nexora_restore_test --no-owner /tmp/restore_test.dump

Verify the migration revision and important table counts before considering the restore successful.

Remove only the temporary database after testing:

    docker exec nexora-ai-postgres-1 dropdb -U nexora nexora_restore_test

## 4. Migration Rollback Testing
1. Create and verify a fresh backup.
2. Restore it into an isolated temporary database.
3. Override DATABASE_URL so Alembic targets only that database.
4. Run the intended downgrade.
5. Verify schema and data.
6. Upgrade the test database back to head.
7. Verify the migration revision and data.
8. Remove the temporary database.

Never run a downgrade against production as a test.

Downgrading earlier migrations can remove document ownership metadata or drop application tables. Review each downgrade before execution.

## 5. Production Health Checks

Check Docker services:

    docker compose ps

Check API readiness:

    Invoke-RestMethod http://localhost:8000/ready | ConvertTo-Json -Depth 5

Expected checks: database, qdrant, and ollama are all true.

Check production migration revision:

    docker exec nexora-ai-postgres-1 psql -U nexora -d nexora -c "SELECT version_num FROM alembic_version;"

## 6. Verified Rollback Test — December 4, 2026

The latest migration, 651b4f5407cc, was tested using an isolated restored database.

- Backup restore succeeded.
- Downgrade to a2d2719912e3 succeeded.
- Three archived records were restored to documents.
- Upgrade back to 651b4f5407cc succeeded.
- All three records were archived again.
- Temporary test database was removed.
- Production remained at 651b4f5407cc.

This validates the latest migration only, not earlier migration downgrades.
