$ErrorActionPreference = "Stop"

$container = "nexora-ai-postgres-1"
$timestamp = Get-Date -Format "yyyy-MM-dd_HHmmss"
$backupName = "nexora_backup_$timestamp.dump"
$containerPath = "/tmp/$backupName"
$localPath = Join-Path (Get-Location) $backupName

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
}
catch {
    if (Test-Path -LiteralPath $localPath) {
        Remove-Item -LiteralPath $localPath -Force
    }
    throw
}
finally {
    docker exec $container rm -f $containerPath
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Could not remove the temporary container backup file."
    }
}

Write-Host "Backup created successfully: $localPath"
Get-Item $localPath | Select-Object Name, Length, LastWriteTime
