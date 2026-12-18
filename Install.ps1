$ErrorActionPreference = 'Stop'
if (Get-Process -Name Revit -ErrorAction SilentlyContinue) { throw 'Save and close Revit before updating.' }
$src = Join-Path $PSScriptRoot 'TROVIAN.extension'
$root = Join-Path $env:APPDATA 'pyRevit'
$extensions = Join-Path $root 'Extensions'
$target = Join-Path $extensions 'TROVIAN.extension'
$work = Join-Path $env:APPDATA ('TROVIAN-Backups\' + [guid]::NewGuid().ToString())
$old = Join-Path $work 'previous'
$stage = Join-Path $work 'staged'
New-Item -ItemType Directory -Force -Path $extensions,$work | Out-Null
Copy-Item -LiteralPath $src -Destination $stage -Recurse
$manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw | ConvertFrom-Json
$files = @(Get-ChildItem -LiteralPath $stage -Recurse -File -Force)
if ($files.Count -ne $manifest.Count) { throw 'Unexpected contents. Extract to a fresh folder.' }
foreach ($entry in $manifest) {
    $item = Join-Path $stage $entry.path
    if ((Get-FileHash -LiteralPath $item -Algorithm SHA256).Hash -ne $entry.sha256) { throw "Checksum mismatch: $item" }
}
if (Test-Path -LiteralPath $target) {
    if ((Get-Item -LiteralPath $target).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Use manual installation for a linked folder.' }
    Move-Item -LiteralPath $target -Destination $old
    Write-Host "Your backup is in $old"
}
try {
    Move-Item -LiteralPath $stage -Destination $target
} catch {
    if ((Test-Path -LiteralPath $old) -and !(Test-Path -LiteralPath $target)) { Move-Item -LiteralPath $old -Destination $target }
    throw
}
Write-Host "Installed TROVIAN 1.0.0-rc.1. Restart Revit. Location: $target"
