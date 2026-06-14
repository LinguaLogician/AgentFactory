param(
    [string]$EnvName = "llmwiki",
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArgs
)

$Root = Split-Path -Parent $PSScriptRoot
$Src = Join-Path $Root "src"
$env:PYTHONPATH = $Src

if ($CommandArgs.Count -eq 0) {
    $CommandArgs = @("--help")
}

conda run -n $EnvName python -m llmwiki @CommandArgs
