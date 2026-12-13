[CmdletBinding(SupportsShouldProcess)]
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot\..\..").Path
$archive = Join-Path $root 'project\menu-artwork-backups'
$backup = Join-Path $archive 'before-escape1-detail-20261212'
$changes = @(Get-Content -Raw -LiteralPath "$backup\changes.json" | ConvertFrom-Json)
if ($changes.Count -ne 15 -or @($changes.file | Sort-Object -Unique).Count -ne 15) {
    throw 'Unexpected set of files in changes.json'
}

function Test-EscapeDetailHash($path, $expected) {
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected) {
        throw "File has changed since the snapshot. Check $path before restoring."
    }
}

foreach ($entry in $changes) {
    $name = $entry.file
    if ($name -notmatch '^(iortcw-master\\SP\\code\\(renderer\\tr_surfacepack\.h|ui\\ui_main\.c)|project\\menu-refresh\\deployment\.json|(game-sp|project\\menu-refresh)\\renderer_sp_(opengl1|rend2)_x64\.dll|(game-sp\\main|project\\menu-refresh)\\ui_sp_x64\.dll|game-sp\\main\\sp_z_escape1_art\.pk3|project\\escape1-art\\(build\.py|coverage\.py|coverage\.json|prompts\.json|qa_views\.py))$') {
        throw "Unexpected rollback path $name"
    }
    Test-EscapeDetailHash (Join-Path $backup $name) $entry.before
    Test-EscapeDetailHash (Join-Path $root $name) $entry.after
}
Write-Output 'Verified 15 current files, 15 matching backups. Profile and saves excluded.'
if ($CheckOnly) { return }
if (Get-Process -Name ioWolfSP.x64,FreezeCheck -ErrorAction SilentlyContinue) { throw 'Close RTCW first.' }
if (-not $PSCmdlet.ShouldProcess($root, 'Restore source, release and game files to the first Escape1 art pass')) { return }

$outgoing = Join-Path $archive ("escape1-detail-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $outgoing | Out-Null
foreach ($entry in $changes) {
    $copy = Join-Path $outgoing $entry.file
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $copy) | Out-Null
    Copy-Item -LiteralPath (Join-Path $root $entry.file) -Destination $copy
    Test-EscapeDetailHash $copy $entry.after
}
Write-Output "Saved the outgoing files in $outgoing"
foreach ($entry in $changes) {
    $dest = Join-Path $root $entry.file
    Test-EscapeDetailHash $dest $entry.after
    Copy-Item -LiteralPath (Join-Path $backup $entry.file) -Destination $dest
    Test-EscapeDetailHash $dest $entry.before
}
Write-Output 'Restored the preceding source, release and installed files. Rebuild before using intermediate build outputs.'
