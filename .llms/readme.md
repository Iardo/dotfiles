# LLM Config

This folder is the one real copy of every rule, skill, and script that LLMs coding agents use in this repo.

## Why `.llms/`

Different tools look for this content in different places.
Keeping two separate copies would drift out of sync, so instead the other tools configuration folders are junctions (Windows) or symlinks (Linux/macOS) pointing back at this folder, and the root configurations are a symlink to `.llms/AGENTS.md`. Edit a file once, in here, and every tool sees the change.

## Folders

| Folder        | What it's for                                                                                        |
| ------------- | ---------------------------------------------------------------------------------------------------- |
| `commands/`   | Own commands, called with `/`                                                                        |
| `plans/`      | Plans written from the specs, see the spec driven development rules                                  |
| `rules/`      | Instructions loaded into every task automatically, any `.md` file here counts                        |
| `skills/`     | Reference docs an agent reads on demand, when a task touches the area it covers, see the table below |
| `specs/`      | Specs of the work to do, see the spec driven development rules                                       |
| `temps/`      | Temporary files that support a task                                                                  |
| `workflows/`  | Workflows of several steps                                                                           |

## Setup

After cloning this repo, run one of these once to create the links and the root `CLAUDE.md` link:

```bash
.llms/linkdirs.sh    # Linux/MacOS
.llms/linkdirs.bat   # Windows
```

Safe to re-run any time, for example if a link ever gets deleted by accident.

## Available Skills

| Skill                                         | What it covers                                                       |
| --------------------------------------------- | -------------------------------------------------------------------- |
| `.llms/skills/local-gotchas/SKILL.md`         | What already cost time here: commands, display and package traps     |
| `.llms/skills/local-installer/SKILL.md`       | The installer, the catalog, the host manifests and how to add an app |
| `.llms/skills/local-virtual-machine/SKILL.md` | How the emulator, the installer ISO and the golden image work        |
| `.llms/skills/local-windows-desktop/SKILL.md` | The Windows desktop, komorebi and the top bar, as a copy of i3       |
