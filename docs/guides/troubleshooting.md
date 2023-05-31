# Troubleshooting

## The file open dialog opens huge or in a wrong place

GTK remembers the last size and position of the file chooser, and a bad value is kept for every later dialog.
Reset it and open the dialog again:

```bash
gsettings reset org.gtk.Settings.FileChooser window-size
gsettings reset org.gtk.Settings.FileChooser window-position
```

The keys exist on this machine, and they hold a normal size today.
The fix has not been tested against a real huge dialog, so check it the first time it happens.

## New windows do not open after the machine name changed

X ties its authorization to the machine name, so a session that was open during the change cannot open new windows.
Log out and in again, or reboot.
