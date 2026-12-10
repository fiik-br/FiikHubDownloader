@echo off
rem FiikHubDownloader — launcher para Windows (MSYS2 UCRT64).
rem Uso: duplo clique ou "run.bat" no terminal.
setlocal

if exist "C:\msys64\usr\bin\bash.exe" (
    set "MSYS_ROOT=C:\msys64"
) else if exist "%ProgramFiles%\msys2\usr\bin\bash.exe" (
    set "MSYS_ROOT=%ProgramFiles%\msys2"
) else (
    echo MSYS2 nao encontrado. Instale em https://www.msys2.org/ e rode o install.ps1
    exit /b 1
)

set "PATH=%MSYS_ROOT%\ucrt64\bin;%MSYS_ROOT%\usr\bin;%PATH%"
cd /d "%~dp0"

rem pythonw evita janela de console; se nao existir, cai no python comum
where pythonw >NUL 2>&1
if %errorlevel%==0 (
    start "" pythonw app.py
) else (
    python app.py
)
