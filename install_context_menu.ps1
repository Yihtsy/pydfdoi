param(
    [switch]$Uninstall,
    [string]$UserSid
)

$ErrorActionPreference = "Stop"

$toolDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$runner = Join-Path $toolDir "run_pdf_doi_tool.cmd"

if ($UserSid) {
    $classesRoot = "Registry::HKEY_USERS\$UserSid\Software\Classes"
} else {
    # Use HKCU for ordinary interactive installs. Resolving the SID and then
    # reopening the same hive through HKEY_USERS is unreliable when the script
    # runs through a launcher or an elevated helper.
    $classesRoot = "Registry::HKEY_CURRENT_USER\Software\Classes"
}
$systemFileAssociationsRoot = Join-Path $classesRoot "SystemFileAssociations"
$pdfAssociationRoot = Join-Path $systemFileAssociationsRoot ".pdf"
$registryRoot = Join-Path $pdfAssociationRoot "shell"
$menuRoot = Join-Path $registryRoot "pydfdoi"
$menuShell = Join-Path $menuRoot "shell"
$epubAssociationRoot = Join-Path $systemFileAssociationsRoot ".epub"
$epubRegistryRoot = Join-Path $epubAssociationRoot "shell"
$epubMenuRoot = Join-Path $epubRegistryRoot "pydfdoi"
$epubMenuShell = Join-Path $epubMenuRoot "shell"
$directoryMenuRoot = Join-Path $classesRoot "Directory\shell\pydfdoi"
$backgroundMenuRoot = Join-Path $classesRoot "Directory\Background\shell\pydfdoi"

$commands = @(
    @{
        Key = Join-Path $menuShell "01_DoiMetadataAndRename"
        Name = "Update DOI metadata + Rename article/book"
        Command = ('"' + $runner + '" --mode doi-metadata-and-rename --max-pages 20 "%1"')
    },
    @{
        Key = Join-Path $menuShell "02_JournalPageLabels"
        Name = "Update DOI metadata + Crossref page labels"
        Command = ('"' + $runner + '" --mode page-labels --max-pages 20 "%1"')
    },
    @{
        Key = Join-Path $menuShell "03_MetadataOnly"
        Name = "Update book DOI and ISBN metadata"
        Command = ('"' + $runner + '" --mode book-metadata --max-pages 20 "%1"')
    },
    @{
        Key = Join-Path $menuShell "04_OwnerCopy"
        Name = "Copy PDF + set Owner"
        Command = ('"' + $runner + '" --mode owner-copy --max-pages 20 --target-directory "D:\临时发书" "%1"')
    },
    @{
        Key = Join-Path $menuShell "05_AnnotationCopy"
        Name = "Copy annotations to another PDF"
        Command = ('"' + $runner + '" --mode annotation-copy "%1"')
    }
)

$epubCommands = @(
    @{
        Key = Join-Path $epubMenuShell "01_RenameFromEmbeddedMetadata"
        Name = "Rename article from EPUB metadata"
        Command = ('"' + $runner + '" --mode epub-rename "%1"')
    }
)

$folderCommands = @(
    @{
        Key = "PagePrefixes"
        Name = "Sort articles by starting page"
        Mode = "page-prefixes"
    },
    @{
        Key = "RenamePagePrefixes"
        Name = "Rename + sort articles by starting page"
        Mode = "rename-page-prefixes"
    }
)

function Install-FolderSubmenu {
    param(
        [string]$Root,
        [string]$PathToken
    )

    New-Item -Path $Root -Force | Out-Null
    New-ItemProperty -Path $Root -Name "MUIVerb" -Value "PyDF DOI" -PropertyType String -Force | Out-Null
    New-ItemProperty -Path $Root -Name "SubCommands" -Value "" -PropertyType String -Force | Out-Null
    $shellRoot = Join-Path $Root "shell"
    New-Item -Path $shellRoot -Force | Out-Null

    foreach ($entry in $folderCommands) {
        $entryRoot = Join-Path $shellRoot $entry.Key
        New-Item -Path $entryRoot -Force | Out-Null
        New-ItemProperty -Path $entryRoot -Name "MUIVerb" -Value $entry.Name -PropertyType String -Force | Out-Null
        $commandRoot = Join-Path $entryRoot "command"
        New-Item -Path $commandRoot -Force | Out-Null
        $command = "`"$runner`" --mode $($entry.Mode) --max-pages 20 `"$PathToken`""
        Set-Item -Path $commandRoot -Value $command
    }
}

