@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "PDFDOI_PYTHON=C:\Users\yezi_\AppData\Local\Programs\Python\Python314\python.exe"
if exist "%PDFDOI_PYTHON%" (
    "%PDFDOI_PYTHON%" "%SCRIPT_DIR%pdf_doi_tool.py" %*
) else (
    py -3.14 "%SCRIPT_DIR%pdf_doi_tool.py" %*
)
if errorlevel 1 pause
