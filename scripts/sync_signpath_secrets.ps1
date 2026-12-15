<#
.SYNOPSIS
  Syncs local gitignored SignPath credentials directly into GitHub Actions Secrets & Variables
  without echoing secret values to stdout or exposing them to AI coding agents.

.DESCRIPTION
  User-run helper script. Copy `signpath.secrets.toml.example` to `secrets\signpath.toml`
  (or `signpath.secrets.toml`), fill in your SignPath values locally, and run this script
  from your own PowerShell terminal.

.PARAMETER Path
  Optional explicit path to your local gitignored SignPath TOML file.
  Defaults to `secrets\signpath.toml` if present, otherwise `signpath.secrets.toml`.
#>
[CmdletBinding()]
param(
    [string]$Path = ""
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

if (-not $Path) {
    $candidates = @(
        (Join-Path $repoRoot "secrets\signpath.toml"),
        (Join-Path $repoRoot "signpath.secrets.toml")
    )
    foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c) {
            $Path = $c
            break
        }
    }
}

if (-not $Path -or -not (Test-Path -LiteralPath $Path)) {
    Write-Error "Local SignPath secret file not found. Copy signpath.secrets.toml.example to secrets\signpath.toml (or signpath.secrets.toml) and fill in your values locally."
    exit 1
}

$section = ""
$secrets = @{}
$variables = @{}

foreach ($rawLine in (Get-Content -LiteralPath $Path -Encoding UTF8)) {
    $line = $rawLine.Trim()
    if (-not $line -or $line.StartsWith("#")) { continue }
    if ($line -match '^\[(.+)\]$') {
        $section = $Matches[1].Trim()
        continue
    }
    if ($line -match '^([A-Z0-9_]+)\s*=\s*"([^"]*)"\s*(?:#.*)?$') {
        $k = $Matches[1]
        $v = $Matches[2]
        if ($section -eq "github_actions_secrets") {
            $secrets[$k] = $v
        } elseif ($section -eq "github_actions_variables") {
            $variables[$k] = $v
        }
    }
}

$requiredSecrets = @("SIGNPATH_API_TOKEN", "SIGNPATH_ORGANIZATION_ID")
$requiredVars = @("SIGNPATH_PROJECT_SLUG", "SIGNPATH_SIGNING_POLICY_SLUG", "SIGNPATH_ARTIFACT_CONFIGURATION_SLUG")

foreach ($name in $requiredSecrets) {
    if (-not $secrets.ContainsKey($name) -or [string]::IsNullOrWhiteSpace($secrets[$name])) {
        Write-Error "Missing or empty secret '$name' in $Path."
        exit 1
    }
}

foreach ($name in $requiredSecrets) {
    # Pipe via stdin so the secret never appears in process command lines or console logs
    $secrets[$name] | gh secret set $name
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Host "[OK] Updated GitHub Actions Secret: $name" -ForegroundColor Green
}

foreach ($name in $requiredVars) {
    if ($variables.ContainsKey($name) -and -not [string]::IsNullOrWhiteSpace($variables[$name])) {
        gh variable set $name --body $variables[$name]
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        Write-Host "[OK] Updated GitHub Actions Variable: $name = $($variables[$name])" -ForegroundColor Cyan
    }
}

Write-Host "`nDone. Your SignPath secrets are stored in GitHub Actions without exposing values." -ForegroundColor Green
