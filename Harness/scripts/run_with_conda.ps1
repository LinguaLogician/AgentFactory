param(
    [ValidateSet("init", "run", "list-tools", "list-scenarios")]
    [string]$Command = "run",
    [string]$Scenario = "incident_payment_latency",
    [int]$MaxSteps = 10,
    [switch]$ResetDb
)

$Root = Split-Path -Parent $PSScriptRoot
$CondaBase = $env:CONDA_ROOT
if (-not $CondaBase -and (Get-Command conda -ErrorAction SilentlyContinue)) {
    $CondaBase = (& conda info --base | Select-Object -Last 1).Trim()
}
$PythonExe = if ($CondaBase) { Join-Path $CondaBase "envs\demo\python.exe" } else { "" }
if (-not (Test-Path $PythonExe)) {
    throw "Cannot find demo environment python.exe. Expected: $PythonExe"
}

Push-Location $Root
try {
    if ($Command -eq "init") {
        $ArgsList = @("-m", "harness.cli", "init")
        if ($ResetDb) { $ArgsList += "--reset" }
        & $PythonExe @ArgsList
        exit $LASTEXITCODE
    }

    if ($Command -eq "run") {
        $ArgsList = @(
            "-m", "harness.cli",
            "run", "--scenario", $Scenario, "--max-steps", "$MaxSteps"
        )
        if ($ResetDb) { $ArgsList += "--reset-db" }
        & $PythonExe @ArgsList
        exit $LASTEXITCODE
    }

    & $PythonExe -m harness.cli $Command
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
