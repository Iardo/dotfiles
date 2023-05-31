# Publish a release

Use it to give the repo a version and publish it on GitHub with the installer ISO.
The [release readme](../../source/dotfiles-release/readme.md) explains each command and check.

It needs `gh`, logged in with `gh auth login`.

## Publish

Replace `X.Y.Z` with the version.

1. Raise the version with `source/dotfiles-release/main.py bump patch`, or `minor` or `major`.
2. Write what changed in `CHANGELOG.md`.
3. Commit `version` and `CHANGELOG.md`, and push `main`.
4. Tag and push the tag.
5. Check with `draft --dry-run`, then create the draft.
6. Review the title, the notes and the ISO on GitHub, and press `Publish`.

```sh
git tag -a vX.Y.Z -m vX.Y.Z
git push origin vX.Y.Z
source/dotfiles-release/main.py draft --dry-run
source/dotfiles-release/main.py draft
```

## Undo

| When               | What to do                                                                   |
|--------------------|------------------------------------------------------------------------------|
| After `Publish`    | Fix it with a new version, never move or recreate a tag that was public      |
| Before `Publish`   | Delete the draft with the command below, nothing public happened             |

```sh
gh release delete vX.Y.Z --repo Iardo/dotfiles
```
