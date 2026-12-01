param(
    [string]$Python = "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe",
    [string]$RepositoryUrl = "https://upload.pypi.org/legacy/",
    [switch]$SkipBuild
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Python 3.14 executable not found: $Python"
}

Write-Host "Using Python: $Python"
& $Python --version

if (-not $SkipBuild) {
    Write-Host "Running tests..."
    & $Python -m pytest
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

    Write-Host "Cleaning old distributions..."
    Remove-Item -LiteralPath (Join-Path $root "dist") -Recurse -Force -ErrorAction SilentlyContinue

    Write-Host "Building distributions..."
    & $Python -m build
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Write-Host "Checking distributions..."
& $Python -m twine check dist\*
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$versionLine = Select-String -LiteralPath (Join-Path $root "pyproject.toml") -Pattern '^version\s*=\s*"([^"]+)"$' | Select-Object -First 1
if (-not $versionLine) {
    throw "Could not read project version from pyproject.toml"
}
$version = $versionLine.Matches[0].Groups[1].Value

$token = Read-Host "Paste PyPI API token (input is hidden)" -AsSecureString
$plainToken = [Runtime.InteropServices.Marshal]::PtrToStringBSTR(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($token)
)

try {
    $env:TWINE_USERNAME = "__token__"
    $env:TWINE_PASSWORD = $plainToken

    Write-Host "Uploading to PyPI..."
    & $Python -m twine upload --verbose --repository-url $RepositoryUrl "dist\pydfdoi-$version.tar.gz" "dist\pydfdoi-$version-py3-none-any.whl"
    exit $LASTEXITCODE
}
finally {
    Remove-Item Env:\TWINE_USERNAME -ErrorAction SilentlyContinue
    Remove-Item Env:\TWINE_PASSWORD -ErrorAction SilentlyContinue
    $plainToken = $null
}
