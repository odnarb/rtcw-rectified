# Roll back the 2026-12-01 Graphics settings rework: restores the menu pack, UI DLL, both renderers,
# menu/engine sources and deployment.json from the backup made by Deploy-VideoSettings.ps1,
# after verifying every backup hash. Saves and wolfconfig.cfg are not touched.
param([string]$Backup)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $Backup) {
  $Backup = (Get-ChildItem (Join-Path $root 'project\menu-artwork-backups') -Directory -Filter 'before-video-settings-*' | Sort-Object Name | Select-Object -Last 1).FullName
}
if (Get-Process ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW before rollback.' }
$manifest = Get-Content -LiteralPath (Join-Path $Backup 'manifest.json') -Raw | ConvertFrom-Json
foreach ($e in $manifest.files.PSObject.Properties) {
  if ((Get-FileHash -LiteralPath (Join-Path $Backup $e.Name)).Hash.ToLowerInvariant() -ne $e.Value) { throw "Backup mismatch: $($e.Name)" }
}
foreach ($e in $manifest.files.PSObject.Properties) {
  Copy-Item -LiteralPath (Join-Path $Backup $e.Name) -Destination (Join-Path $root $e.Name) -Force
}
Write-Output "Restored the pre-video-settings menu, UI, renderers and sources from $Backup. Rebuild the engine before further source work."
