param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $Command
)

$envName = $env:AGENT_SKILL_CONDA_ENV
if ([string]::IsNullOrWhiteSpace($envName)) {
    $envName = "agentfactory-skills"
}

if (-not $Command -or $Command.Count -eq 0) {
    Write-Error "Provide a command, for example: python .\scripts\service_cli.py health"
    exit 2
}

conda run -n $envName @Command
exit $LASTEXITCODE
