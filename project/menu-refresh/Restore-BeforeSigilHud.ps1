# Roll back the 2026-12-01 Sigil HUD: restores the menu pack, cgame DLL, deployment.json and the
# pre-change cgame sources/Makefile from the backup made by Deploy-SigilHud.ps1 (after verifying every
# backup hash) and removes the files that deploy added. Saves and wolfconfig.cfg are not touched.
# For a quick in-game fallback without rolling back, set cg_hudStyle 0 in the console instead.
param([string]$Backup)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $Backup) {
  $Backup = (Get-ChildItem (Join-Path $root 'project\menu-artwork-backups') -Directory -Filter 'before-sigil-hud-*' | Sort-Object Name | Select-Object -Last 1).FullName
}
if (Get-Process ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW before rollback.' }
$manifest = Get-Content -LiteralPath (Join-Path $Backup 'manifest.json') -Raw | ConvertFrom-Json
foreach ($e in $manifest.files.PSObject.Properties) {
  if ((Get-FileHash -LiteralPath (Join-Path $Backup $e.Name)).Hash.ToLowerInvariant() -ne $e.Value) { throw "Backup mismatch: $($e.Name)" }
}
foreach ($e in $manifest.files.PSObject.Properties) {
  Copy-Item -LiteralPath (Join-Path $Backup $e.Name) -Destination (Join-Path $root $e.Name) -Force
}
# Files the deploy added are moved into the backup (not deleted), so the HUD source is never lost.
foreach ($rel in @($manifest.added | Where-Object { $_ })) {
  $p = Join-Path $root $rel
  if (Test-Path -LiteralPath $p) {
    $dst = Join-Path $Backup "removed-on-restore\$rel"
    New-Item -ItemType Directory -Force (Split-Path -Parent $dst) | Out-Null
    Move-Item -LiteralPath $p -Destination $dst -Force
  }
}
Write-Output "Restored the pre-Sigil-HUD pack, cgame and sources from $Backup. Rebuild the engine before further source work."
