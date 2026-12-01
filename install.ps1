#Requires -Version 5.1
<#
.SYNOPSIS
    Installs omnicli on Windows.

.DESCRIPTION
    Copies omnicli.py and its catalog into a per-user directory, creates a
    launcher, and adds that directory to the user PATH. Python 3.9+ is required.

.PARAMETER Prefix
    Installation directory. Default: %LOCALAPPDATA%\omnicli

.PARAMETER Uninstall
    Remove the installation and the PATH entry.

.PARAMETER NoCompletion
    Do not write the PowerShell completion helper.

.PARAMETER NoPath
    Do not modify the user PATH.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\install.ps1

.EXAMPLE
    .\install.ps1 -Prefix C:\Tools\omnicli
#>
[CmdletBinding()]
param(
    [string]$Prefix = (Join-Path $env:LOCALAPPDATA "omnicli"),
    [switch]$Uninstall,
    [switch]$NoCompletion,
    [switch]$NoPath
)

$ErrorActionPreference = "Stop"
$Prog = "omnicli"
$Version = "1.0.0"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

function Write-Ok([string]$Message) { Write-Host "OK  " -ForegroundColor Green -NoNewline; Write-Host $Message }
function Write-Note([string]$Message) { Write-Host $Message -ForegroundColor DarkGray }
function Write-Warn([string]$Message) { Write-Host "!!  " -ForegroundColor Yellow -NoNewline; Write-Host $Message }
function Fail([string]$Message) { Write-Host "ERR " -ForegroundColor Red -NoNewline; Write-Host $Message; exit 1 }

if ($env:OS -ne "Windows_NT") {
    Fail "this installer is for Windows; use ./install.sh on Ubuntu or Kali Linux"
}

if ([string]::IsNullOrWhiteSpace($Prefix)) {
    Fail "no installation directory could be determined"
}
$Prefix = [System.IO.Path]::GetFullPath($Prefix)

function Get-PathParts([string]$Value) {
    @($Value -split ";" | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
}

function Remove-FromUserPath([string]$Directory) {
    $current = [Environment]::GetEnvironmentVariable("Path", "User")
    $parts = Get-PathParts $current | Where-Object { $_ -ne $Directory }
    [Environment]::SetEnvironmentVariable("Path", ($parts -join ";"), "User")
}

if ($Uninstall) {
    if ((Split-Path -Leaf $Prefix) -ne "omnicli") {
        Fail "refusing to remove '$Prefix': the directory name must be 'omnicli'"
    }
    if (Test-Path -LiteralPath $Prefix) {
        Remove-Item -LiteralPath $Prefix -Recurse -Force
    }
    if (-not $NoPath) {
        Remove-FromUserPath $Prefix
    }
    Write-Ok "removed $Prog from $Prefix"
    Write-Note "open a new terminal to refresh PATH"
    exit 0
}

$required = @("omnicli.py", "catalog.psv", "bundles.psv")
foreach ($name in $required) {
    if (-not (Test-Path -LiteralPath (Join-Path $ScriptDir $name))) {
        Fail "$name not found next to install.ps1"
    }
}

function Find-Python {
    $candidates = @()
    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) {
        $candidates += [pscustomobject]@{ Path = $py.Source; Args = @("-3") }
    }
    foreach ($name in @("python.exe", "python3.exe")) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) {
            $candidates += [pscustomobject]@{ Path = $cmd.Source; Args = @() }
        }
    }
    foreach ($candidate in $candidates) {
        try {
            $versionArgs = @($candidate.Args) + @("-c", "import sys; print('%d.%d' % sys.version_info[:2])")
            $versionText = & $candidate.Path @versionArgs 2>$null
            if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($versionText)) {
                continue
            }
            $versionText = ($versionText | Select-Object -First 1).Trim()
            if ([version]$versionText -ge [version]"3.9") {
                return [pscustomobject]@{
                    Path = $candidate.Path
                    Args = $candidate.Args
                    Version = $versionText
                }
            }
        } catch {
            continue
        }
    }
    return $null
}

