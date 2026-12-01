@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
set "pydfdoi_PYTHON=C:\Users\yezi_\AppData\Local\Programs\Python\Python314\python.exe"
if exist "%pydfdoi_PYTHON%" (
    "%pydfdoi_PYTHON%" "%SCRIPT_DIR%pdf_doi_tool.py" %*
) else (
    py -3.14 "%SCRIPT_DIR%pdf_doi_tool.py" %*
)
set "EXITCODE=%ERRORLEVEL%"
if not "%EXITCODE%"=="0" (
    pause
)
exit /b %EXITCODE%
