param(
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$CaseArgs
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = Join-Path $root "src"

Push-Location $root
try {
  conda run -n deepagents-lab python -m deepagents_workshop.cli @CaseArgs
} finally {
  Pop-Location
}
