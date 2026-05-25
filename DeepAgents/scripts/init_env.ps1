Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$envName = "deepagents-lab"

Push-Location $root
try {
  $existing = conda env list | Select-String -Pattern "^\s*$envName\s"
  if ($existing) {
    conda env update -n $envName -f environment.yml --prune
  } else {
    conda env create -f environment.yml
  }
  conda run -n $envName python -m pip install -e .
} finally {
  Pop-Location
}
