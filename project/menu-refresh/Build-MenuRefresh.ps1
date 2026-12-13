$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$runtime = Join-Path $root 'game-sp'
$assets = Join-Path $root 'project\menu-assets\current\sigil'
$source = Join-Path $PSScriptRoot 'source'
$release = Join-Path $root 'iortcw-master\SP\build\release-mingw32-x86_64'
if (Get-Process ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW before rebuilding.' }
$backup = Join-Path $root ('project\menu-artwork-backups\before-sigil-rebuild-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $backup | Out-Null
foreach ($file in @('sp_z_menu_refresh.pk3','ui_sp_x64.dll')) { Copy-Item -LiteralPath (Join-Path $runtime "main\$file") -Destination $backup }
foreach ($file in @('ioWolfSP.x64.exe','renderer_sp_opengl1_x64.dll','renderer_sp_rend2_x64.dll')) { Copy-Item -LiteralPath (Join-Path $runtime $file) -Destination $backup }
Copy-Item -LiteralPath $source -Destination $backup -Recurse
foreach ($file in @('Build-MenuRefresh.ps1','Restore-PreviousMenu.ps1','deployment.json')) { Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $backup }
foreach ($folder in @('ui','fonts')) { Copy-Item -Path (Join-Path $assets "$folder\*") -Destination (Join-Path $source $folder) -Recurse -Force }
& (Join-Path $root 'project\Build-SinglePlayer.ps1') -LogPath (Join-Path $root 'project\build-logs\sigil-rebuild.log')
if ($LASTEXITCODE -ne 0) { throw 'Build failed.' }
if (Get-Process ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW before deployment.' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$pending = Join-Path $PSScriptRoot ('package-' + [guid]::NewGuid() + '.zip')
[IO.Compression.ZipFile]::CreateFromDirectory($source,$pending)
$zip = [IO.Compression.ZipFile]::OpenRead($pending)
try { if ($zip.Entries.Count -ne @(Get-ChildItem $source -File -Recurse).Count) { throw 'Package count mismatch.' } } finally { $zip.Dispose() }
Move-Item -LiteralPath $pending -Destination (Join-Path $PSScriptRoot 'sp_z_menu_refresh.pk3') -Force
Copy-Item -LiteralPath (Join-Path $release 'main\ui_sp_x64.dll') -Destination $PSScriptRoot -Force
foreach ($file in @('ioWolfSP.x64.exe','renderer_sp_opengl1_x64.dll','renderer_sp_rend2_x64.dll')) { Copy-Item -LiteralPath (Join-Path $release $file) -Destination $PSScriptRoot -Force }
foreach ($file in @('sp_z_menu_refresh.pk3','ui_sp_x64.dll')) { Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination (Join-Path $runtime "main\$file") -Force }
foreach ($file in @('ioWolfSP.x64.exe','renderer_sp_opengl1_x64.dll','renderer_sp_rend2_x64.dll')) { Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $runtime -Force }
$hashes = @{}
foreach ($file in @('sp_z_menu_refresh.pk3','ui_sp_x64.dll','ioWolfSP.x64.exe','renderer_sp_opengl1_x64.dll','renderer_sp_rend2_x64.dll')) { $hashes[$file]=(Get-FileHash -LiteralPath (Join-Path $PSScriptRoot $file)).Hash.ToLowerInvariant() }
@{direction='Sigil Split';rebuiltAt=(Get-Date -Format o);backup=$backup;hashes=$hashes} | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $PSScriptRoot 'deployment.json') -Encoding utf8
Write-Output "Sigil menu deployed; previous files: $backup"
