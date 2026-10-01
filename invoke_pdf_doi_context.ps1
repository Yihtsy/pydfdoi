param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("rename", "metadata-only", "page-labels")]
    [string]$Mode,

    [string]$ArgFile,

    [string[]]$Files = @(),

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$RemainingFiles = @()
)

$ErrorActionPreference = "Stop"

$toolDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonScript = Join-Path $toolDir "pdf_doi_tool.py"
$pythonExe = Join-Path $env:LOCALAPPDATA "Programs\Python\Python314\python.exe"

$paths = @()
$argFileFiles = @()
if ($ArgFile -and (Test-Path -LiteralPath $ArgFile)) {
    $argFileFiles = @(Get-Content -LiteralPath $ArgFile | Where-Object { $_ })
}

$explicitFiles = @($Files) + @($RemainingFiles) + @($argFileFiles)

if ($explicitFiles.Count -gt 0) {
    $paths = @($explicitFiles | Where-Object { $_ -and [IO.Path]::GetExtension($_).Equals(".pdf", [StringComparison]::OrdinalIgnoreCase) })
}

if ($paths.Count -eq 0) {
    throw "No PDF file path was passed to the context-menu runner."
}

if (Test-Path -LiteralPath $pythonExe) {
    & $pythonExe $pythonScript --mode $Mode --max-pages 20 @paths
} else {
    & py -3.14 $pythonScript --mode $Mode --max-pages 20 @paths
}
exit $LASTEXITCODE
