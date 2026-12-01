param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("rename", "epub-rename", "annotation-copy", "owner-copy", "doi-metadata-only", "book-metadata", "metadata-only", "page-labels", "page-labels-only", "page-prefixes", "rename-page-prefixes")]
    [string]$Mode,

    [string]$ArgFile,

    [string[]]$Files = @(),

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$RemainingFiles = @(),

    [string]$TargetDirectory = "D:\临时发书"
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
    $allowedExtensions = if ($Mode -eq "epub-rename") { @(".epub") } else { @(".pdf") }
    $paths = @($explicitFiles | Where-Object { $_ -and $allowedExtensions.Contains([IO.Path]::GetExtension($_).ToLowerInvariant()) })
}

if ($paths.Count -eq 0) {
    throw "No supported file path was passed to the context-menu runner."
}

if (Test-Path -LiteralPath $pythonExe) {
    & $pythonExe $pythonScript --mode $Mode --max-pages 20 --target-directory $TargetDirectory @paths
} else {
    & py -3.14 $pythonScript --mode $Mode --max-pages 20 --target-directory $TargetDirectory @paths
}
exit $LASTEXITCODE
