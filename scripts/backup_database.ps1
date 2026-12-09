$ErrorActionPreference = "Stop"

$container = "nexora-ai-postgres-1"
$timestamp = Get-Date -Format "yyyy-MM-dd_HHmmss"
$backupName = "nexora_backup_$timestamp.dump"
$containerPath = "/tmp/$backupName"
$localPath = Join-Path (Get-Location) $backupName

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

docker exec $container rm $containerPath
if ($LASTEXITCODE -ne 0) {
    Write-Warning "Backup succeeded, but temporary container file cleanup failed."
}

Write-Host "Backup created successfully: $localPath"
Get-Item $localPath | Select-Object Name, Length, LastWriteTime
