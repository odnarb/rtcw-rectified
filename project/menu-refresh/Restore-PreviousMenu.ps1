$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$backup = Join-Path $root 'project\menu-artwork-backups\before-hud-profile-fix-20261201-132202'
if (Get-Process ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW before rollback.' }
$manifest = Get-Content -LiteralPath (Join-Path $backup 'manifest.json') -Raw | ConvertFrom-Json
foreach ($entry in $manifest.files.PSObject.Properties) {
 $saved = Join-Path $backup $entry.Name
 if ((Get-FileHash -LiteralPath $saved).Hash.ToLowerInvariant() -ne $entry.Value) { throw "Backup mismatch: $($entry.Name)" }
}
foreach ($entry in $manifest.files.PSObject.Properties) {
 if ($entry.Name -eq 'game-sp/profile/main/wolfconfig.cfg') { continue }
 Copy-Item -LiteralPath (Join-Path $backup $entry.Name) -Destination (Join-Path $root $entry.Name) -Force
}
foreach ($file in @('ioWolfSP.x64.exe','renderer_sp_opengl1_x64.dll','renderer_sp_rend2_x64.dll')) { Copy-Item -LiteralPath (Join-Path $backup "game-sp/$file") -Destination (Join-Path $PSScriptRoot $file) -Force }
Copy-Item -LiteralPath (Join-Path $backup 'game-sp/main/ui_sp_x64.dll') -Destination $PSScriptRoot -Force
$marker = Join-Path $root 'game-sp/rtcw-portable-profile.txt'
if (Test-Path -LiteralPath $marker) { Move-Item -LiteralPath $marker -Destination ($marker + '.disabled-' + (Get-Date -Format 'yyyyMMdd-HHmmss')) }
Write-Output 'Restored pre-fix binaries, source and helpers. Saves and current settings preserved; menu speed remains adjustable through ui_mouseSensitivity.'
