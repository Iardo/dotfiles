# Mutagen

Keeps folders synced with the VPS servers, the `plans` and `specs` of the projects under `rootstack`, its Bruno collections and the backups.
The commands run on every local machine, the VPS only needs SSH.

## Layout

`~/specs-sync` mirrors the path of each project under `~/works/rootstack`, with the `plans` and `specs` of the project inside.
The other projects keep their plans and specs in their own repo, under `docs/`.

```
~/specs-sync                                            <-> root@iardo.dev:/home/ubuntu/specs
  .mutagen                                                  empty, tells that the folder is synced
  rootstack/software/knowledge.md
  rootstack/software/<path of the project>/plans
  rootstack/software/<path of the project>/specs
```

Each project gets symlinks to its folders, so the repo sees them as local ones.

```bash
ln -s ~/specs-sync/rootstack/software/app/plans ~/works/rootstack/software/app/docs/plans
ln -s ~/specs-sync/rootstack/software/app/specs ~/works/rootstack/software/app/docs/specs
```

## Session

There is one session for everything, created once on each machine.

```bash
mutagen sync create --name=specs-sync --sync-mode=two-way-resolved \
  ~/specs-sync root@iardo.dev:/home/ubuntu/specs
```

## Backup

`~/bckup-sync` has one folder per machine, each one with its own session.

```
~/bckup-sync/iardo-desktop-dev     <->   root@iardo.dev:/home/ubuntu/bckup
~/bckup-sync/iardo-vps-iardodev    <->   root@iardo.dev:/var/backups/srv-kube
~/bckup-sync/iardo-vps-iardolive   <->   root@iardo.live:/var/backups/srv-kube
~/bckup-sync/iardo-vps-iardoo      <->   root@iardoo.com:/var/backups/srv-kube
~/bckup-sync/iardo-vps-icelemonade <->   root@icelemonade.com:/var/backups/srv-kube
```

```bash
mutagen sync create --name=bckup-sync --sync-mode=two-way-resolved \
  ~/bckup-sync/iardo-desktop-dev root@iardo.dev:/home/ubuntu/bckup
mutagen sync create --name=bckup-sync-iardodev --sync-mode=two-way-resolved \
  ~/bckup-sync/iardo-vps-iardodev root@iardo.dev:/var/backups/srv-kube
mutagen sync create --name=bckup-sync-iardolive --sync-mode=two-way-resolved \
  ~/bckup-sync/iardo-vps-iardolive root@iardo.live:/var/backups/srv-kube
mutagen sync create --name=bckup-sync-iardoo --sync-mode=two-way-resolved \
  ~/bckup-sync/iardo-vps-iardoo root@iardoo.com:/var/backups/srv-kube
mutagen sync create --name=bckup-sync-icelemonade --sync-mode=two-way-resolved \
  ~/bckup-sync/iardo-vps-icelemonade root@icelemonade.com:/var/backups/srv-kube
```

- It keeps no history, a file deleted on one side is also deleted on the other.

## Bruno

`~/bruno-sync` mirrors the path of each project under `~/works`, and the collection of a project is the whole folder.
The project links it as `.bruno-sync`, only the projects that have a folder there get the link.

```
~/bruno-sync   <->   root@iardo.dev:/home/ubuntu/bruno
```

```bash
mutagen sync create --name=bruno-sync --sync-mode=two-way-resolved \
  ~/bruno-sync root@iardo.dev:/home/ubuntu/bruno
```

A new collection is made in `~/bruno-sync/<path under works>` first, never in the repo, and `bruno-sync apply` links it.

## New project

Only a project under `rootstack` needs this, the others keep `docs/plans` and `docs/specs` in git.
No new session is needed, only the folders and the symlinks, with the same path the repo has under `~/works`, `specs-sync apply` does it.

```bash
mkdir -p ~/specs-sync/<path under works>/plans ~/specs-sync/<path under works>/specs
ln -s ~/specs-sync/<path under works>/plans ~/works/<path under works>/docs/plans
ln -s ~/specs-sync/<path under works>/specs ~/works/<path under works>/docs/specs
```

## Notes

- `two-way-resolved` makes a change on one machine reach the others, and a conflict is won by the local copy.
- Deleting a symlink in a repo removes only the link, the synced folder is untouched.
- Deleting `~/specs-sync` does not delete the remote one, the session halts with `Halted due to root deletion`.
- `knowledge.md` sits in the client folder, outside every repo, so it is never committed.
- The links are hidden from git by the `.git/info/exclude` of each project, `specs-sync apply` writes it.
- The installer starts the daemon at login with the user service `mutagen.service`, `mutagen sync list` shows the state of each session.
- The ssh agent is `gcr-ssh-agent`, it only finds keys that sit directly in `~/.ssh`, so the keys are kept in `~/.ssh/host` and `static/scripts/ssh-link.py` links every file under it into `~/.ssh`.
- Run `ssh-link.py` again after adding a key, it never replaces a real file and removes the links whose key is gone.
- The first use of a key opens a window that asks for the passphrase, tick the box that unlocks it at login so the keyring keeps it.
