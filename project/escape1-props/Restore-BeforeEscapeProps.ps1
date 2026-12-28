[CmdletBinding(SupportsShouldProcess)]
param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot\..\..").Path
$archive = Join-Path $root 'project\menu-artwork-backups'
$backup = Join-Path $archive 'before-escape-props'
$changes = @(Get-Content -Raw -LiteralPath "$backup\changes.json" | ConvertFrom-Json)
if ($changes.Count -ne 10 -or @($changes.file | Sort-Object -Unique).Count -ne 10) {
    throw 'Unexpected set of files in changes.json'
}

function Test-PropFileHash($path, $expected) {
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $expected) {
        throw "File has changed since the snapshot. Check $path before restoring."
    }
}

foreach ($entry in $changes) {
    $name = $entry.file
    $added = $name -cmatch '^(iortcw-master\\SP\\code\\cgame\\cg_escapeprops\.c|game-sp\\main\\sp_z_escape1_props\.pk3)$'
    if ($added -ne ($null -eq $entry.before)) { throw "Unexpected rollback type $name" }
    if (-not $added) {
        if ($name -cnotmatch '^(iortcw-master\\SP\\(Makefile|code\\cgame\\(cg_local\.h|cg_(main|view)\.c))|project\\escape1-art\\qa_views\.py|project\\menu-refresh\\(deployment\.json|cgame_sp_x64\.dll)|game-sp\\main\\cgame_sp_x64\.dll)$') {
            throw "Unexpected rollback path $name"
        }
        Test-PropFileHash (Join-Path $backup $name) $entry.before
    }
    Test-PropFileHash (Join-Path $root $name) $entry.after
}
Write-Output 'Verified 10 current files, including two additions, and eight matching backups. Profile and saves excluded.'
if ($CheckOnly) { return }
if (Get-Process -Name ioWolfSP.x64 -ErrorAction SilentlyContinue) { throw 'Close RTCW first.' }
if (-not $PSCmdlet.ShouldProcess($root, 'Restore source, release and game files to the pre-props snapshot')) { return }

$outgoing = Join-Path $archive ("escape-props-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $outgoing | Out-Null
foreach ($entry in $changes) {
    $copy = Join-Path $outgoing $entry.file
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $copy) | Out-Null
    Copy-Item -LiteralPath (Join-Path $root $entry.file) -Destination $copy
    Test-PropFileHash $copy $entry.after
}
Write-Output "Saved the outgoing files in $outgoing"
foreach ($entry in $changes) {
    $dest = Join-Path $root $entry.file
    Test-PropFileHash $dest $entry.after
    if ($null -eq $entry.before) {
        # This file was introduced by this release. The verified outgoing archive retains it.
        Test-PropFileHash (Join-Path $outgoing $entry.file) $entry.after
        Remove-Item -LiteralPath $dest
        continue
    }
    Copy-Item -LiteralPath (Join-Path $backup $entry.file) -Destination $dest
    Test-PropFileHash $dest $entry.before
}
Write-Output 'Restored the preceding source, release and installed files. Rebuild before using intermediate build outputs.'
