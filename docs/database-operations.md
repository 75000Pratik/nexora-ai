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

Restore backups only into a separate temporary database. Never restore over production.

Create the temporary database using the API's working database connection:

    docker exec nexora-ai-api-1 python -c "import os; from sqlalchemy import create_engine, text; e=create_engine(os.environ['DATABASE_URL']); c=e.connect().execution_options(isolation_level='AUTOCOMMIT'); c.execute(text('CREATE DATABASE nexora_restore_test OWNER nexora')); c.close(); e.dispose()"

Copy the backup:

    docker cp .\BACKUP_FILENAME.dump nexora-ai-postgres-1:/tmp/restore_test.dump

Restore using the API's configured database password over TCP:

    $dbPassword = docker exec nexora-ai-api-1 python -c "import os; from sqlalchemy.engine import make_url; print(make_url(os.environ['DATABASE_URL']).password)"
    docker exec -e "PGPASSWORD=$dbPassword" nexora-ai-postgres-1 pg_restore -h postgres -U nexora -d nexora_restore_test --no-owner /tmp/restore_test.dump
    Remove-Variable dbPassword

Verify the migration revision and important table counts using the API's database connection.

Remove the temporary database using the API's database connection:

    docker exec nexora-ai-api-1 python -c "import os; from sqlalchemy import create_engine, text; e=create_engine(os.environ['DATABASE_URL']); c=e.connect().execution_options(isolation_level='AUTOCOMMIT'); c.execute(text('DROP DATABASE nexora_restore_test')); c.close(); e.dispose()"

Confirm the temporary database no longer exists.

Do not use local socket authentication commands unless that authentication method has been verified in the current environment.

## 4. Migration Rollback Testing
1. Create and verify a fresh backup.
2. Restore it into an isolated temporary database.
3. Override DATABASE_URL so Alembic targets only that database.
4. Before running Alembic, verify the active database using `SELECT current_database()` from the same environment. It must return `nexora_restore_test`. Stop if it returns any other database.
5. Run the intended downgrade.
6. Verify schema and data.
7. Upgrade the test database back to head.
8. Verify the migration revision and data.
9. Remove the temporary database.

Never run a downgrade against production as a test.

Downgrading earlier migrations can remove document ownership metadata or drop application tables. Review each downgrade before execution.

## 5. Production Health Checks

Check Docker services:

    docker compose ps

Check API readiness:

    Invoke-RestMethod http://localhost:8000/ready | ConvertTo-Json -Depth 5

Expected checks: database, qdrant, and ollama are all true.

Check production migration revision:

    docker exec nexora-ai-api-1 python -c "import os; from sqlalchemy import create_engine, text; e=create_engine(os.environ['DATABASE_URL']); c=e.connect(); print(c.execute(text('SELECT version_num FROM alembic_version')).scalar()); c.close(); e.dispose()"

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
