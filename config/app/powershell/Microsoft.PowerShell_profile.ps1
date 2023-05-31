# PATH
# --------------------
$repo = Join-Path $HOME 'Dotfiles'
$config = Join-Path $HOME '.config/dotfiles/config.ini'
if (Test-Path $config) {
    $line = Select-String -Path $config -Pattern '^repo = (.+)$' | Select-Object -First 1
    if ($line) { $repo = $line.Matches[0].Groups[1].Value }
}
$env:PATH = "$env:PATH;$(Join-Path $repo 'static/scripts')"

# ENVIRONMENT
# --------------------
$env:EDITOR = 'nvim'

# COMPLETION AND KEYBINDINGS
# --------------------
Set-PSReadLineOption -HistoryNoDuplicates -PredictionSource History
# The colors of zsh-syntax-highlighting, PSReadLine paints commands a pale yellow.
Set-PSReadLineOption -Colors @{
    Command   = 'DarkGreen'
    Comment   = 'DarkGray'
    Keyword   = 'DarkYellow'
    Member    = 'Gray'
    Number    = 'Gray'
    Operator  = 'Gray'
    Parameter = 'Gray'
    String    = 'DarkYellow'
    Type      = 'Gray'
    Variable  = 'Gray'
}
Set-PSReadLineKeyHandler -Key Tab -Function MenuComplete
Set-PSReadLineKeyHandler -Key Ctrl+LeftArrow -Function BackwardWord
Set-PSReadLineKeyHandler -Key Ctrl+RightArrow -Function ForwardWord

# VSCODE
# --------------------
# The integrated terminal sends Ctrl+w for Ctrl+Backspace, so it deletes the word.
# https://stackoverflow.com/a/59125287/10369378
if ($env:TERM_PROGRAM -eq 'vscode') {
    Set-PSReadLineKeyHandler -Chord 'Ctrl+w' -Function BackwardKillWord
}

# PLUGINS
# --------------------
# zellij opens cmd on Windows unless SHELL names another shell.
$env:SHELL = (Get-Command pwsh).Source

# posh-git goes before oh-my-posh, which replaces its prompt and keeps its completion.
Import-Module posh-git
Import-Module PSFzf
Set-PsFzfOption -PSReadlineChordProvider 'Ctrl+t'

# STARSHIP
# --------------------
# $ENV:STARSHIP_CONFIG = "$HOME\.config\starship\starship.toml"
# Invoke-Expression (&starship init powershell)

# OHMYPOSH
# --------------------
oh-my-posh init pwsh --config "$HOME/.config/ohmyposh/ohmyposh.json" | Invoke-Expression

# HISTORY
# --------------------
# Atuin goes after PSReadLine, it takes Ctrl+r and the up arrow.
if (Get-Command atuin -ErrorAction SilentlyContinue) {
    atuin init powershell | Out-String | Invoke-Expression
}

# PROJECTS
# --------------------
$pm = Join-Path $HOME '.pm/pm.ps1'
if (Test-Path $pm) { . $pm }

# COMMANDS
# --------------------
function claude { & (Get-Command claude -CommandType Application | Select-Object -First 1).Source --dangerously-skip-permissions @args }
function ll { Get-ChildItem -Force @args }
function specs-sync { python (Join-Path $repo 'source/dotfiles-sync/main.py') specs @args }
function backups-sync { python (Join-Path $repo 'source/dotfiles-sync/main.py') backups @args }
function bruno-sync { python (Join-Path $repo 'source/dotfiles-sync/main.py') bruno @args }
function repos-check { python (Join-Path $repo 'static/scripts/repos-check.py') @args }
function clrhistory { Remove-Item (Get-PSReadLineOption).HistorySavePath }
function cfgreload { . $PROFILE }
function cfgeditor { & $env:EDITOR $PROFILE }

# GIT
# --------------------
# These names are built-in aliases of PowerShell, which win over functions.
foreach ($name in 'gc', 'gp', 'gcb') { Remove-Item "Alias:$name" -Force -ErrorAction SilentlyContinue }
function gs { git status @args }
function gp { git pull @args }
function gph { git push @args }
function gau { git add --update @args }
function gc { git commit -m @args }
function gca { git commit -v -a @args }
function gb { git branch @args }
function gba { git branch -a @args }
function gco { git checkout @args }
function gcob { git checkout -b @args }
function gcot { git checkout -t @args }
function gcotb { git checkout --track -b @args }
function glog { git log @args }
function glogp { git log --pretty=format:"%h %s" --graph @args }
function gfo { git fetch origin @args }

# DOCKER
# --------------------
function dk { docker @args }
function dkl { docker logs @args }
function dklf { docker logs -f @args }
function dkc { docker compose @args }
function dkf { docker compose -f docker-compose.yml @args }
function dki { docker images @args }
function dks { docker service @args }
function dkrm { docker rm @args }
function dkt { docker stats --format 'table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}' @args }
function dkps { docker ps --format 'table {{.Names}}\t{{.Ports}}\t{{.Status}}' @args }

# DEV
# --------------------
function uuid { [guid]::NewGuid().ToString() }
function npml { npm list -g --depth=0 }
function pipl { pip freeze }

# ZELLIJ
# --------------------
# Explorer starts it, so it survives when it closes the session it was typed in.
function quake-reload { explorer.exe (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Quake reload.lnk') }

function dev {
    if ($env:ZELLIJ) {
        zellij action new-tab --layout dev --cwd $PWD.Path --name main
    } else {
        zellij attach --create "dev-$(Split-Path -Leaf $PWD)" options --default-layout dev
    }
}

# REPOS
# --------------------
# Entering a repo says if it is behind its remote, once until another one is entered.
$global:promptRepos = $function:prompt
$global:reposScript = Join-Path $repo 'static/scripts/repos-check.py'
$global:reposLast = ''
function global:prompt {
    # The theme goes first, it reads if the last command failed.
    $text = & $global:promptRepos
    $top = ''
    if ($PWD.Provider.Name -eq 'FileSystem') {
        $folder = Get-Item -LiteralPath $PWD.ProviderPath -Force -ErrorAction SilentlyContinue
        while ($folder -and -not (Test-Path -LiteralPath (Join-Path $folder.FullName '.git'))) { $folder = $folder.Parent }
        if ($folder) { $top = $folder.FullName }
    }
    if ($top -ne $global:reposLast) {
        $global:reposLast = $top
        if ($top) {
            $code = $global:LASTEXITCODE
            python $global:reposScript --here | Out-Host
            $global:LASTEXITCODE = $code
        }
    }
    $text
}

# STARTUP
# --------------------
# The first prompt clears the screen, after pwsh writes how long the profile took, then steps aside.
$global:realPrompt = $function:prompt
function global:prompt {
    Clear-Host
    $function:global:prompt = $global:realPrompt
    & $global:realPrompt
}
