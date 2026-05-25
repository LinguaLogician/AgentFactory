param(
    [string]$EnvName = "a2a"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root

$envs = conda env list --json | ConvertFrom-Json
$envExists = $envs.envs | Where-Object { (Split-Path $_ -Leaf) -eq $EnvName }
if (-not $envExists) {
    conda env create -n $EnvName -f environment.yml
}

conda run -n $EnvName python -m pip install -r requirements.txt
conda run -n $EnvName python -c "import common; import client; import server; import a2a, openai, httpx, uvicorn; print('A2A environment is ready.')"
