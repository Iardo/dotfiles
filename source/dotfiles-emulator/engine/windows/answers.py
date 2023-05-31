import subprocess
from pathlib import Path

USER = "tester"
READY = "RESULT base=ready"
SCRIPT_RUN = "dotfiles-run.cmd"
KEY_RUN = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run"
# The disks made on top of the base look for this script on their CD at every logon.
COMMAND_RUN = f"cmd /c for %d in (D E F G) do @if exist %d:\\{SCRIPT_RUN} call %d:\\{SCRIPT_RUN}"
ARGUMENTS_COMPONENT = 'processorArchitecture="amd64" publicKeyToken="31bf3856ad364e35" language="neutral" versionScope="nonSxS"'
LANGUAGES = "".join(f"<{name}>en-US</{name}>" for name in ("InputLocale", "SystemLocale", "UILanguage", "UserLocale"))
KEY_POLICIES = r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System"


def component(name: str, body: str) -> str:
    return f'<component name="Microsoft-Windows-{name}" {ARGUMENTS_COMPONENT}>{body}</component>'


def partition(order: int, kind: str, size: int = 0) -> str:
    length = f"<Size>{size}</Size>" if size else "<Extend>true</Extend>"
    return f'<CreatePartition wcm:action="add"><Order>{order}</Order><Type>{kind}</Type>{length}</CreatePartition>'


def format_partition(order: int, number: int, system: str, extra: str = "") -> str:
    return (
        f'<ModifyPartition wcm:action="add"><Order>{order}</Order><PartitionID>{number}</PartitionID>'
        f"<Format>{system}</Format>{extra}</ModifyPartition>"
    )


def logon_commands(commands: list) -> str:
    entries = "".join(
        f'<SynchronousCommand wcm:action="add"><Order>{order}</Order><CommandLine>{command}</CommandLine></SynchronousCommand>'
        for order, command in enumerate(commands, 1)
    )
    return f"<FirstLogonCommands>{entries}</FirstLogonCommands>"


def windows_pe() -> str:
    disk = (
        '<DiskConfiguration><Disk wcm:action="add"><DiskID>0</DiskID><WillWipeDisk>true</WillWipeDisk>'
        f"<CreatePartitions>{partition(1, 'EFI', 300)}{partition(2, 'MSR', 16)}{partition(3, 'Primary')}</CreatePartitions>"
        f"<ModifyPartitions>{format_partition(1, 1, 'FAT32')}{format_partition(2, 3, 'NTFS', '<Letter>C</Letter>')}</ModifyPartitions>"
        "</Disk></DiskConfiguration>"
    )
    image = (
        '<ImageInstall><OSImage><InstallFrom><MetaData wcm:action="add"><Key>/IMAGE/INDEX</Key><Value>1</Value></MetaData></InstallFrom>'
        "<InstallTo><DiskID>0</DiskID><PartitionID>3</PartitionID></InstallTo></OSImage></ImageInstall>"
    )
    user = "<UserData><AcceptEula>true</AcceptEula></UserData>"
    locale = f"<SetupUILanguage><UILanguage>en-US</UILanguage></SetupUILanguage>{LANGUAGES}"
    return component("International-Core-WinPE", locale) + component("Setup", disk + image + user)


def specialize() -> str:
    command = f'reg add "{KEY_POLICIES}" /v ConsentPromptBehaviorAdmin /t REG_DWORD /d 0 /f'
    return component(
        "Deployment",
        f'<RunSynchronous><RunSynchronousCommand wcm:action="add"><Order>1</Order><Path>{command}</Path>'
        "</RunSynchronousCommand></RunSynchronous>",
    )


def oobe_system() -> str:
    password = f"<Password><Value>{USER}</Value><PlainText>true</PlainText></Password>"
    screens = "".join(
        f"<{name}>true</{name}>"
        for name in ("HideEULAPage", "HideLocalAccountScreen", "HideOnlineAccountScreens", "HideWirelessSetupInOOBE")
    )
    account = (
        f'<UserAccounts><LocalAccounts><LocalAccount wcm:action="add"><Name>{USER}</Name><Group>Administrators</Group>'
        f"{password}</LocalAccount></LocalAccounts></UserAccounts>"
    )
    autologon = f"<AutoLogon><Enabled>true</Enabled><Username>{USER}</Username><LogonCount>999</LogonCount>{password}</AutoLogon>"
    commands = logon_commands([
        # Without hibernation the shutdown is complete, the disk can be the base of other disks.
        "powercfg /hibernate off",
        f'reg add "{KEY_RUN}" /v dotfiles /t REG_SZ /d "{COMMAND_RUN}" /f',
        f"cmd /c echo {READY} &gt; COM1",
        "shutdown /s /t 10",
    ])
    shell = f"<OOBE>{screens}<ProtectYourPC>3</ProtectYourPC></OOBE>{account}{autologon}{commands}"
    return component("International-Core", LANGUAGES) + component("Shell-Setup", shell)


def answer_file() -> str:
    passes = {"windowsPE": windows_pe(), "specialize": specialize(), "oobeSystem": oobe_system()}
    settings = "".join(f'<settings pass="{name}">{body}</settings>' for name, body in passes.items())
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<unattend xmlns="urn:schemas-microsoft-com:unattend" xmlns:wcm="http://schemas.microsoft.com/WMIConfig/2002/State">'
        f"{settings}</unattend>\n"
    )


def build_answers(workdir: Path) -> Path:
    """
    The second CD, Windows Setup looks for the answer file in the root of every one.
    """
    folder = workdir / "answers"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "autounattend.xml").write_text(answer_file(), encoding="utf-8")
    iso = workdir / "answers.iso"
    subprocess.run(["xorriso", "-as", "mkisofs", "-quiet", "-o", str(iso), "-J", "-r", str(folder)], check=True)
    return iso
