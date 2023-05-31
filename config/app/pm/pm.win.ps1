# The commands of https://github.com/Angelmmiguel/pm that are used on Linux, with its projects file.
# A project is a `name:path` line followed by a `/name` one.

$global:PM_FILE = Join-Path $HOME '.pm/projects'

function Get-PmProject {
    if (Test-Path $PM_FILE) {
        foreach ($line in Get-Content $PM_FILE) {
            if ($line -match '^([^#/][^:]*):(.+)$') { [pscustomobject]@{ Name = $Matches[1]; Path = $Matches[2] } }
        }
    }
}

function pm {
    param([string]$command, [string]$name)

    $project = Get-PmProject | Where-Object Name -eq $name
    switch ($command) {
        'add' {
            if (-not $name) {
                $name = Split-Path -Leaf $PWD.Path
                $project = Get-PmProject | Where-Object Name -eq $name
            }
            if ($project) { return "The project $name already exists" }
            New-Item -ItemType Directory -Force (Split-Path $PM_FILE) | Out-Null
            Add-Content $PM_FILE "${name}:$($PWD.ProviderPath)", "/$name"
        }
        'go' {
            if (-not $project) { return "The project $name does not exist" }
            Set-Location -LiteralPath $project.Path
        }
        'list' { Get-PmProject | Format-Table -AutoSize }
        'remove' {
            if (-not $project) { return "The project $name does not exist" }
            $kept = Get-Content $PM_FILE | Where-Object { $_ -ne "/$name" -and -not $_.StartsWith("${name}:") }
            Set-Content $PM_FILE $kept
        }
        default { 'usage: pm add [name] | go <name> | list | remove <name>' }
    }
}

function pma { pm add @args }
function pmg { param([string]$name) pm go $name }
function pml { pm list }
function pmrm { param([string]$name) pm remove $name }

Register-ArgumentCompleter -CommandName pmg, pmrm -ParameterName name -ScriptBlock {
    param($commandName, $parameterName, $word)
    (Get-PmProject).Name | Where-Object { $_ -like "$word*" }
}
