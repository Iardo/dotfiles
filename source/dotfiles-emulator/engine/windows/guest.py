import subprocess
from pathlib import Path

from engine.cloud.seed import pack_repo, repo_files
from engine.windows.answers import SCRIPT_RUN

HOST_TEST = "@test-windows"
PACKED = "repo.tar.gz"
SCRIPT_WAIT = "dotfiles-wait.ps1"
# A new Windows may take a while to register winget after the logon.
TRIES_WINGET = 60
# A command whose output cannot be redirected does not run and keeps the last exit code, which must not be 0.
CODE_NOT_RUN = 99
# The bootstrap moves the downloaded folder and goes on in a new window, which nothing outside can read or redirect.
# Its work is done when it has no programs left, then it sits on a `pause` that only a key in its own console answers.
WAIT = r"""$ErrorActionPreference = 'Stop'
$filter = "Name='cmd.exe' AND CommandLine LIKE '%bootstrap.win.bat%--dest%'"
$window = $null
foreach ($try in 1..12) {
    $window = Get-CimInstance Win32_Process -Filter $filter | Select-Object -First 1
    if ($window) { break }
    Start-Sleep 5
}
if (-not $window) { Write-Output 'the new window never showed up'; exit @CODE_NOT_RUN@ }
$id = $window.ProcessId
$process = Get-Process -Id $id
# Without its handle the exit code of a process started by another cannot be read.
$null = $process.Handle

Add-Type -Namespace Guest -Name Console -MemberDefinition @'
[StructLayout(LayoutKind.Sequential)]
public struct Record { public ushort Type; public ushort Padding; public int Down; public ushort Repeat; public ushort Key; public ushort Scan; public ushort Char; public uint State; }
[DllImport("kernel32.dll")] public static extern bool FreeConsole();
[DllImport("kernel32.dll")] public static extern bool AttachConsole(uint id);
[DllImport("kernel32.dll", CharSet = CharSet.Unicode)] public static extern IntPtr CreateFileW(string name, uint access, uint share, IntPtr security, uint creation, uint flags, IntPtr template);
[DllImport("kernel32.dll", CharSet = CharSet.Unicode)] public static extern bool WriteConsoleInputW(IntPtr handle, Record[] records, uint length, out uint written);
[DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr handle);
'@

$idle = 0
while ($idle -lt 3 -and -not $process.HasExited) {
    Start-Sleep 10
    $children = @(Get-CimInstance Win32_Process -Filter "ParentProcessId=$id AND Name<>'conhost.exe'")
    $idle = if ($children.Count) { 0 } else { $idle + 1 }
}

$enter = New-Object Guest.Console+Record
$enter.Type = 1
$enter.Down = 1
$enter.Repeat = 1
$enter.Key = 13
$enter.Char = 13
while (-not $process.WaitForExit(2000)) {
    $null = [Guest.Console]::FreeConsole()
    if ([Guest.Console]::AttachConsole($id)) {
        $handle = [Guest.Console]::CreateFileW('CONIN$', [uint32]3221225472, 3, [IntPtr]::Zero, 3, 0, [IntPtr]::Zero)
        $written = [uint32]0
        $null = [Guest.Console]::WriteConsoleInputW($handle, @($enter), 1, [ref]$written)
        $null = [Guest.Console]::CloseHandle($handle)
        $null = [Guest.Console]::FreeConsole()
    }
}
# An exit with nothing would be a 0.
if ($null -eq $process.ExitCode) { Write-Output 'the exit code of the new window is unknown'; exit @CODE_NOT_RUN@ }
exit $process.ExitCode
"""


def wait_script() -> str:
    return WAIT.replace("@CODE_NOT_RUN@", str(CODE_NOT_RUN)).replace("\n", "\r\n")


def guest_script(host: str) -> str:
    """
    What the disposable machine runs at logon, the installer from a downloaded folder, as the user starts it, and then its plan.
    """
    lines = [
        "@echo off",
        r'set "DEST=%USERPROFILE%\works\iardo\software\gitrepo\dotfiles"',
        "rem Where the zip of the repo ends up, the bootstrap moves the folder to DEST.",
        r'set "DOWNLOAD=%USERPROFILE%\Downloads\dotfiles-main"',
        "rem Something the installer starts can keep its log open, so the plan has its own.",
        r'set "LOG=%PUBLIC%\dotfiles-bootstrap.log"',
        r'set "LOG_PLAN=%PUBLIC%\dotfiles-plan.log"',
        r'set "LOG_WAIT=%PUBLIC%\dotfiles-wait.log"',
        "set /a TRIES=0",
        "echo TEST start > COM1",
        ":wait",
        "where winget >nul 2>&1 && goto ready",
        "set /a TRIES+=1",
        f"if %TRIES% geq {TRIES_WINGET} goto ready",
        "rem `timeout` fails without a keyboard input, ping waits the same.",
        "ping -n 11 127.0.0.1 >nul",
        "goto wait",
        ":ready",
        'mkdir "%DOWNLOAD%"',
        f'tar -xzf "%~dp0{PACKED}" -C "%DOWNLOAD%"',
        "rem The empty input answers the `pause` of the .bat.",
        f"cmd /c exit {CODE_NOT_RUN}",
        rf'call "%DOWNLOAD%\source\dotfiles-install\bootstrap.win.bat" {host} --yes <nul >> "%LOG%" 2>&1',
        "set BOOTSTRAP=%errorlevel%",
        "rem Its code does not count once the folder moved, `cmd` fails on a .bat that is not there to return to.",
        r'if exist "%DOWNLOAD%\source\dotfiles-install\bootstrap.py" goto plan',
        f"cmd /c exit {CODE_NOT_RUN}",
        f'powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0{SCRIPT_WAIT}" <nul > "%LOG_WAIT%" 2>&1',
        "set BOOTSTRAP=%errorlevel%",
        ":plan",
        f"cmd /c exit {CODE_NOT_RUN}",
        r'pymanager exec "%DEST%\source\dotfiles-install\main.py" plan <nul > "%LOG_PLAN%" 2>&1',
        "set PLAN=%errorlevel%",
        'type "%LOG%" > COM1',
        'type "%LOG_WAIT%" > COM1',
        'type "%LOG_PLAN%" > COM1',
        "echo RESULT bootstrap=%BOOTSTRAP% plan=%PLAN% > COM1",
        "shutdown /s /t 10",
    ]
    return "\r\n".join(lines) + "\r\n"


def build_run_cd(workdir: Path, repo: Path, host: str) -> Path:
    """
    The CD of one run, with the scripts and the working tree.
    """
    folder = workdir / "run"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / SCRIPT_RUN).write_bytes(guest_script(host).encode())
    (folder / SCRIPT_WAIT).write_bytes(wait_script().encode())
    pack_repo(repo, repo_files(repo), folder / PACKED)
    iso = workdir / "run.iso"
    subprocess.run(["xorriso", "-as", "mkisofs", "-quiet", "-o", str(iso), "-J", "-r", str(folder)], check=True)
    return iso
