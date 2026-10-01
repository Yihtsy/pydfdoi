param(
    [switch]$Uninstall,
    [string]$UserSid
)

$ErrorActionPreference = "Stop"

$toolDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$runner = Join-Path $toolDir "run_pdf_doi_tool.cmd"

if (-not $UserSid) {
    $UserSid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
}

$registryRoot = "Registry::HKEY_USERS\$UserSid\Software\Classes\SystemFileAssociations\.pdf\shell"
$menuRoot = Join-Path $registryRoot "pydfdoi"
$menuShell = Join-Path $menuRoot "shell"

$commands = @(
    @{
        Key = Join-Path $menuShell "Rename"
        Name = "Rename article/book"
        Command = "`"$runner`" --mode rename --max-pages 20 `"%1`""
    },
    @{
        Key = Join-Path $menuShell "MetadataOnly"
        Name = "Detect DOI only"
        Command = "`"$runner`" --mode metadata-only --max-pages 20 `"%1`""
    },
    @{
        Key = Join-Path $menuShell "JournalPageLabels"
        Name = "Align journal page labels"
        Command = "`"$runner`" --mode page-labels --max-pages 20 `"%1`""
    }
)

if ($Uninstall) {
    Remove-Item -LiteralPath $menuRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "pydfdoiRename") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "pydfdoiMetadataOnly") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "PdfDoiRename") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "PdfDoiMetadataOnly") -Recurse -Force -ErrorAction SilentlyContinue
} else {
    Remove-Item -LiteralPath (Join-Path $registryRoot "pydfdoiRename") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "pydfdoiMetadataOnly") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "PdfDoiRename") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "PdfDoiMetadataOnly") -Recurse -Force -ErrorAction SilentlyContinue

    New-Item -Path $menuRoot -Force | Out-Null
    New-ItemProperty -Path $menuRoot -Name "MUIVerb" -Value "PyDF DOI" -PropertyType String -Force | Out-Null
    New-ItemProperty -Path $menuRoot -Name "SubCommands" -Value "" -PropertyType String -Force | Out-Null
    New-Item -Path $menuShell -Force | Out-Null
}

foreach ($entry in $commands) {
    if ($Uninstall) {
        continue
    }

    $entryParent = Split-Path -Parent $entry.Key
    New-Item -Path $entryParent -Force | Out-Null
    New-Item -Path $entry.Key -Force | Out-Null
    New-ItemProperty -Path $entry.Key -Name "MUIVerb" -Value $entry.Name -PropertyType String -Force | Out-Null
    New-ItemProperty -Path $entry.Key -Name "MultiSelectModel" -Value "Player" -PropertyType String -Force | Out-Null
    New-Item -Path (Join-Path $entry.Key "command") -Force | Out-Null
    Set-Item -Path (Join-Path $entry.Key "command") -Value $entry.Command
}

foreach ($entry in $commands) {
    if ($Uninstall) {
        continue
    }

    $commandKey = Join-Path $entry.Key "command"
    if (-not (Test-Path -LiteralPath $commandKey)) {
        New-Item -Path $entry.Key -Force | Out-Null
        New-ItemProperty -Path $entry.Key -Name "MUIVerb" -Value $entry.Name -PropertyType String -Force | Out-Null
        New-ItemProperty -Path $entry.Key -Name "MultiSelectModel" -Value "Player" -PropertyType String -Force | Out-Null
        New-Item -Path $commandKey -Force | Out-Null
        Set-Item -Path $commandKey -Value $entry.Command
    }
}

$sendTo = [Environment]::GetFolderPath("SendTo")
$legacyShortcutNames = @(
    "PDF DOI - rename by citation.lnk",
    "PDF DOI - metadata only.lnk",
    "PDF DOI - rename article-book.lnk",
    "PDF DOI - detect DOI only.lnk",
    "PDF DOI - align journal page labels.lnk"
)

foreach ($legacyName in $legacyShortcutNames) {
    Remove-Item -LiteralPath (Join-Path $sendTo $legacyName) -Force -ErrorAction SilentlyContinue
}

$shortcutSpecs = @(
    @{ Name = "PDF DOI - rename article-book.lnk"; Args = "--mode rename --max-pages 20" },
    @{ Name = "PDF DOI - detect DOI only.lnk"; Args = "--mode metadata-only --max-pages 20" },
    @{ Name = "PDF DOI - align journal page labels.lnk"; Args = "--mode page-labels --max-pages 20" }
)

foreach ($spec in $shortcutSpecs) {
    $shortcutPath = Join-Path $sendTo $spec.Name
    if ($Uninstall) {
        Remove-Item -LiteralPath $shortcutPath -Force -ErrorAction SilentlyContinue
        continue
    }

    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($shortcutPath)
    $shortcut.TargetPath = $runner
    $shortcut.Arguments = $spec.Args
    $shortcut.WorkingDirectory = $toolDir
    $shortcut.Save()
}

if ($Uninstall) {
    Write-Host "Removed PDF DOI context-menu entries and SendTo shortcuts."
} else {
    Write-Host "Installed PDF DOI context-menu entries."
    Write-Host "Also installed SendTo shortcuts, which are recommended for multiple selected files."
}
