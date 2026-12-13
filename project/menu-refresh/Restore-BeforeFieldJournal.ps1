[CmdletBinding(SupportsShouldProcess)]
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot\..\..").Path
$archive = Join-Path $root 'project\menu-artwork-backups'
$backup = Join-Path $archive 'before-field-journal-20261212'
$changes = @(Get-Content -Raw -LiteralPath "$backup\changes.json" | ConvertFrom-Json)
if ($changes.Count -ne 24 -or @($changes.file | Sort-Object -Unique).Count -ne 24) {
    throw 'Unexpected set of files in changes.json'
}

function Test-JournalFileHash($path, $expected) {
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected) {
        throw "File has changed since the snapshot. Check $path before restoring."
    }
}

foreach ($entry in $changes) {
    $name = $entry.file
    if ($name -notmatch '^(iortcw-master\\SP\\code\\(ui|client|cgame)\\\w+\.[ch]|project\\menu-refresh\\(Build-ReaderMenus\.py|deployment\.json|source\\ui\\\w+\.menu)|(game-sp\\(main\\)?|project\\menu-refresh\\)(ioWolfSP\.x64\.exe|(cgame|ui)_sp_x64\.dll|sp_z_menu_refresh\.pk3))$') {
        throw "Unexpected rollback path $name"
    }
    Test-JournalFileHash (Join-Path $backup $name) $entry.before
    Test-JournalFileHash (Join-Path $root $name) $entry.after
}
Write-Output 'Verified 24 current files and 24 matching backups. Profile and saves excluded.'
if ($CheckOnly) { return }
if (Get-Process -Name ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW first.' }
if (-not $PSCmdlet.ShouldProcess($root, 'Restore source, release and game files to the pre-journal snapshot')) { return }

$outgoing = Join-Path $archive ("field-journal-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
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
    Copy-Item -LiteralPath (Join-Path $backup $entry.file) -Destination $dest
    Test-JournalFileHash $dest $entry.before
}
Write-Output 'Restored the preceding source, release and installed files. Rebuild before using intermediate build outputs.'
