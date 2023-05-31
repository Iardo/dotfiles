@echo off
setlocal enabledelayedexpansion

set "root_dir=%~dp0.."

for %%a in (claude roo) do (
    if exist "%root_dir%\.%%a" rmdir "%root_dir%\.%%a"
    mklink /J "%root_dir%\.%%a" "%root_dir%\.llms" >nul
)

rem Claude Code only auto-loads CLAUDE.md from the project root
if exist "%root_dir%\CLAUDE.md" del /f /q "%root_dir%\CLAUDE.md"
rem A symlink needs Developer Mode or an administrator, its target is relative so the repo can move.
mklink "%root_dir%\CLAUDE.md" ".llms\AGENTS.md" >nul

endlocal
