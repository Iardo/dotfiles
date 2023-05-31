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
| `config/app/windows-terminal`     | The quake console                             |

## Rules

- Bar with the font, colors, order of workspaces and texts of the `i3bar`
- Borders with the `client.focused` and `client.unfocused` colors of i3
- Gaps at 0 and square corners, the bar reserves its own space with `dockToEdge`
- Keys on `Win` like i3, never on `Alt`
- Sizes in pixels of the screen like on Linux, never tied to the scale of Windows
- The bar is Zebar, `yasb` was dropped, its tray clicks cannot be changed
- The Zebar tray stays although icons cannot be dragged onto the taskbar, the user closes Zebar to do that
- `Win+Shift+R` restarts komorebi and Zebar, which also clears the tray icons of programs that were killed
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
- On `media` mpv has a stack of its own and the other windows share one
- `Win+Shift` or `Win+Ctrl` with a direction moves like i3, through `tabs.py`, tabs included
- It skips layered windows like VS Code without a `layered_applications` rule
- The focus follows the mouse with `masir`, `dmenu` takes it back to keep the keyboard
- The border is the one of Windows, its own ends up behind Chrome
- Its stackbar only reserves the space, `config/app/komorebi/tabbar.py` draws the tabs like i3