if ($Uninstall) {
    Remove-Item -LiteralPath $menuRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $epubMenuRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $directoryMenuRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $backgroundMenuRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "pydfdoiRename") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "pydfdoiMetadataOnly") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "PdfDoiRename") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "PdfDoiMetadataOnly") -Recurse -Force -ErrorAction SilentlyContinue
} else {
    # Recreate the managed roots so entries removed from this script do not
    # linger after an upgrade.
    Remove-Item -LiteralPath $menuRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $epubMenuRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $directoryMenuRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $backgroundMenuRoot -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "pydfdoiRename") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "pydfdoiMetadataOnly") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "PdfDoiRename") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $registryRoot "PdfDoiMetadataOnly") -Recurse -Force -ErrorAction SilentlyContinue

    if (-not (Test-Path -LiteralPath $systemFileAssociationsRoot)) {
        New-Item -Path $systemFileAssociationsRoot -Force | Out-Null
    }
    if (-not (Test-Path -LiteralPath $pdfAssociationRoot)) {
        New-Item -Path $pdfAssociationRoot -Force | Out-Null
    }
    if (-not (Test-Path -LiteralPath $registryRoot)) {
        New-Item -Path $registryRoot -Force | Out-Null
    }
    New-Item -Path $menuRoot -Force | Out-Null
    New-ItemProperty -Path $menuRoot -Name "MUIVerb" -Value "PyDF DOI" -PropertyType String -Force | Out-Null
    New-ItemProperty -Path $menuRoot -Name "SubCommands" -Value "" -PropertyType String -Force | Out-Null
    New-Item -Path $menuShell -Force | Out-Null

    if (-not (Test-Path -LiteralPath $epubAssociationRoot)) {
        New-Item -Path $epubAssociationRoot -Force | Out-Null
    }
    if (-not (Test-Path -LiteralPath $epubRegistryRoot)) {
        New-Item -Path $epubRegistryRoot -Force | Out-Null
    }
    New-Item -Path $epubMenuRoot -Force | Out-Null
    New-ItemProperty -Path $epubMenuRoot -Name "MUIVerb" -Value "PyDF DOI" -PropertyType String -Force | Out-Null
    New-ItemProperty -Path $epubMenuRoot -Name "SubCommands" -Value "" -PropertyType String -Force | Out-Null
    New-Item -Path $epubMenuShell -Force | Out-Null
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

foreach ($entry in $epubCommands) {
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

if (-not $Uninstall) {
    # %1 is the selected directory. %V is the directory whose background was clicked.
    Install-FolderSubmenu -Root $directoryMenuRoot -PathToken "%1"
    Install-FolderSubmenu -Root $backgroundMenuRoot -PathToken "%V"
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
    "PDF DOI - update DOI ISBN copyright metadata.lnk",
    "PDF DOI - update DOI ISBN metadata.lnk",
    "PDF DOI - update DOI metadata only.lnk",
    "PDF DOI - update book DOI ISBN metadata.lnk",
    "PDF DOI - rename article-book.lnk",
    "PDF DOI - update DOI metadata and rename.lnk",
    "PDF DOI - copy to temporary folder and set Owner.lnk",
    "PDF DOI - detect DOI only.lnk",
    "PDF DOI - align journal page labels.lnk",
    "PDF DOI - fix journal page labels only.lnk",
    "PDF DOI - update metadata and journal page labels.lnk",
    "PDF DOI - fix Crossref page labels only.lnk",
    "PDF DOI - update metadata and Crossref page labels.lnk",
    "PDF DOI - add article page prefixes.lnk",
    "PDF DOI - rename and add article page prefixes.lnk",
    "PDF DOI - sort articles by starting page.lnk",
    "PDF DOI - rename and sort articles by starting page.lnk",
    "PDF DOI - copy annotations to another PDF.lnk",
    "PyDF DOI - rename EPUB article.lnk"
)

foreach ($legacyName in $legacyShortcutNames) {
    Remove-Item -LiteralPath (Join-Path $sendTo $legacyName) -Force -ErrorAction SilentlyContinue
}

$shortcutSpecs = @(
    @{ Name = "PyDF DOI - rename EPUB article.lnk"; Args = "--mode epub-rename" },
    @{ Name = "PDF DOI - copy annotations to another PDF.lnk"; Args = "--mode annotation-copy" },
    @{ Name = "PDF DOI - update DOI metadata and rename.lnk"; Args = "--mode doi-metadata-and-rename --max-pages 20" },
    @{ Name = "PDF DOI - copy to temporary folder and set Owner.lnk"; Args = "--mode owner-copy --max-pages 20 --target-directory `"D:\临时发书`"" },
    @{ Name = "PDF DOI - update book DOI ISBN metadata.lnk"; Args = "--mode book-metadata --max-pages 20" },
    @{ Name = "PDF DOI - update metadata and Crossref page labels.lnk"; Args = "--mode page-labels --max-pages 20" },
    @{ Name = "PDF DOI - sort articles by starting page.lnk"; Args = "--mode page-prefixes --max-pages 20" },
    @{ Name = "PDF DOI - rename and sort articles by starting page.lnk"; Args = "--mode rename-page-prefixes --max-pages 20" }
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
    Write-Host "Removed PyDF DOI PDF/EPUB context-menu entries and SendTo shortcuts."
} else {
    Write-Host "Installed PyDF DOI PDF/EPUB file and folder context-menu entries."
    Write-Host "Also installed SendTo shortcuts, which are recommended for multiple selected files."
}
