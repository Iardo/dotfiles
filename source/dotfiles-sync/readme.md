# Sync

Links a folder synced with the VPS into every project under `~/works`, at the same path the project has there, Mutagen does the mirroring, see `docs/guides/mutagen.md`.
Each kind of folder is a profile, and every profile has its own synced folder and its own links.

| Profile | Synced folder   | Projects                             | Links in the project                                            |
| ------- | --------------- | ------------------------------------ | --------------------------------------------------------------- |
| `backups` | `~/bckup-sync/iardo-desktop-dev/works` | only the ones with a folder in it | `database/backups` |
| `bruno` | `~/bruno-sync`  | only the ones with a folder in it    | `.bruno-sync`                                                   |
| `specs` | `~/specs-sync`  | only the ones under `rootstack`      | `docs/plans`, `docs/specs`, `temps`, `.llms/env.md` and `.llms/mem.md` |

## Commands

- `./main.py <profile> plan`: shows what is missing, and exits with 1 when something is.
- `./main.py <profile> apply`: does it, prints `done -> <path>` for each change it made and exits with 1 only when conflicts are left.

The shell functions `backups-sync`, `bruno-sync` and `specs-sync` run these with their profile.

## What it does for each project

A project is a folder under `~/works` that holds a `.git`, folders such as `node_modules` and `vendor` are not searched.

- The `bruno` and `backups` profiles never create anything in the synced folder, a project is part of it when you made its folder in `~/bruno-sync/<path>` or in the backups tree.
- `database/backups` is ignored globally by git, so the backup files never reach a repo.
- The `specs` profile only takes the projects under the folders of `includes`, `rootstack` for now, the rest keep `docs/plans` and `docs/specs` in git.
- It creates `plans`, `specs` and `temps` in `~/specs-sync` for each of them.
- The links of the old place, `.llms/plans`, `.llms/specs` and `.llms/temps`, are removed when they point at the synced folder.
- Each link is added to the `.git/info/exclude` of the project, so git never sees it.
- Links already made in a project that is no longer included stay as they are, delete them by hand once its specs are committed.
- It creates the folder that holds a link, like `.llms`, when it is missing.
- A link that is optional, like `.llms/env.md` or `.llms/mem.md`, is made only when its file exists in the synced folder, you place it there.

When the link is already a real folder, its files are moved into the synced folder first, merging the folders both sides have, and then it is replaced by the link.
A file that already exists on both sides is a conflict, and nothing of that link is touched.
A link that points somewhere else is a conflict too.

## Skipped

The projects in `skipped` of a profile, in `engine/globals/config.py`, are left out, the `specs` ones hold their own `.llms` in git.
The `specs` profile also leaves out the projects with `--temp` in the name of their folder, from `skipped_names`.
Everything under a folder named `_` is ignored too.

## Layout

- `engine/globals`: the profiles and the paths.
- `engine/sync`: finding the projects and planning the changes.
- `main.py`: the entry point.
- `tests`: unit tests, run them with `./run.py test` from the root of the repo.
