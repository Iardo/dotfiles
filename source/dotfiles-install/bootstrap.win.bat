@echo off
rem Takes a new Windows to the host manifest, with a double click or from a terminal.
rem It installs Python, which is all that bootstrap.py needs, and a .bat does not need script execution enabled.
setlocal
set "HOST=%~1"
if not defined HOST set /p "HOST=Host folder, like iardo-desktop-game-win: "
if not defined HOST echo error: a host is needed& pause & exit /b 2

where pymanager >nul 2>&1 || winget install --id Python.PythonInstallManager --exact --source winget --accept-source-agreements --accept-package-agreements
pymanager install default || (echo error: Python was not installed, close this window and run it again& pause & exit /b 1)

rem bootstrap.py moves a downloaded folder, this file included, so the path is taken first,
rem the terminal leaves the folder, and the rest is one line that cmd has already read.
set "SCRIPT=%~dp0bootstrap.py"
cd /d "%USERPROFILE%"
pymanager exec "%SCRIPT%" --host "%HOST%" %2 %3 %4 && (pause & exit /b 0) || (if errorlevel 100 (exit /b 0) else (pause & exit /b 1))
