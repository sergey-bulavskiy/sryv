[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidatePattern('^\d+(\.\d+){1,3}$')][string]$Version,
    [Parameter(Mandatory)][string]$Godot,
    [ValidateRange(1,3600)][int]$TimeoutSeconds = 180,
    [switch]$TestsOnly
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$Godot = (Get-Command -Name $Godot -CommandType Application).Source
$id = [guid]::NewGuid().ToString('N')
$temp = Join-Path ([IO.Path]::GetTempPath()) "Sryv-$id"
$stage = Join-Path $temp 'stage'
$smoke = Join-Path $temp 'smoke'
$unpacked = Join-Path $temp 'unpacked'

# Read both pipes concurrently. A hung assertion must fail the build.
function Invoke-CheckedGodot {
    param([string]$Directory, [string]$Arguments, [string]$Expected, [string]$Executable = $Godot)
    Write-Host "$Executable $Arguments"
    $process = New-Object System.Diagnostics.Process
    $process.StartInfo.FileName = $Executable
    $process.StartInfo.WorkingDirectory = $Directory
    $process.StartInfo.Arguments = $Arguments
    $process.StartInfo.UseShellExecute = $false
    $process.StartInfo.CreateNoWindow = $true
    $process.StartInfo.RedirectStandardOutput = $true
    $process.StartInfo.RedirectStandardError = $true
    try {
        [void]$process.Start()
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        if (!$process.WaitForExit($TimeoutSeconds * 1000)) {
            $process.Kill()
            $process.WaitForExit()
            throw "Timeout after $TimeoutSeconds seconds ($Arguments)"
        }
        $log = $stdout.Result + [Environment]::NewLine + $stderr.Result
        Write-Host $log
        if ($process.ExitCode -ne 0 -or $log -match 'ERROR:|Parse Error|Assertion failed' -or
            ($Expected -and $log -notmatch $Expected)) {
            throw "Godot check failed ($Arguments), exit code $($process.ExitCode), expected '$Expected'"
        }
    } finally {
        $process.Dispose()
    }
}

if ($temp.StartsWith("$root\", [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Set TEMP to a directory outside the project.'
}
Invoke-CheckedGodot $root '--version' '(?m)^4\.8\.stable\.official\.'
if ($env:GITHUB_ACTIONS -eq 'true') {
    python "$PSScriptRoot\snow_shader.py" --check
    if ($LASTEXITCODE -ne 0) { throw 'Terrain shader verification failed.' }
}
$builds = Join-Path $root 'builds'
[void][IO.Directory]::CreateDirectory($builds)
[IO.File]::WriteAllText("$builds\.gdignore", '')
[void](New-Item -ItemType Directory -Path $temp)
try {
    [void](New-Item -ItemType Directory -Path $stage,$smoke)
    Invoke-CheckedGodot $root '--headless --editor --quit'
    Invoke-CheckedGodot $root '--headless -s test.gd'
    Invoke-CheckedGodot $root '--headless -s flow_test.gd' '(?m)^FLOW PASS'
    Invoke-CheckedGodot $root '--headless -s camera_test.gd' '(?m)^CAMERA PASS'

    Get-ChildItem -LiteralPath $root -Force | Where-Object {
        $_.Name -notlike '.*' -and $_.Name -notin 'builds','tools' -and $_.Extension -ne '.bundle'
    } | Copy-Item -Destination $smoke -Recurse
    $project = "$smoke\project.godot"
    $config = [IO.File]::ReadAllText($project)
    if ($config -notmatch '(?m)^config/name=' -or $config -match 'config/use_custom_user_dir=true') {
        throw 'Cannot isolate smoke test profile.'
    }
    $config = $config -replace '(?m)^config/name=.*$', ('config/name="SryvSmoke-' + $id + '"')
    [IO.File]::WriteAllText($project, $config)
    Invoke-CheckedGodot $smoke '--headless --editor --quit'
    Invoke-CheckedGodot $smoke '--headless -s smoke.gd' '(?m)^PASS\b'
    if ($TestsOnly) { return }

    Invoke-CheckedGodot $root ('--headless --export-release Windows "' + $stage + '\Sryv.exe"')
    foreach ($name in 'handling.cfg','README.md','GODOT-LICENSE.txt','GODOT-COPYRIGHT.txt') {
        Copy-Item -LiteralPath "$root\$name" -Destination $stage
    }
    $archive = "$temp\release.zip"
    Compress-Archive -Path "$stage\*" -DestinationPath $archive
    Expand-Archive -LiteralPath $archive -DestinationPath $unpacked
    foreach ($file in Get-ChildItem -LiteralPath $stage -File) {
        $copy = Join-Path $unpacked $file.Name
        if ((Get-FileHash -LiteralPath $file.FullName).Hash -ne (Get-FileHash -LiteralPath $copy).Hash) {
            throw "Archive mismatch for $copy"
        }
    }
    Invoke-CheckedGodot $unpacked '--headless --quit-after 10' -Executable "$unpacked\Sryv.exe"

    $label = $Version
    if ((Test-Path "$builds\$label") -or (Test-Path "$builds\Sryv-$label-Windows-x64.zip")) {
        $label += '-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
    }
    $release = "$builds\$label"
    Copy-Item -LiteralPath $stage -Destination $release -Recurse
    Copy-Item -LiteralPath $archive -Destination "$builds\Sryv-$label-Windows-x64.zip"
    Write-Host "Headless checks passed. Verify menu and driving manually in $release\Sryv.exe"

    $latest = "$builds\latest"
    $pending = "$builds\pending-$id"
    $previous = "$builds\previous-$id"
    Copy-Item -LiteralPath $stage -Destination $pending -Recurse
    try {
        if (Test-Path -LiteralPath $latest) {
            Rename-Item -LiteralPath $latest -NewName "previous-$id"
            if (Test-Path -LiteralPath "$previous\handling.cfg" -PathType Leaf) {
                Copy-Item -LiteralPath "$previous\handling.cfg" -Destination $pending -Force
            }
        }
        Rename-Item -LiteralPath $pending -NewName latest
    } catch {
        if ((Test-Path -LiteralPath $previous) -and !(Test-Path -LiteralPath $latest)) {
            Rename-Item -LiteralPath $previous -NewName latest
        }
        Write-Warning "Could not update latest. Close any running game. Release saved in $release. $_"
    }
} finally {
    if ((Resolve-Path -LiteralPath $temp).Path -eq $temp) {
        Remove-Item -LiteralPath $temp -Recurse -Force
    }
}
