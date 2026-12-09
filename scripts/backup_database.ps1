$ErrorActionPreference = "Stop"

$container = "nexora-ai-postgres-1"
$timestamp = Get-Date -Format "yyyy-MM-dd_HHmmss"
$backupName = "nexora_backup_$timestamp.dump"
$containerPath = "/tmp/$backupName"
$verificationPath = "/tmp/verify_$backupName"
$localPath = Join-Path (Get-Location) $backupName
$retentionCount = 7

$containerStatus = docker inspect --format "{{.State.Status}}" $container
if ($LASTEXITCODE -ne 0) {
    throw "Docker or the PostgreSQL container is unavailable."
}
if ($containerStatus -ne "running") {
    throw "PostgreSQL container is not running."
}

try {
    docker exec $container pg_dump -U nexora -d nexora -Fc -f $containerPath
    if ($LASTEXITCODE -ne 0) {
        throw "Database backup failed."
    }

    docker exec $container pg_restore --list $containerPath | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Database backup archive verification failed."
    }

    docker cp "${container}:${containerPath}" $localPath
    if ($LASTEXITCODE -ne 0) {
        throw "Copying the database backup failed."
    }

    docker cp $localPath "${container}:${verificationPath}"
    if ($LASTEXITCODE -ne 0) {
        throw "Copying the backup for local archive verification failed."
    }

    docker exec $container pg_restore --list $verificationPath | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Local backup archive verification failed."
    }

    $containerSizeOutput = docker exec $container stat -c %s $containerPath
    if ($LASTEXITCODE -ne 0) {
        throw "Could not verify the container backup size."
    }

    $containerSize = [int64]$containerSizeOutput
    $localSize = (Get-Item -LiteralPath $localPath).Length

    if ($containerSize -le 0 -or $localSize -le 0) {
        throw "Backup file is empty."
    }

    if ($localSize -ne $containerSize) {
        throw "Copied backup size does not match the original."
    }
}
catch {
    if (Test-Path -LiteralPath $localPath) {
        Remove-Item -LiteralPath $localPath -Force
    }
    throw
}
finally {
    docker exec $container rm -f $containerPath $verificationPath
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Could not remove temporary container backup files."
    }
}

Write-Host "Backup created successfully: $localPath"
Get-Item $localPath | Select-Object Name, Length, LastWriteTime

$oldBackups = @(
    Get-ChildItem -Path (Get-Location) -Filter "nexora_backup_*.dump" -File |
        Sort-Object LastWriteTime -Descending |
        Select-Object -Skip $retentionCount
)

foreach ($oldBackup in $oldBackups) {
    Remove-Item -LiteralPath $oldBackup.FullName -Force
    Write-Host "Removed old backup: $($oldBackup.Name)"
}
