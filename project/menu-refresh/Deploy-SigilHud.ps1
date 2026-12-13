# Deploy the 2026-12-01 Sigil HUD (direction A "instrument rail"): the in-game HUD drawn by cgame
# (code/cgame/cg_sigilhud.c) plus its artwork in sp_z_menu_refresh.pk3 (gfx/hud/sigil, scripts/zz_sigil_hud.shader).
# Installs exactly the pack and cgame DLL that were tested in project/test-runtime/video-settings, after
# backing up every file it replaces (SHA256 manifest). Rollback: Restore-BeforeSigilHud.ps1.
# Does not touch saves, wolfconfig.cfg, the EXE, renderers, UI/qagame DLLs or retail packs.
# In game: cg_hudStyle 1 = Sigil HUD (default), cg_hudStyle 0 = retail HUD, switchable live from the console.
# -Update: a later revision over an installed Sigil HUD. Backs up only the deployed pack, cgame and deployment.json,
# so restoring that backup returns to the previous HUD revision (restore the first before-sigil-hud-* backup for retail).
param([switch]$Update)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$runtime = Join-Path $root 'game-sp'
$tested = Join-Path $root 'project\test-runtime\video-settings\main'
$stagedPack = Join-Path $PSScriptRoot 'sp_z_menu_refresh.sigil-hud.pk3'
$builtCgame = Join-Path $root 'iortcw-master\SP\build\release-mingw32-x86_64\main\cgame_sp_x64.dll'
if (Get-Process ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW before deploying.' }

function Get-Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }

# Only ship what was tested.
if ((Get-Sha $stagedPack) -ne (Get-Sha (Join-Path $tested 'sp_z_menu_refresh.pk3'))) { throw 'Staged pack differs from the tested pack.' }
if ((Get-Sha $builtCgame) -ne (Get-Sha (Join-Path $tested 'cgame_sp_x64.dll'))) { throw 'Built cgame differs from the tested cgame.' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead($stagedPack)
try {
  $names = @($zip.Entries | ForEach-Object { $_.FullName })
  foreach ($need in 'scripts/zz_sigil_hud.shader','gfx/hud/sigil/healthv.png','gfx/hud/sigil/armorv.png','gfx/hud/sigil/w_mp40.png','fonts/refresh/SourceSans3-Bold.ttf','fonts/refresh/SourceSans3-SemiBold.ttf') {
    if ($names -notcontains $need) { throw "Pack is missing $need" }
  }
} finally { $zip.Dispose() }

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
if ($Update) { $backup = Join-Path $root "project\menu-artwork-backups\before-sigil-hud-update-$stamp" }
else { $backup = Join-Path $root "project\menu-artwork-backups\before-sigil-hud-$stamp" }
$files = @(
  'game-sp/main/sp_z_menu_refresh.pk3', 'game-sp/main/cgame_sp_x64.dll',
  'project/menu-refresh/sp_z_menu_refresh.pk3', 'project/menu-refresh/deployment.json'
)
$manifest = [ordered]@{}
foreach ($rel in $files) {
  $src = Join-Path $root $rel; $dst = Join-Path $backup $rel
  New-Item -ItemType Directory -Force (Split-Path -Parent $dst) | Out-Null
  Copy-Item -LiteralPath $src -Destination $dst
  $manifest[$rel] = Get-Sha $dst
}
# Pre-change cgame sources and Makefile (saved before editing); first install only.
$added = @()
if ($Update) {
  $rel = 'project/menu-refresh/cgame_sp_x64.dll'; $dst = Join-Path $backup $rel
  Copy-Item -LiteralPath (Join-Path $root $rel) -Destination $dst
  $manifest[$rel] = Get-Sha $dst
} else {
$srcBackup = Join-Path $PSScriptRoot 'source-before-sigil-hud-20261201'
foreach ($f in 'cg_newdraw.c','cg_main.c','cg_local.h','cg_weapons.c','cg_info.c','cg_draw.c') {
  $rel = "iortcw-master/SP/code/cgame/$f"; $dst = Join-Path $backup $rel
  New-Item -ItemType Directory -Force (Split-Path -Parent $dst) | Out-Null
  Copy-Item -LiteralPath (Join-Path $srcBackup "cgame\$f") -Destination $dst
  $manifest[$rel] = Get-Sha $dst
}
$rel = 'iortcw-master/SP/Makefile'; $dst = Join-Path $backup $rel
Copy-Item -LiteralPath (Join-Path $srcBackup 'Makefile') -Destination $dst
$manifest[$rel] = Get-Sha $dst
# Files this deploy adds (the restore moves them aside).
$added = @('project/menu-refresh/cgame_sp_x64.dll', 'iortcw-master/SP/code/cgame/cg_sigilhud.c')
}
@{ created = (Get-Date -Format o); files = $manifest; added = $added } | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $backup 'manifest.json') -Encoding utf8

# Install.
Copy-Item -LiteralPath $stagedPack -Destination (Join-Path $PSScriptRoot 'sp_z_menu_refresh.pk3') -Force
Copy-Item -LiteralPath $builtCgame -Destination (Join-Path $PSScriptRoot 'cgame_sp_x64.dll') -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'sp_z_menu_refresh.pk3') -Destination (Join-Path $runtime 'main\sp_z_menu_refresh.pk3') -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'cgame_sp_x64.dll') -Destination (Join-Path $runtime 'main\cgame_sp_x64.dll') -Force
foreach ($f in 'sp_z_menu_refresh.pk3','cgame_sp_x64.dll') {
  if ((Get-Sha (Join-Path $runtime "main\$f")) -ne (Get-Sha (Join-Path $tested $f))) { throw "Installed $f does not match the tested file." }
}

$dep = Get-Content (Join-Path $PSScriptRoot 'deployment.json') -Raw | ConvertFrom-Json
$dep.hashes.'sp_z_menu_refresh.pk3' = Get-Sha (Join-Path $PSScriptRoot 'sp_z_menu_refresh.pk3')
$dep.hashes | Add-Member -NotePropertyName 'cgame_sp_x64.dll' -NotePropertyValue (Get-Sha (Join-Path $PSScriptRoot 'cgame_sp_x64.dll')) -Force
$dep | Add-Member -NotePropertyName sigilHud -NotePropertyValue ([ordered]@{
  deployedAt = (Get-Date -Format o); backup = $backup; cvar = 'cg_hudStyle (1 Sigil, 0 retail)'; notes = 'project/menu-refresh/sigil-hud.md'
}) -Force
$dep | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $PSScriptRoot 'deployment.json') -Encoding utf8
Write-Output "Deployed. Backup: $backup"
