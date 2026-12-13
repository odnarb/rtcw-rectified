[CmdletBinding(SupportsShouldProcess)]
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot\..\..").Path
$archive = Join-Path $root 'project\menu-artwork-backups'
$backup = Join-Path $archive 'before-escape1-art-20261212'
$changes = @(Get-Content -Raw -LiteralPath "$backup\changes.json" | ConvertFrom-Json)
if ($changes.Count -ne 13 -or @($changes.file | Sort-Object -Unique).Count -ne 13) {
    throw 'Unexpected set of files in changes.json'
}

function Test-EscapeArtHash($path, $expected) {
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected) {
        throw "File has changed since the snapshot. Check $path before restoring."
    }
}

foreach ($entry in $changes) {
    $name = $entry.file
    if ($name -notmatch '^(iortcw-master\\SP\\code\\(renderer|rend2)\\tr_(bsp\.c|image\.c|local\.h)|project\\menu-refresh\\deployment\.json|(game-sp|project\\menu-refresh)\\renderer_sp_(opengl1|rend2)_x64\.dll|game-sp\\main\\sp_z_escape1_art\.pk3|iortcw-master\\SP\\code\\renderer\\tr_surfacepack\.h)$') {
        throw "Unexpected rollback path $name"
    }
    $isNew = $name -in @('game-sp\main\sp_z_escape1_art.pk3','iortcw-master\SP\code\renderer\tr_surfacepack.h')
    if ($isNew -ne ($null -eq $entry.before)) { throw "Unexpected snapshot entry $name" }
    if (-not $isNew) { Test-EscapeArtHash (Join-Path $backup $name) $entry.before }
    Test-EscapeArtHash (Join-Path $root $name) $entry.after
}
Write-Output 'Verified 13 current files, 11 matching backups and two additions. Profile and saves excluded.'
if ($CheckOnly) { return }
if (Get-Process -Name ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW first.' }
if (-not $PSCmdlet.ShouldProcess($root, 'Restore source, release and game files to the pre-art snapshot')) { return }

$outgoing = Join-Path $archive ("escape1-art-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $outgoing | Out-Null
foreach ($entry in $changes) {
    $copy = Join-Path $outgoing $entry.file
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $copy) | Out-Null
    Copy-Item -LiteralPath (Join-Path $root $entry.file) -Destination $copy
    Test-EscapeArtHash $copy $entry.after
}
Write-Output "Saved the outgoing files in $outgoing"
foreach ($entry in $changes) {
    $dest = Join-Path $root $entry.file
    Test-EscapeArtHash $dest $entry.after
    if ($null -eq $entry.before) {
        # A second checked copy of both new files is already in the outgoing snapshot.
        Move-Item -LiteralPath $dest -Destination (Join-Path $outgoing ("archived-" + (Split-Path -Leaf $dest)))
        continue
    }
    Copy-Item -LiteralPath (Join-Path $backup $entry.file) -Destination $dest
    Test-EscapeArtHash $dest $entry.before
}
Write-Output 'Restored the preceding source, release and installed files. Rebuild before using intermediate build outputs.'