$python = $null
if ($env:OMNICLI_PYTHON) {
    if (-not (Test-Path -LiteralPath $env:OMNICLI_PYTHON)) {
        Fail "OMNICLI_PYTHON does not exist: $env:OMNICLI_PYTHON"
    }
    $python = [pscustomobject]@{ Path = $env:OMNICLI_PYTHON; Args = @(); Version = "custom" }
} else {
    $python = Find-Python
}
if (-not $python) {
    Fail "Python 3.9+ was not found. Install it from https://www.python.org/downloads/windows/ (check 'Add python.exe to PATH'), or set OMNICLI_PYTHON."
}

New-Item -ItemType Directory -Path $Prefix -Force | Out-Null
foreach ($name in $required) {
    Copy-Item -LiteralPath (Join-Path $ScriptDir $name) -Destination (Join-Path $Prefix $name) -Force
}

$launcherPath = Join-Path $Prefix "omnicli.cmd"
$pythonArgs = ($python.Args -join " ")
$launcher = "@`"$($python.Path)`" $pythonArgs `"%~dp0omnicli.py`" %*`r`n"
Set-Content -LiteralPath $launcherPath -Value $launcher -Encoding ASCII

if (-not $NoCompletion) {
    $completionPath = Join-Path $Prefix "omnicli-completion.ps1"
    $completion = @'
# PowerShell completion for omnicli. Dot-source this file from $PROFILE:
#   . "$env:LOCALAPPDATA\omnicli\omnicli-completion.ps1"
Register-ArgumentCompleter -Native -CommandName omnicli -ScriptBlock {
    param($wordToComplete, $commandAst, $cursorPosition)
    $commands = @(
        "search", "list", "categories", "info", "install", "remove", "update",
        "upgrade", "installed", "bundles", "bundle", "doctor", "stats",
        "export", "verify", "completion"
    )
    $common = @(
        "--platform", "--source", "--color", "--json", "-h", "--help"
    )
    $tokens = $commandAst.CommandElements | ForEach-Object { $_.ToString() }
    $candidates = @()
    if ($tokens.Count -le 2) {
        $candidates = $commands + $common
    } else {
        switch ($tokens[1]) {
            { $_ -in @("install", "info", "remove") } {
                $candidates = (& omnicli list --ids 2>$null) + $common
            }
            "bundle" {
                $candidates = (& omnicli bundles --ids 2>$null) + $common
            }
            "completion" {
                $candidates = @("bash", "zsh", "fish")
            }
            default {
                $candidates = $common
            }
        }
    }
    $candidates |
        Where-Object { $_ -like "$wordToComplete*" } |
        ForEach-Object {
            [System.Management.Automation.CompletionResult]::new($_, $_, "ParameterValue", $_)
        }
}
'@
    Set-Content -LiteralPath $completionPath -Value $completion -Encoding UTF8
}

if (-not $NoPath) {
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $parts = Get-PathParts $userPath
    if ($parts -notcontains $Prefix) {
        $newPath = (($parts + $Prefix) -join ";")
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
    }
    if ((Get-PathParts $env:Path) -notcontains $Prefix) {
        $env:Path = "$Prefix;$env:Path"
    }
}

$pythonArgsList = @($python.Args) + @((Join-Path $Prefix "omnicli.py"), "--version")
$installedVersion = & $python.Path @pythonArgsList 2>$null
if ($LASTEXITCODE -ne 0) {
    Fail "the installed launcher could not run"
}

$verifyArgs = @($python.Args) + @((Join-Path $Prefix "omnicli.py"), "verify")
& $python.Path @verifyArgs | Out-Null
if ($LASTEXITCODE -ne 0) {
    Fail "the installed catalog failed verification"
}

Write-Ok "installed $Prog $Version"
Write-Host "  launcher   $launcherPath"
Write-Host "  catalog    $Prefix"
Write-Host "  python     $($python.Path) (version $($python.Version))"

if (-not $NoPath) {
    Write-Note "PATH updated for new terminals; this terminal was updated too."
}
if (-not $NoCompletion) {
    Write-Note "optional completion: add this to your PowerShell profile:"
    Write-Note "  . `"$Prefix\omnicli-completion.ps1`""
}
Write-Host ""
Write-Host "Try:" -ForegroundColor Magenta
Write-Host "  omnicli search subdomain"
Write-Host "  omnicli info nuclei"
Write-Host "  omnicli install nmap wireshark --platform windows -n"
Write-Host "  omnicli bundle starter --platform windows -n"
Write-Host "  omnicli doctor --platform windows"
