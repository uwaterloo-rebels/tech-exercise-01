<#
.SYNOPSIS
    Creates the repository directory structure defined in
    .engineering/architecture/02-application-architecture.md (section 2.4) and
    .engineering/architecture/03-data-architecture.md (section 3.3).
.DESCRIPTION
    Idempotent. Creates directories and empty placeholder files only
    (.gitkeep, src/__init__.py, tests/__init__.py). Never overwrites existing files.
    If DATA_RAW_DIR is set, the raw subdirectories are created under it instead of data/raw.
    Compatible with Windows PowerShell 5.1 and PowerShell 7.
.EXAMPLE
    .\setup_structure.ps1
.EXAMPLE
    .\setup_structure.ps1 -WhatIf
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param()

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

$root = $PSScriptRoot
if (-not $root) { $root = (Get-Location).Path }

$script:dirsCreated = 0
$script:dirsPresent = 0
$script:filesCreated = 0

function Resolve-RepoPath([string]$Path) {
    if ([System.IO.Path]::IsPathRooted($Path)) { return $Path }
    return (Join-Path $root $Path)
}

function New-RepoDirectory([string]$Path) {
    $full = Resolve-RepoPath $Path
    if (Test-Path -LiteralPath $full -PathType Container) {
        $script:dirsPresent++
        Write-Verbose "Exists: $full"
        return
    }
    if ($PSCmdlet.ShouldProcess($full, 'Create directory')) {
        New-Item -ItemType Directory -Force -Path $full | Out-Null
        Write-Host "Created directory: $full"
    }
    $script:dirsCreated++
}

function New-PlaceholderFile([string]$Path) {
    $full = Resolve-RepoPath $Path
    if (Test-Path -LiteralPath $full) {
        Write-Verbose "Exists, left untouched: $full"
        return
    }
    if ($PSCmdlet.ShouldProcess($full, 'Create empty file')) {
        # Zero-byte file: no BOM, no content.
        [System.IO.File]::WriteAllBytes($full, [byte[]]@())
        Write-Host "Created file: $full"
    }
    $script:filesCreated++
}

# Raw data location (section 3.3: relocatable via DATA_RAW_DIR)
$rawDir = 'data/raw'
if ($env:DATA_RAW_DIR) {
    $rawDir = $env:DATA_RAW_DIR
    Write-Host "DATA_RAW_DIR is set; raw data path: $rawDir"
} else {
    Write-Host "DATA_RAW_DIR not set; raw data path: $(Resolve-RepoPath $rawDir)"
}

$directories = @(
    'src',
    'tests',
    'tests/fixtures',
    'data',
    $rawDir,
    (Join-Path $rawDir 'changes'),
    (Join-Path $rawDir 'comments'),
    (Join-Path $rawDir 'robotcomments'),
    'data/processed',
    'data/processed/stats',
    'figures',
    'report',
    'report/cases',
    'report/generated',
    'ai-sessions'
)

foreach ($d in $directories) { New-RepoDirectory $d }

# Placeholders for tracked directories that would otherwise be empty (not under data/raw).
$gitkeepDirs = @(
    'tests/fixtures',
    'data/processed/stats',
    'figures',
    'report/cases',
    'report/generated',
    'ai-sessions'
)
foreach ($d in $gitkeepDirs) { New-PlaceholderFile (Join-Path $d '.gitkeep') }

New-PlaceholderFile 'src/__init__.py'
New-PlaceholderFile 'tests/__init__.py'

$prefix = ''
if ($WhatIfPreference) { $prefix = '(WhatIf) would be ' }
Write-Host ''
Write-Host 'Summary'
Write-Host ("  Directories ${prefix}created : {0}" -f $script:dirsCreated)
Write-Host ("  Directories already present : {0}" -f $script:dirsPresent)
Write-Host ("  Placeholder files ${prefix}created: {0}" -f $script:filesCreated)
