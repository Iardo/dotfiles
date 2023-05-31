# Install a new Windows machine

Use it after a clean install of Windows, nothing has to be installed before.

**Status:** the steps come from the code and its tests, the whole run has not been tried on a clean Windows.

## Install

1. Download the repo with [Download ZIP](https://github.com/Iardo/dotfiles/archive/refs/heads/main.zip) and extract it.
2. Double click `source\dotfiles-install\bootstrap.win.bat`, or run it with the host name.
3. Answer `y` to move the folder to `%USERPROFILE%\works\iardo\software\gitrepo\dotfiles`, a new window opens there.
4. Accept the administrator prompt, it is asked once.
5. Read the summary at the end, it lists what failed.

```bat
source\dotfiles-install\bootstrap.win.bat iardo-desktop-game-win
```

## Check

Run it from the folder of the repo, `plan` lists only what is still missing.

```bat
pymanager exec source\dotfiles-install\main.py plan
```

## Fix by symptom

| What you see                              | What to do                                                                        |
|-------------------------------------------|-----------------------------------------------------------------------------------|
| `winget` is not found                     | Update `App Installer` from the Microsoft Store and run the `.bat` again          |
| `Windows protected your PC`               | Open `More info` and pick `Run anyway`                                            |
| One app failed                            | Run `apply --app <name>`, the others are already in place                         |
| Windows is not activated                  | The installer only opens the activation page, activate it there                   |

```bat
pymanager exec source\dotfiles-install\main.py apply --app <name>
```

## A package keeps failing

`winget` fails when a publisher replaces an installer and the package is not updated yet.

- The installer already tries the older versions that `winget` has.
- A package can name a `fallback` with the official installer and its signer, see `wemod` in the catalog.
- Never skip the hash check of `winget`.

## Get the latest changes

Download the ZIP again and run its `.bat`.
The folder in use is renamed to `dotfiles.bak-<date>` and the new one takes its place.
Anything an app saved inside the old folder stays in the `.bak`, copy it before deleting.
