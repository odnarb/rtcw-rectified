[CmdletBinding(SupportsShouldProcess)]
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot\..\..").Path
$archive = Join-Path $root 'project\menu-artwork-backups'
$backup = Join-Path $archive 'before-escape-quality'
$changes = @(Get-Content -Raw -LiteralPath "$backup\changes.json" | ConvertFrom-Json)
if ($changes.Count -ne 38 -or @($changes.file | Sort-Object -Unique).Count -ne 38) {
    throw 'Unexpected set of files in changes.json'
}

function Test-QualityFileHash($path, $expected) {
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected) {
        throw "File has changed since the snapshot. Check $path before restoring."
    }
}

$previous = @(
    '.gitignore'
    'game-sp\main\cgame_sp_x64.dll'
    'game-sp\main\sp_z_escape1_art.pk3'
    'game-sp\main\sp_z_menu_refresh.pk3'
    'game-sp\main\ui_sp_x64.dll'
    'game-sp\renderer_sp_opengl1_x64.dll'
    'game-sp\renderer_sp_rend2_x64.dll'
    'iortcw-master\SP\code\cgame\cg_sigilhud.c'
    'iortcw-master\SP\code\rend2\tr_animation.c'
    'iortcw-master\SP\code\rend2\tr_image.c'
    'iortcw-master\SP\code\rend2\tr_local.h'
    'iortcw-master\SP\code\rend2\tr_mesh.c'
    'iortcw-master\SP\code\renderer\tr_animation.c'
    'iortcw-master\SP\code\renderer\tr_cmesh.c'
    'iortcw-master\SP\code\renderer\tr_image.c'
    'iortcw-master\SP\code\renderer\tr_local.h'
    'iortcw-master\SP\code\renderer\tr_mesh.c'
    'iortcw-master\SP\code\renderer\tr_surfacepack.h'
    'iortcw-master\SP\code\ui\ui_main.c'
    'project\escape1-art\build.py'
    'project\escape1-art\prompts.json'
    'project\escape1-art\qa_views.py'
    'project\menu-refresh\Build-GraphicsPages.py'
    'project\menu-refresh\cgame_sp_x64.dll'
    'project\menu-refresh\deployment.json'
    'project\menu-refresh\renderer_sp_opengl1_x64.dll'
    'project\menu-refresh\renderer_sp_rend2_x64.dll'
    'project\menu-refresh\source\ui\controls.menu'
    'project\menu-refresh\source\ui\ingame_controls.menu'
    'project\menu-refresh\source\ui\ingame_options.menu'
    'project\menu-refresh\source\ui\ingame_system.menu'
    'project\menu-refresh\source\ui\options.menu'
    'project\menu-refresh\source\ui\system.menu'
    'project\menu-refresh\sp_z_menu_refresh.pk3'
    'project\menu-refresh\ui_sp_x64.dll'
)
$additions = @(
    'iortcw-master\SP\code\renderer\tr_materialdetail.h'
    'project\escape1-art\source\art\escape1\microdetail.png'
    'project\escape1-art\source\art\escape1\receiver.png'
)
foreach ($entry in $changes) {
    $name = $entry.file
    $added = $additions -ccontains $name
    if ($added -ne ($null -eq $entry.before)) { throw "Unexpected rollback type $name" }
    if (-not $added) {
        if ($previous -cnotcontains $name) { throw "Unexpected rollback path $name" }
        Test-QualityFileHash (Join-Path $backup $name) $entry.before
    }
    Test-QualityFileHash (Join-Path $root $name) $entry.after
}
Write-Output 'Verified 38 current files, including three additions, and 35 matching backups. Profile and saves excluded.'
if ($CheckOnly) { return }
if (Get-Process -Name ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW first.' }
if (-not $PSCmdlet.ShouldProcess($root, 'Restore source, release and game files to the Escape props release')) { return }

$outgoing = Join-Path $archive ("escape-quality-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $outgoing | Out-Null
foreach ($entry in $changes) {
    $copy = Join-Path $outgoing $entry.file
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $copy) | Out-Null
    Copy-Item -LiteralPath (Join-Path $root $entry.file) -Destination $copy
    Test-QualityFileHash $copy $entry.after
}
Write-Output "Saved the outgoing files in $outgoing"
foreach ($entry in $changes) {
    $dest = Join-Path $root $entry.file
    Test-QualityFileHash $dest $entry.after
    if ($null -eq $entry.before) {
        # This file was introduced by this release. The verified outgoing archive retains it.
        Test-QualityFileHash (Join-Path $outgoing $entry.file) $entry.after
        Remove-Item -LiteralPath $dest
        continue
    }
    Copy-Item -LiteralPath (Join-Path $backup $entry.file) -Destination $dest
    Test-QualityFileHash $dest $entry.before
}
Write-Output 'Restored the preceding source, release and installed files. Rebuild before using intermediate build outputs.'
