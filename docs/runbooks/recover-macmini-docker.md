# Recover Docker and Periphery on the Mac mini

Use it when `docker` does not answer, the Komodo Stack shows `DOWN` or the Server is unreachable.
Run everything on `iardo-macmini`, in a terminal or over SSH.

Colima gives the Docker engine and Periphery is the Komodo agent, both are LaunchDaemons that start at boot.

## Check

```sh
sudo launchctl print system/dev.colima | grep -E 'state|pid'
sudo launchctl print system/dev.komodo.periphery | grep -E 'state|pid'
docker ps
sudo lsof -iTCP:9120 -sTCP:LISTEN -nP
```

Both daemons must say `state = running` and port `9120` must be listening.

```sh
tail -n 30 /tmp/colima.log | perl -pe 's/((?:key|password|secret|token)\w*"?\s*[=:]\s*"?)[^\s",]+/$1***/ig'
tail -n 30 /tmp/periphery.log | perl -pe 's/((?:key|password|secret|token)\w*"?\s*[=:]\s*"?)[^\s",]+/$1***/ig'
```

## Fix by symptom

| What you see                                               | What to do                                                                       |
|------------------------------------------------------------|----------------------------------------------------------------------------------|
| `Bootstrap failed: 5: Input/output error`                  | It raced with `bootout`, wait a few seconds and run `bootstrap` again            |
| `Connection refused` on port `9120`                        | Periphery is not listening, read its log and restart it                          |
| `docker.sock: no such file or directory`                   | Colima is not running, read its log and restart it                               |
| Stack `DOWN` and images `Unknown` after a good Deploy      | Periphery cannot reach the socket, check `DOCKER_HOST` in its plist              |
| `permission denied` on `/etc/komodo/keys/periphery.key`    | `PERIPHERY_ROOT_DIRECTORY` is missing in its plist                               |

## Restart

Restarting Colima stops every container until it is up again.

```sh
sudo launchctl bootout system/dev.colima
sleep 3
sudo launchctl bootstrap system /Library/LaunchDaemons/dev.colima.plist
tail -f /tmp/colima.log
```

The log says `done` when Docker is ready.

```sh
sudo launchctl bootout system/dev.komodo.periphery
sleep 3
sudo launchctl bootstrap system /Library/LaunchDaemons/dev.komodo.periphery.plist
```

If `bootstrap` still fails, validate the file and set its owner and mode back.

```sh
plutil -lint /Library/LaunchDaemons/dev.colima.plist
sudo chown root:wheel /Library/LaunchDaemons/dev.colima.plist
sudo chmod 644 /Library/LaunchDaemons/dev.colima.plist
```

## Recreate the daemons

The installer writes both plists and reloads them when they change.
Set up the repo first with the steps of the [root readme](../../readme.md#setup), then:

```sh
python3 source/dotfiles-install/main.py plan --host iardo-macmini
python3 source/dotfiles-install/main.py apply --host iardo-macmini
```

- Not tried on the Mac yet, on 2026-12-27 it still runs the daemons created by hand.
- The first `apply` reloads both daemons, the containers stop until Colima is up again.
- The only difference with the daemons created by hand is where the Periphery binary is, `/usr/local/bin` becomes `~/.local/bin`.
  - The old binary stays, remove it once the new one works.
- The plist of the installer also sets 2 CPU, 4 GB of memory and 60 GB of disk, what Colima already had on 2026-12-27.

## Update Periphery

The version must be the same as the Komodo Core image.
With the daemons of the installer, change `version` in `source/dotfiles-install/catalog/app/periphery.yml`, remove `~/.local/bin/periphery` and run `apply`.

With the daemons created by hand, replace the binary and restart Periphery.
Set `VERSION` to the one of the Core.

```sh
VERSION=v2.3.2
curl -fsSL -o /tmp/periphery "https://github.com/moghtech/komodo/releases/download/$VERSION/periphery-apple"
chmod +x /tmp/periphery
sudo mv /tmp/periphery /usr/local/bin/periphery
periphery --version
```
