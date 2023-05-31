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

; There are two virtual desktops: komorebi, the bar and the focus of the mouse belong to the first one, the second
; one is plain Windows and takes the games.
DllCall("LoadLibrary", "Str", FOLDER "\VirtualDesktopAccessor.dll", "Ptr")

virtual_desktop(function, arguments*) {
    return DllCall("VirtualDesktopAccessor\" function, arguments*)
}

on_first_desktop() {
    return virtual_desktop("GetCurrentDesktopNumber") = 0
}

; The condition of a key cannot ask for the desktop, Windows refuses the call while it waits for the key, so the
; answer is kept here.
first_desktop := true

; A game minimizes itself when its desktop is left, so it is restored on the way back.
restore_games() {
    for window in WinGetList()
        try if WinGetMinMax(window) = -1 && is_game(WinGetProcessPath(window)) {
            WinRestore(window)
            WinActivate(window)
        }
}

; The bar cannot ask for the desktop, it reads it from this file.
mark_desktop(first) {
    try FileOpen(EnvGet("USERPROFILE") "\.glzr\zebar\dotfiles\desktop.txt", "w").Write(first ? "first" : "other")
}
mark_desktop(on_first_desktop())

watch_desktop() {
    global first_desktop
    was_first := first_desktop
    first_desktop := on_first_desktop()
    if was_first != first_desktop
        mark_desktop(first_desktop)
    if was_first && !first_desktop
        SetTimer(restore_games, -300)
}
SetTimer(watch_desktop, 100)

; komorebi takes the desktop it starts on, and only knows which one after a change of desktop.
prepare_desktops() {
    while virtual_desktop("GetDesktopCount") < 2 {
        virtual_desktop("CreateDesktop")
        Sleep(500)
    }
    virtual_desktop("GoToDesktopNumber", "Int", 1)
    Sleep(500)
    virtual_desktop("GoToDesktopNumber", "Int", 0)
    Sleep(500)
}

; komorebic start may never return, so the wait is for komorebi to answer.
if !ProcessExist("komorebi.exe") {
    prepare_desktops()
    komorebic("start")
    Loop 60 {
        Sleep(500)
    } until !RunWait('"' A_ProgramFiles '\komorebi\bin\komorebic.exe" state', , "Hide")
}
if !ProcessExist("zebar.exe")
    Run('"' A_ProgramFiles '\glzr.io\Zebar\zebar.exe" startup')

; The bar loses the space it reserves when Explorer restarts, and when a full screen game changes the resolution,
; then the windows and the desktop icons go under it, so it starts again.
desktop_process() {
    try return WinGetPID("ahk_class Progman")
    return 0
}
desktop := desktop_process()

restart_bar() {
    RunWait("taskkill /IM zebar.exe /F", , "Hide")
    Run('"' A_ProgramFiles '\glzr.io\Zebar\zebar.exe" startup')
}

; The space is missing for some checks in a row before the bar starts again, and only once until it comes back.
dock_again() {
    global desktop
    static missing := 0
    current := desktop_process()
    if !current
        return
    if current != desktop {
        desktop := current
        Sleep(5000)
        restart_bar()
        return
    }
    MonitorGet(, , &screen_top)
    MonitorGetWorkArea(, , &work_top)
    missing := first_desktop && ProcessExist("zebar.exe") && work_top = screen_top ? missing + 1 : 0
    if missing = 3 {
        restart_bar()
        Sleep(3000)
        komorebic("retile")
    }
}
SetTimer(dock_again, 3000)

; The focus follows the mouse and Win drags the windows, both like i3.
start_masir() {
    if !ProcessExist("masir.exe")
        Run('"' A_ProgramFiles '\masir\bin\masir.exe"', , "Hide")
}
start_masir()
if !ProcessExist("AltSnap.exe")
    Run('"' A_AppData '\AltSnap\AltSnap.exe" -h')

; Restores minimized windows, i3 has no minimizing.
Run('pythonw "' EnvGet("USERPROFILE") '\.config\komorebi\restore.py"')

Run('pythonw "' FOLDER '\tabbar.py"')

; The launcher is loaded now, the first Win+D answers at once.
Run('pythonw "' EnvGet("USERPROFILE") '\.config\dmenu\dmenu.py" --hidden')

; A window with a workspace of its own takes the focus there.
WORKSPACES := Map()
WORKSPACES.CaseSense := false
WORKSPACES.Set("chrome.exe", 0, "firefox.exe", 0, "mpc-hc64.exe", 0, "msedge.exe", 0, "mpv.exe", 0,
    "opera.exe", 0, "alacritty.exe", 1, "discord.exe", 1, "obs64.exe", 1,
    "telegram.exe", 1)
HSHELL_WINDOWCREATED := 1

follow(window) {
    try exe := WinGetProcessName(window), path := WinGetProcessPath(window), title := WinGetTitle(window)
    catch
        return
    if title = ""
        return
    if is_game(path) {
        if virtual_desktop("GetWindowDesktopNumber", "Ptr", window) = 0 {
            virtual_desktop("MoveWindowToDesktopNumber", "Ptr", window, "Int", 1)
            virtual_desktop("GoToDesktopNumber", "Int", 1)
            try WinActivate(window)
        }
    } else if on_first_desktop() && WORKSPACES.Has(exe)
        tabs("follow " WORKSPACES[exe])
}

on_shell(event, window, *) {
    if event = HSHELL_WINDOWCREATED
        SetTimer(() => follow(window), -700)
}

DllCall("RegisterShellHookWindow", "Ptr", A_ScriptHwnd)
OnMessage(DllCall("RegisterWindowMessage", "Str", "SHELLHOOK"), on_shell)

; The games, the Path rules of the komorebi configuration.
game_rules() {
    rules := [], at := 1
    text := FileRead(EnvGet("USERPROFILE") "\komorebi.json")
    while at := RegExMatch(text, '"Path",\s*"id": "([^"]+)",\s*"matching_strategy": "(\w+)"', &found, at) {
        rules.Push({path: StrReplace(found[1], "\\", "\"), starts: found[2] = "StartsWith"})
        at += found.Len
    }
    return rules
}
GAMES := game_rules()

is_game(path) {
    for rule in GAMES {
        position := InStr(path, rule.path)
        if rule.starts ? position = 1 : position
            return true
    }
    return false
}

; A full screen game leaves it when the focus goes away, so masir stops while a game has the focus.
pause_masir() {
    path := ""
    try path := WinGetProcessPath("A")
    if on_first_desktop() && !is_game(path)
        start_masir()
    else if ProcessExist("masir.exe")
        ProcessClose("masir.exe")
}
SetTimer(pause_masir, 500)

; Square corners, komorebi only squares its own border.
square_corners() {
    static DWMWA_WINDOW_CORNER_PREFERENCE := 33, DWMWCP_DONOTROUND := 1
    for window in WinGetList()
        try DllCall("dwmapi\DwmSetWindowAttribute", "Ptr", window, "UInt", DWMWA_WINDOW_CORNER_PREFERENCE,
            "Int*", DWMWCP_DONOTROUND, "UInt", 4)
}

SetTimer(square_corners, 500)
SetTimer(() => tabs("join"), -2000)

; Flameshot takes Win+Shift+S while it runs, on both virtual desktops, else Windows keeps the key.
press_print_screen() {
    Send("{PrintScreen}")
}

#HotIf ProcessExist("flameshot.exe")
; The same delay as in the i3 config, to open a context menu before the capture.
#+s::SetTimer(press_print_screen, -1000)

; Some games, like the ones of GameMaker, add the frame they no longer have to every new size, so the size is asked
; again without what they added, until the window has the wanted one.
move_window(x, y, width, height, window) {
    asked_width := width
    asked_height := height
    loop 5 {
        WinMove(x, y, asked_width, asked_height, window)
        Sleep(100)
        WinGetPos(, , &real_width, &real_height, window)
        if real_width = width and real_height = height
            return
        asked_width -= real_width - width
        asked_height -= real_height - height
    }
}

; For a game without a borderless mode, run it in a window and Win+F takes its title and border off and fills the
; screen with it, again to give them back.
toggle_borderless() {
    static FRAME := 0xC40000
    static windows := Map()
    ; Without it Windows scales the size of the screen on a scaled display.
    context := DllCall("SetThreadDpiAwarenessContext", "Ptr", -4, "Ptr")
    window := WinExist("A")
    if WinGetStyle(window) & FRAME {
        WinGetPos(&x, &y, &width, &height, window)
        windows[window] := {x: x, y: y, width: width, height: height, style: WinGetStyle(window) & FRAME}
        WinSetStyle("-" FRAME, window)
        move_window(0, 0, A_ScreenWidth, A_ScreenHeight, window)
    } else if windows.Has(window) {
        old := windows.Delete(window)
        WinSetStyle("+" old.style, window)
        move_window(old.x, old.y, old.width, old.height, window)
    }
    DllCall("SetThreadDpiAwarenessContext", "Ptr", context, "Ptr")
}

game_has_focus() {
    try return is_game(WinGetProcessPath("A"))
    return false
}

#HotIf game_has_focus()
#f::toggle_borderless()

; On the other virtual desktops these keys are the ones of Windows.
#HotIf first_desktop
#j::tabs("left")
#Left::tabs("left")
#`;::tabs("right")
#Right::tabs("right")
#k::komorebic("focus down")
#Down::komorebic("focus down")
#Up::komorebic("focus up")
#+j::tabs("move-left")
#+Left::tabs("move-left")
#+k::tabs("move-down")
#+Down::tabs("move-down")
#+l::tabs("move-up")
#+Up::tabs("move-up")
#+`;::tabs("move-right")
#+Right::tabs("move-right")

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
; Windows keeps Win+M and Win+Shift+M for itself, so they are passed to MarkerOn as its own keys.
#m::Send("!+{vkC0}")
#+m::Send("^!+{F12}")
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

#HotIf resizing && first_desktop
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
