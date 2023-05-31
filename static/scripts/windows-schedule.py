#!/usr/bin/env python3
# Registers the task that runs windows-startup.py at logon.

import getpass
import platform
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

SCRIPT = r"C:\Scripts\bin\windows-startup.py"
TASK_NAME = "Startup Window Manager"
TASK_DESCRIPTION = "Runs windows-startup.py at user logon."

exists = subprocess.run(["schtasks", "/Query", "/TN", TASK_NAME], capture_output=True).returncode == 0
if exists:
    sys.exit(0)

user = escape(f"{platform.node()}\\{getpass.getuser()}")
# pythonw runs without a console window.
python = escape(str(Path(sys.executable).with_name("pythonw.exe")))
xml = f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>{escape(TASK_DESCRIPTION)}</Description></RegistrationInfo>
  <Triggers><LogonTrigger><UserId>{user}</UserId></LogonTrigger></Triggers>
  <Principals><Principal id="Author"><UserId>{user}</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
  <Settings>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <IdleSettings><StopOnIdleEnd>false</StopOnIdleEnd></IdleSettings>
  </Settings>
  <Actions Context="Author"><Exec><Command>{python}</Command><Arguments>"{escape(SCRIPT)}"</Arguments></Exec></Actions>
</Task>
"""

with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "task.xml"
    file.write_text(xml, encoding="utf-16")
    subprocess.run(["schtasks", "/Create", "/TN", TASK_NAME, "/XML", str(file)], check=True)
