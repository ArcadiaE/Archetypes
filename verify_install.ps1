param([string]$InstallDirectory = "$env:LOCALAPPDATA\Programs\LocalAI-App")

$ErrorActionPreference = 'Stop'
$manifest = Join-Path $InstallDirectory 'files.sha256'
$entries = @(Get-Content -LiteralPath $manifest)
$installed = @(Get-ChildItem -LiteralPath $InstallDirectory -Recurse -File -Force)
if ($installed.Count -ne $entries.Count + 1) {
    throw "Expected $($entries.Count + 1) installed files, found $($installed.Count)"
}

foreach ($entry in $entries) {
    if ($entry -notmatch '^([0-9a-fA-F]{64})  (.+)$') {
        throw 'Invalid file manifest'
    }
    $expected = $Matches[1]
    $file = Join-Path $InstallDirectory $Matches[2]
    if ((Get-FileHash -LiteralPath $file).Hash -ne $expected) {
        throw "Checksum mismatch for $file"
    }
}
Write-Output "Verified $($entries.Count) file hashes in $InstallDirectory"
