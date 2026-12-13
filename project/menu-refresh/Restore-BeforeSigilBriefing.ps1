# Roll back the 2026-12-01 Sigil mission briefing: restores the menu pack, UI DLL, EXE, deployment.json and the
# pre-change ui_main.c / cl_keys.c from the newest before-sigil-briefing-* backup (hashes verified first).
# Saves and wolfconfig.cfg are not touched.
param([string]$Backup)
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $Backup) {
  $Backup = (Get-ChildItem (Join-Path $root 'project\menu-artwork-backups') -Directory -Filter 'before-sigil-briefing-*' | Sort-Object Name | Select-Object -Last 1).FullName
}
& (Join-Path $PSScriptRoot 'Restore-BeforeSigilHud.ps1') -Backup $Backup
