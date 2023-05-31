# Release

Gives the repo a version and publishes it on GitHub, with the installer ISO attached.
It needs `gh` (declared as `dev/gh`) and a one time `gh auth login`.

## Where the version lives

- `version` at the repo root: the current version as `MAJOR.MINOR.PATCH`, nothing else, pre-release suffixes are not supported.
- `CHANGELOG.md` at the repo root: one `## [<version>] - <date>` section per release, newest first, under `## [Unreleased]`.
- The git tag is `v<version>`, and the release is created on that tag.

## Commands

- `./main.py show`: print the current version.
- `./main.py bump major|minor|patch`: raise `version` and add an empty `## [<version>] - <date>` section to `CHANGELOG.md`.
- `./main.py draft`: check, build the ISO and create a draft release with it, it never tags and never pushes.

`draft` accepts `--dry-run` to run the checks and print the commands without changing anything, and `--yes` to skip the question.

## A release

Every git step is yours, the tool only builds the ISO and talks to GitHub once everything is already pushed.

1. Write what changed in `CHANGELOG.md`, after `bump` for a new version, the first version is already `1.0.0`.
2. Commit `version` and `CHANGELOG.md`, and push the branch.
3. Tag the commit and push the tag: `git tag -a v1.0.0 -m v1.0.0` and `git push origin v1.0.0`.
4. `./main.py draft --dry-run`, then `./main.py draft`.
5. Open the draft on GitHub, check the title, the notes and the ISO, and press Publish. `gh release edit v1.0.0 --repo Iardo/dotfiles --draft=false` does the same.

`draft` stops before doing anything when the working tree has changes, the branch is not `main`, commits are not pushed, the tag is missing, not pushed or not on the current commit, the changelog has no text for the version, the release already exists, or `gh` is not logged in.
The ISO is built from the working tree, so the clean tree check and the tag on the current commit are what make it match the tagged version.
Until you press Publish the release is private and nobody can download it.

## What the release has

- The title is the version, like `v1.0.0`.
- The notes are a `Changelog` section with the text of that version.
- The assets are `fedora-installer.iso` and the source as zip and tar.gz, which GitHub adds to every tag by itself.

The unattended ISO is never published, it has the user `admin` with the password `admin`.

## When something went wrong

- Before pressing Publish: edit the draft, replace an asset, or delete it with `gh release delete v1.0.0 --repo Iardo/dotfiles`, nothing public happened.
- After publishing: a release can be edited, turned back into a draft with `gh release edit v1.0.0 --repo Iardo/dotfiles --draft=true`, or deleted. Deleting it keeps the tag.
- Do not move or recreate a tag that was public, whoever fetched it keeps the old one. Fix it with a new version, `bump patch`.
- Pushed commits are fixed with a new commit, not by rewriting history of a public repo.

## Layout

- `engine/globals`: the paths of the files it reads.
- `engine/notes`: reads a version section from the changelog and adds an empty one.
- `engine/publish`: the checks and the steps of a release, and the only place that runs commands.
- `engine/version`: reads, compares and raises versions.
- `main.py`: the entry point.
- `tests`: unit tests in `unit`, run them with `./run.py test` from the root of the repo.
