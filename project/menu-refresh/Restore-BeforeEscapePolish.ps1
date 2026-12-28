[CmdletBinding(SupportsShouldProcess)]
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot\..\..").Path
$archive = Join-Path $root 'project\menu-artwork-backups'
$backup = Join-Path $archive 'before-escape-polish'
$changes = @(Get-Content -Raw -LiteralPath "$backup\changes.json" | ConvertFrom-Json)
if ($changes.Count -ne 30 -or @($changes.file | Sort-Object -Unique).Count -ne 30) {
    throw 'Unexpected set of files in changes.json'
}

function Test-JournalFileHash($path, $expected) {
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected) {
        throw "File has changed since the snapshot. Check $path before restoring."
    }
}

foreach ($entry in $changes) {
    $name = $entry.file
    $added = $name -match '^(iortcw-master\\SP\\code\\ui\\sigil_reticle\.h|project\\menu-refresh\\source\\gfx\\sigil\\reader\\(board|route|contact|recon)\.png)$'
    if ($added -ne ($null -eq $entry.before)) { throw "Unexpected rollback type $name" }
    if (-not $added) {
        if ($name -notmatch '^(iortcw-master\\SP\\code\\(ui\\ui_(main|shared)|cgame\\cg_draw)\.c|project\\escape1-art\\((build|qa_views|coverage)\.py|coverage\.json)|project\\menu-refresh\\(Build-ReaderMenus\.py|deployment\.json|source\\ui\\((ingame_)?(controls|options|system)|clipboard|notebook)\.menu|source\\scripts\\zz_sigil_reader\.shader)|(game-sp\\main\\|project\\menu-refresh\\)((cgame|ui)_sp_x64\.dll|sp_z_menu_refresh\.pk3)|game-sp\\main\\sp_z_escape1_art\.pk3)$') {
            throw "Unexpected rollback path $name"
        }
        Test-JournalFileHash (Join-Path $backup $name) $entry.before
    }
    Test-JournalFileHash (Join-Path $root $name) $entry.after
}
Write-Output 'Verified 30 current files, including five additions, and 25 matching backups. Profile and saves excluded.'
if ($CheckOnly) { return }
if (Get-Process -Name ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW first.' }
if (-not $PSCmdlet.ShouldProcess($root, 'Restore source, release and game files to the December 12 snapshot')) { return }

$outgoing = Join-Path $archive ("escape-polish-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $outgoing | Out-Null
foreach ($entry in $changes) {
    $copy = Join-Path $outgoing $entry.file
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $copy) | Out-Null
    Copy-Item -LiteralPath (Join-Path $root $entry.file) -Destination $copy
    Test-JournalFileHash $copy $entry.after
}
Write-Output "Saved the outgoing files in $outgoing"
foreach ($entry in $changes) {
    $dest = Join-Path $root $entry.file
    Test-JournalFileHash $dest $entry.after
    if ($null -eq $entry.before) {
        # This file was introduced by this release. The verified outgoing archive retains it.
        Test-JournalFileHash (Join-Path $outgoing $entry.file) $entry.after
        Remove-Item -LiteralPath $dest
        continue
    }
    Copy-Item -LiteralPath (Join-Path $backup $entry.file) -Destination $dest
    Test-JournalFileHash $dest $entry.before
}
Write-Output 'Restored the preceding source, release and installed files. Rebuild before using intermediate build outputs.'
