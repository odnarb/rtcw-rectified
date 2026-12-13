# Deploy the 2026-12-01 Graphics settings rework (menu pack + UI DLL + both renderers).
# Backs up every replaced file (with SHA256 manifest) first. Rollback: Restore-BeforeVideoSettings.ps1.
# Does not touch saves, wolfconfig.cfg, the EXE, cgame/qagame DLLs or retail packs.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$runtime = Join-Path $root 'game-sp'
$release = Join-Path $root 'iortcw-master\SP\build\release-mingw32-x86_64'
$source = Join-Path $PSScriptRoot 'source'
if (Get-Process ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW before deploying.' }

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backup = Join-Path $root "project\menu-artwork-backups\before-video-settings-$stamp"
$files = @(
  'game-sp/main/sp_z_menu_refresh.pk3', 'game-sp/main/ui_sp_x64.dll',
  'game-sp/renderer_sp_opengl1_x64.dll', 'game-sp/renderer_sp_rend2_x64.dll',
  'project/menu-refresh/sp_z_menu_refresh.pk3', 'project/menu-refresh/ui_sp_x64.dll',
  'project/menu-refresh/renderer_sp_opengl1_x64.dll', 'project/menu-refresh/renderer_sp_rend2_x64.dll',
  'project/menu-refresh/deployment.json'
)
$manifest = [ordered]@{}
foreach ($rel in $files) {
  $src = Join-Path $root $rel; $dst = Join-Path $backup $rel
  New-Item -ItemType Directory -Force (Split-Path -Parent $dst) | Out-Null
  Copy-Item -LiteralPath $src -Destination $dst
  $manifest[$rel] = (Get-FileHash -LiteralPath $dst).Hash.ToLowerInvariant()
}
# Pre-change menu sources, taken from the pack that was live before this deploy.
Add-Type -AssemblyName System.IO.Compression.FileSystem
$live = [IO.Compression.ZipFile]::OpenRead((Join-Path $runtime 'main\sp_z_menu_refresh.pk3'))
try {
  foreach ($m in 'system.menu','ingame_system.menu','vid_restart.menu','in_vid_restart.menu') {
    $entry = $live.Entries | Where-Object { $_.FullName -eq "ui/$m" }
    $rel = "project/menu-refresh/source/ui/$m"; $dst = Join-Path $backup $rel
    New-Item -ItemType Directory -Force (Split-Path -Parent $dst) | Out-Null
    [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $dst)
    $manifest[$rel] = (Get-FileHash -LiteralPath $dst).Hash.ToLowerInvariant()
  }
} finally { $live.Dispose() }
# Pre-change engine/UI source (saved before editing).
$srcBackup = Get-ChildItem (Join-Path $PSScriptRoot 'source-before-video-settings-*') -Directory | Sort-Object Name | Select-Object -Last 1
foreach ($pair in @(@('code\ui\ui_main.c','iortcw-master/SP/code/ui/ui_main.c'), @('code\ui\ui_shared.c','iortcw-master/SP/code/ui/ui_shared.c'),
                    @('code\renderer\tr_init.c','iortcw-master/SP/code/renderer/tr_init.c'), @('code\rend2\tr_init.c','iortcw-master/SP/code/rend2/tr_init.c'))) {
  $dst = Join-Path $backup $pair[1]
  New-Item -ItemType Directory -Force (Split-Path -Parent $dst) | Out-Null
  Copy-Item -LiteralPath (Join-Path $srcBackup.FullName $pair[0]) -Destination $dst
  $manifest[$pair[1]] = (Get-FileHash -LiteralPath $dst).Hash.ToLowerInvariant()
}
@{ created = (Get-Date -Format o); files = $manifest } | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $backup 'manifest.json') -Encoding utf8

# Package and deploy.
$pending = Join-Path $PSScriptRoot ('package-' + [guid]::NewGuid() + '.zip')
[IO.Compression.ZipFile]::CreateFromDirectory($source, $pending)
$zip = [IO.Compression.ZipFile]::OpenRead($pending)
try { if ($zip.Entries.Count -ne @(Get-ChildItem $source -File -Recurse).Count) { throw 'Package count mismatch.' } } finally { $zip.Dispose() }
Move-Item -LiteralPath $pending -Destination (Join-Path $PSScriptRoot 'sp_z_menu_refresh.pk3') -Force
Copy-Item -LiteralPath (Join-Path $release 'main\ui_sp_x64.dll') -Destination $PSScriptRoot -Force
foreach ($f in 'renderer_sp_opengl1_x64.dll','renderer_sp_rend2_x64.dll') { Copy-Item -LiteralPath (Join-Path $release $f) -Destination $PSScriptRoot -Force }
foreach ($f in 'sp_z_menu_refresh.pk3','ui_sp_x64.dll') { Copy-Item -LiteralPath (Join-Path $PSScriptRoot $f) -Destination (Join-Path $runtime "main\$f") -Force }
foreach ($f in 'renderer_sp_opengl1_x64.dll','renderer_sp_rend2_x64.dll') { Copy-Item -LiteralPath (Join-Path $PSScriptRoot $f) -Destination $runtime -Force }

$dep = Get-Content (Join-Path $PSScriptRoot 'deployment.json') -Raw | ConvertFrom-Json
foreach ($f in 'sp_z_menu_refresh.pk3','ui_sp_x64.dll','renderer_sp_opengl1_x64.dll','renderer_sp_rend2_x64.dll') {
  $dep.hashes.$f = (Get-FileHash -LiteralPath (Join-Path $PSScriptRoot $f)).Hash.ToLowerInvariant()
}
$dep | Add-Member -NotePropertyName videoSettings -NotePropertyValue ([ordered]@{
  deployedAt = (Get-Date -Format o); backup = $backup; notes = 'project/menu-refresh/video-settings.md'
}) -Force
$dep | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $PSScriptRoot 'deployment.json') -Encoding utf8
Write-Output "Deployed. Backup: $backup"
