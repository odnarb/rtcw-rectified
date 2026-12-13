param([Parameter(Mandatory = $true)][string]$DashboardRoot)
$ErrorActionPreference = 'Stop'
$sourceRoot = Join-Path $PSScriptRoot 'current/listening-post/assets'
$referencePath = Join-Path $PSScriptRoot 'current/listening-post/reference/06-The-Listening-Post-Dark.png'
$dashboardPath = (Resolve-Path -LiteralPath $DashboardRoot).Path
if (-not (Test-Path -LiteralPath (Join-Path $dashboardPath 'listening-post.html'))) { throw 'Choose the RTCW review dashboard root containing listening-post.html.' }
$destinationRoot = [IO.Path]::GetFullPath((Join-Path $dashboardPath 'listening-post/assets'))
if (-not $destinationRoot.StartsWith(($dashboardPath + [IO.Path]::DirectorySeparatorChar), [StringComparison]::OrdinalIgnoreCase)) { throw 'Destination escaped dashboard.' }
New-Item -ItemType Directory -Path $destinationRoot -Force | Out-Null
$copied = @()
foreach ($source in Get-ChildItem -LiteralPath $sourceRoot -File) {
    $destination = Join-Path $destinationRoot $source.Name
    Copy-Item -LiteralPath $source.FullName -Destination $destination -Force
    $sourceHash = (Get-FileHash -LiteralPath $source.FullName).Hash
    if ((Get-FileHash -LiteralPath $destination).Hash -ne $sourceHash) { throw "Hash mismatch: $($source.Name)" }
    $copied += $source.Name
}
Copy-Item -LiteralPath $referencePath -Destination (Join-Path $destinationRoot 'selected-concept.png') -Force
if ((Get-FileHash -LiteralPath $referencePath).Hash -ne (Get-FileHash -LiteralPath (Join-Path $destinationRoot 'selected-concept.png')).Hash) { throw 'Reference hash mismatch.' }
Write-Output "Synced $($copied.Count) source assets and selected concept to $destinationRoot"
