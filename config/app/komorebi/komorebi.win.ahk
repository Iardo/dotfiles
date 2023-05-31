; Starts komorebi and the bar at login, with its keys and window rules.
; Win+L locks Windows and cannot be taken.
; komorebi has no split tree, Win+H and Win+V lay the whole workspace out as columns or rows.
#Requires AutoHotkey v2.0
#SingleInstance Force
InstallKeybdHook

; Opened by its link or by its file it is two scripts for #SingleInstance, so the other one is closed here.
close_others() {
    DetectHiddenWindows(true)
    SetTitleMatchMode("RegEx")
    for window in WinGetList("\\komorebi(\.win)?\.ahk - AutoHotkey ahk_class AutoHotkey")
        if window != A_ScriptHwnd
            WinClose(window)
    DetectHiddenWindows(false)
    SetTitleMatchMode(2)
}
close_others()

; It runs from the Startup folder, so the other files are found by their links here.
FOLDER := EnvGet("USERPROFILE") "\.config\komorebi"
; Set before the keys can ask for it.
resizing := false

komorebic(args) {
    Run('"' A_ProgramFiles '\komorebi\bin\komorebic.exe" ' args, , "Hide")
}

tabs(action) {
    Run('pythonw "' FOLDER '\tabs.py" ' action)
}

; komorebic start may never return, so the wait is for komorebi to answer.
if !ProcessExist("komorebi.exe") {
    komorebic("start")
    Loop 60 {
        Sleep(500)
    } until !RunWait('"' A_ProgramFiles '\komorebi\bin\komorebic.exe" state', , "Hide")
}
if !ProcessExist("zebar.exe")
    Run('"' A_ProgramFiles '\glzr.io\Zebar\zebar.exe" startup')

; The focus follows the mouse and Win drags the windows, both like i3.
if !ProcessExist("masir.exe")
    Run('"' A_ProgramFiles '\masir\bin\masir.exe"', , "Hide")
if !ProcessExist("AltSnap.exe")
    Run('"' A_AppData '\AltSnap\AltSnap.exe" -h')

; Restores minimized windows, i3 has no minimizing.
Run('pythonw "' EnvGet("USERPROFILE") '\.config\komorebi\restore.py"')

Run('pythonw "' FOLDER '\tabbar.py"')

; A window with a workspace of its own takes the focus there.
WORKSPACES := Map()
WORKSPACES.CaseSense := false
WORKSPACES.Set("chrome.exe", 0, "firefox.exe", 0, "mpc-hc64.exe", 0, "msedge.exe", 0, "mpv.exe", 0,
    "opera.exe", 0, "alacritty.exe", 1, "discord.exe", 1, "telegram.exe", 1)
HSHELL_WINDOWCREATED := 1

follow(window) {
    try exe := WinGetProcessName(window), title := WinGetTitle(window)
    catch
        return
    if !WORKSPACES.Has(exe) || title = ""
        return
    tabs("follow " WORKSPACES[exe])
}

on_shell(event, window, *) {
    if event = HSHELL_WINDOWCREATED
        SetTimer(() => follow(window), -700)
}

DllCall("RegisterShellHookWindow", "Ptr", A_ScriptHwnd)
OnMessage(DllCall("RegisterWindowMessage", "Str", "SHELLHOOK"), on_shell)

; Square corners, komorebi only squares its own border.
square_corners() {
    static DWMWA_WINDOW_CORNER_PREFERENCE := 33, DWMWCP_DONOTROUND := 1
    for window in WinGetList()
        try DllCall("dwmapi\DwmSetWindowAttribute", "Ptr", window, "UInt", DWMWA_WINDOW_CORNER_PREFERENCE,
            "Int*", DWMWCP_DONOTROUND, "UInt", 4)
}

SetTimer(square_corners, 500)
SetTimer(() => tabs("join"), -2000)

#j::tabs("left")
#Left::tabs("left")
#`;::tabs("right")
#Right::tabs("right")
#k::komorebic("focus down")
#Down::komorebic("focus down")
#Up::komorebic("focus up")
#+j::
#^j::tabs("move-left")
#+Left::
#^Left::tabs("move-left")
#+k::
#^k::tabs("move-down")
#+Down::
#^Down::tabs("move-down")
#+l::
#^l::tabs("move-up")
#+Up::
#^Up::tabs("move-up")
#+`;::
#^`;::tabs("move-right")
#+Right::
#^Right::tabs("move-right")

#1::komorebic("focus-workspace 0")
#+1::komorebic("send-to-workspace 0")
#2::komorebic("focus-workspace 1")
#+2::komorebic("send-to-workspace 1")
#3::komorebic("focus-workspace 2")
#+3::komorebic("send-to-workspace 2")
#4::komorebic("focus-workspace 3")
#+4::komorebic("send-to-workspace 3")
#5::komorebic("focus-workspace 4")
#+5::komorebic("send-to-workspace 4")
#6::komorebic("focus-workspace 5")
#+6::komorebic("send-to-workspace 5")
#7::komorebic("focus-workspace 6")
#+7::komorebic("send-to-workspace 6")
#8::komorebic("focus-workspace 7")
#+8::komorebic("send-to-workspace 7")
#9::komorebic("focus-workspace 8")
#+9::komorebic("send-to-workspace 8")
#0::komorebic("focus-workspace 9")
#+0::komorebic("send-to-workspace 9")

#d::Run('pythonw "' EnvGet("USERPROFILE") '\.config\dmenu\dmenu.py"')
#Enter::Run("alacritty")
#e::tabs("split")
#f::komorebic("toggle-monocle")
#h::komorebic("change-layout columns")
#v::komorebic("change-layout rows")
#s::tabs("tab")
#w::tabs("tab")
#Space::komorebic("toggle-workspace-layer")
#+Space::komorebic("toggle-float")
#+q::komorebic("close")
; The restart of i3, it also clears the dead icons of the tray.
#+r:: {
    RunWait('"' A_ProgramFiles '\komorebi\bin\komorebic.exe" stop', , "Hide")
    RunWait("taskkill /IM zebar.exe /F", , "Hide")
    RunWait("taskkill /IM masir.exe /F", , "Hide")
    ; The launcher stays in memory, the next Win+D starts a new one.
    DetectHiddenWindows(true)
    SetTitleMatchMode(3)
    if WinExist("dmenu ahk_exe pythonw.exe")
        ProcessClose(WinGetPID())
    Reload
}
#+c:: {
    komorebic("reload-configuration")
    Reload
}
#+p::komorebic("toggle-pause")
#+e:: {
    komorebic("stop")
    Run("taskkill /IM zebar.exe /F", , "Hide")
    Run("taskkill /IM masir.exe /F", , "Hide")
    ProcessClose("AltSnap.exe")
    ExitApp
}

#r:: {
    global resizing := true
    ToolTip("resize")
}

stop_resizing() {
    global resizing := false
    ToolTip()
}

#HotIf resizing
j::
Left::komorebic("resize-axis horizontal decrease")
`;::
Right::komorebic("resize-axis horizontal increase")
k::
Down::komorebic("resize-axis vertical increase")
l::
Up::komorebic("resize-axis vertical decrease")
Enter::
Escape::
#r::stop_resizing()
#HotIf
