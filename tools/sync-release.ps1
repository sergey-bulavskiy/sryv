# Install the latest published Windows build without requiring Godot.
$ErrorActionPreference = 'Stop'
$repo = 'sergey-bulavskiy/sryv'
$root = Join-Path (Split-Path -Parent $PSScriptRoot) 'builds'
[void][IO.Directory]::CreateDirectory($root)
[IO.File]::WriteAllText("$root\.gdignore", '')
$metadata = gh release view --repo $repo --json tagName,assets
if ($LASTEXITCODE) { throw 'Cannot read the latest GitHub release.' }
$release = $metadata | ConvertFrom-Json
if ($release.tagName -notmatch '^v(\d+\.\d+(?:\.\d+)?)$') { throw 'Unexpected release tag.' }
$version = $Matches[1]
$zip = "Sryv-$version-Windows-x64.zip"
$latest = "$root\latest"
$folder = "$root\$version"

function Test-ReleaseHash([string]$Path, [string]$Name) {
    $asset = @($release.assets | Where-Object name -eq $Name)
    if ($asset.Count -ne 1 -or $asset[0].digest -notmatch '^sha256:[a-f0-9]{64}$') {
        throw "Missing SHA256 for $Name"
    }
    return (Test-Path -LiteralPath $Path -PathType Leaf) -and
        ("sha256:" + (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -eq $asset[0].digest)
}

$id = [guid]::NewGuid().ToString('N')
$temp = "$root\.sync-$id"
[void](New-Item -ItemType Directory -Path $temp)
try {
    if (!(Test-Path -LiteralPath "$root\$zip")) {
        gh release download $release.tagName --repo $repo --pattern $zip --dir $temp
        if ($LASTEXITCODE -or !(Test-ReleaseHash "$temp\$zip" $zip)) { throw 'Download or checksum failed.' }
        Move-Item -LiteralPath "$temp\$zip" -Destination "$root\$zip"
    }
    if (!(Test-ReleaseHash "$root\$zip" $zip)) { throw "Conflicting archive: $zip" }
    Expand-Archive -LiteralPath "$root\$zip" -DestinationPath "$temp\game"
    if (!(Test-ReleaseHash "$temp\game\Sryv.exe" 'Sryv.exe')) { throw 'EXE checksum failed.' }
    if ([version]$version -ge [version]'0.7' -and !(Test-Path -LiteralPath "$temp\game\handling.cfg" -PathType Leaf)) {
        throw 'Missing handling.cfg in release archive.'
    }
    if (!(Test-Path -LiteralPath $folder)) {
        Copy-Item -LiteralPath "$temp\game" -Destination $folder -Recurse
    }
    if (!(Test-ReleaseHash "$folder\Sryv.exe" 'Sryv.exe')) { throw "Conflicting build: $folder" }
    if (!(Test-ReleaseHash "$latest\Sryv.exe" 'Sryv.exe')) {
        $backup = "$root\previous-$id"
        if (Test-Path -LiteralPath $latest) {
            Rename-Item -LiteralPath $latest -NewName "previous-$id"
        }
        try {
            if (Test-Path -LiteralPath "$backup\handling.cfg" -PathType Leaf) {
                Copy-Item -LiteralPath "$backup\handling.cfg" -Destination "$temp\game" -Force
            }
            Move-Item -LiteralPath "$temp\game" -Destination $latest
        } catch {
            if ((Test-Path -LiteralPath $backup) -and !(Test-Path -LiteralPath $latest)) {
                Rename-Item -LiteralPath $backup -NewName latest
            }
            throw
        }
    }
    if (!(Test-Path -LiteralPath "$latest\handling.cfg") -and (Test-Path -LiteralPath "$temp\game\handling.cfg" -PathType Leaf)) {
        Copy-Item -LiteralPath "$temp\game\handling.cfg" -Destination $latest
    }
    Write-Output "Alpine $version ready: $latest\Sryv.exe"
} finally {
    if ((Resolve-Path -LiteralPath $temp).Path -eq "$root\.sync-$id") {
        Remove-Item -LiteralPath $temp -Recurse -Force
    }
}
