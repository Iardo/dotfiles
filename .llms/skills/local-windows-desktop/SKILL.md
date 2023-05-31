---
name: local-windows-desktop
description: How the Windows desktop copies the i3 one, use it for komorebi, Zebar, yasb, window colors, gaps, keys or the top bar.
---

# Local Windows Desktop

- The Windows desktop copies the i3 one, read `config/app/i3/config` and `config/app/i3status/config` before changing it
- What Windows cannot do like i3 is told to the user, not replaced with something else

## Files

| Path                              | What it holds                                 |
|-----------------------------------|-----------------------------------------------|
| `config/app/dmenu`                | `dmenu.win.py`, the launcher of `Win+D`       |
| `config/app/komorebi`             | Keys, workspaces, window rules, borders, gaps |
| `config/app/zebar/bar.win`        | The top bar, with the blocks of `i3status`    |
| `config/app/taskbar`              | Pins of the taskbar and order of its icons    |
| `config/app/start-menu`           | Pins of the start menu, in order              |
| `config/app/windows-terminal`     | The quake console                             |

## Rules

- Bar with the font, colors, order of workspaces and texts of the `i3bar`
- Borders with the `client.focused` and `client.unfocused` colors of i3
- Gaps at 0 and square corners, the bar reserves its own space with `dockToEdge`
- Keys on `Win` like i3, never on `Alt`
- Sizes in pixels of the screen like on Linux, never tied to the scale of Windows
- The bar is Zebar, `yasb` was dropped, its tray clicks cannot be changed
- The Zebar tray stays although icons cannot be dragged onto the taskbar, the user closes Zebar to do that
- `Win+Shift+R` restarts komorebi and Zebar
- The order of the Zebar tray is `TRAY_ORDER` of `bar.js`, the one of the taskbar is `tray.json`, they are separate
- Zebar keeps the icon of a program that quit, `bar.js` asks each one every few seconds and drops the dead ones
- Tray icons open their window with the left click, the right click only opens the menu
- A program that runs as administrator ignores the clicks of the bar, `config/app/librehardwaremonitor/tray.py` sends its click from a task with those rights
- No window stays minimized, i3 has no minimizing, `config/app/komorebi/restore.py` restores them

## komorebi

- `AltSnap` drags windows with `Win` like `floating_modifier`, komorebi starts it
- The bar shows only the workspaces in use and the focused one, as i3 does
- GlazeWM was replaced, its catalog entry and config stay in the repo and no host lists it
- komorebi starts at login, its AutoHotkey script is linked into the Startup folder
- No split tree, `Win+H` and `Win+V` lay the whole workspace out as columns or rows
- A new window opens to the right, only `media` tabs them, through `tabs.py follow`
- An app that always opens on one workspace needs two entries, its `initial_workspace_rules` in `komorebi.win.json` and `WORKSPACES` of `komorebi.win.ahk`, so the focus follows it
- On `media` mpv has a stack of its own and the other windows share one
- `Win+Shift` with a direction moves like i3, through `tabs.py`, tabs included
  - `Win+Ctrl` is not used to move, with left and right it changes the virtual desktop, as in Windows
- It skips layered windows like VS Code without a `layered_applications` rule
- It cannot manage the window of a program that runs as administrator, it shows on every workspace
- `komorebi` ignores the dialogs of Windows, class `#32770`, Windows places them, a `manage` rule of an app wins over it
- `komorebi` ignores the games, `komorebi.win.ahk` moves them to the second virtual desktop, the `Path` rules of `ignore_rules` name the game libraries, a new library needs its own rule
- The focus follows the mouse with `masir`, `dmenu` takes it back to keep the keyboard
- `OBS` takes the screenshot of the games with `Win+Shift+i`, its settings are seeds in `config/app/obs-studio`, so a change to them only reaches a machine without the file
  - `screenshot-sound.lua` rings `bell-1.mp3` on each screenshot, the scene seeds load it
- `komorebi` leaves the other virtual desktops of Windows alone, it takes the one it starts on, and none when the registry has no `CurrentVirtualDesktop` yet, so `komorebi.win.ahk` keeps two and goes to the second and back before starting it
- A game that minimizes itself when its desktop is left is restored on the way back
- A game without a borderless mode runs in a window, `Win+F` removes its frame and fills the screen, no resolution change
- Outside the first virtual desktop the bar stays without its workspaces, `masir` stops and the keys of `komorebi.win.ahk` are the ones of Windows
- `masir` stops while a game has the focus, `komorebi.win.ahk` knows the games by the `Path` rules of `komorebi.win.json`
- `komorebi.win.ahk` loads `dmenu` at login with `--hidden`, so the first `Win+D` does not wait
- The border is the one of Windows, its own ends up behind Chrome
- Its stackbar only reserves the space, `config/app/komorebi/tabbar.py` draws the tabs like i3
