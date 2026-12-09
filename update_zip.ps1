# ==========================================================================
#  BangsongHelper updater WITHOUT git
#    update.bat runs this when git is not installed, or when this folder was
#    downloaded as a zip (Code -> Download ZIP) instead of "git clone".
#    - Asks GitHub for the newest version, downloads it as a zip and copies
#      the program files over this folder.
#    - KEEPS your settings: data\init.json is never overwritten, your game pairs
#      (data\game_map.txt) are merged with the new ones (yours win), and records,
#      Log, .venv and every other file the download does not contain stay as they are.
#    - Remembers the installed version in .update_version, so it downloads
#      only when something changed.
#    - Any failure only skips the update: the program still starts as before.
#  NOTE: keep this file ASCII only (Windows PowerShell 5.1 reads it as ANSI).
# ==========================================================================

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # the progress bar makes downloads very slow on PowerShell 5.1

$Repo = 'pandolien/BangsongHelper'
$Branch = 'main'
$Root = $PSScriptRoot
$Marker = Join-Path $Root '.update_version'
$Headers = @{ 'User-Agent' = 'BangsongHelper-updater' }

function Say([string]$Text) { Write-Host "[update] $Text" }

# Older Windows PowerShell does not turn TLS 1.2 on by itself, and GitHub needs it.
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch { }

# Files the download must never replace once they exist here (your settings).
$KeepIfExists = @('data\init.json', 'no_update.txt', '.update_version')

$TempDir = Join-Path ([IO.Path]::GetTempPath()) ("BangsongHelper_update_" + [Guid]::NewGuid().ToString('N'))

try {
    # 1) What is the newest version?
    try {
        $Info = Invoke-RestMethod -UseBasicParsing -TimeoutSec 20 -Headers $Headers -Uri "https://api.github.com/repos/$Repo/branches/$Branch"
        $NewSha = [string]$Info.commit.sha
    } catch {
        Say "Could not reach GitHub - skipping the update. ($($_.Exception.Message))"
        exit 1
    }
    if (-not $NewSha) {
        Say 'GitHub did not answer as expected - skipping the update.'
        exit 1
    }
    $NewShort = $NewSha.Substring(0, 7)

    $OldSha = ''
    if (Test-Path -LiteralPath $Marker) {
        $OldSha = ([IO.File]::ReadAllText($Marker)).Trim()
    }
    if ($OldSha -eq $NewSha) {
        Say 'Already up to date.'
        exit 0
    }

    # 2) Download and unpack the newest version into a temporary folder
    Say "Downloading the newest version ($NewShort) without git..."
    New-Item -ItemType Directory -Path $TempDir -Force | Out-Null
    $ZipPath = Join-Path $TempDir 'update.zip'
    Invoke-WebRequest -UseBasicParsing -TimeoutSec 120 -Headers $Headers -Uri "https://github.com/$Repo/archive/$NewSha.zip" -OutFile $ZipPath
    $Unpacked = Join-Path $TempDir 'files'
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $Unpacked -Force
    $Source = Get-ChildItem -LiteralPath $Unpacked -Directory | Select-Object -First 1
    if (-not $Source -or -not (Test-Path -LiteralPath (Join-Path $Source.FullName 'main.py'))) {
        Say 'The download looks broken - skipping the update.'
        exit 1
    }
    $SourceRoot = $Source.FullName.TrimEnd('\') + '\'

    # 3) Save a copy of your settings and game pairs first
    $InitPath = Join-Path $Root 'data\init.json'
    $MapPath = Join-Path $Root 'data\game_map.txt'
    $MapBackup = Join-Path $Root 'data\game_map.backup.txt'
    if (Test-Path -LiteralPath $InitPath) {
        Copy-Item -LiteralPath $InitPath -Destination (Join-Path $Root 'data\init.backup.json') -Force
    }
    $HadMap = Test-Path -LiteralPath $MapPath
    if ($HadMap) {
        Copy-Item -LiteralPath $MapPath -Destination $MapBackup -Force
    }

    # 4) Copy the new program files over this folder
    $Failed = 0
    foreach ($File in Get-ChildItem -LiteralPath $Source.FullName -Recurse -File -Force) {
        $Rel = $File.FullName.Substring($SourceRoot.Length)
        $Dest = Join-Path $Root $Rel
        if (($KeepIfExists -contains $Rel) -and (Test-Path -LiteralPath $Dest)) { continue }
        try {
            $DestDir = Split-Path -Parent $Dest
            if (-not (Test-Path -LiteralPath $DestDir)) {
                New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
            }
            Copy-Item -LiteralPath $File.FullName -Destination $Dest -Force
        } catch {
            $Failed++
            Say "Could not replace $Rel ($($_.Exception.Message))"
        }
    }

    # 5) Game pairs: new pairs from the update + the ones you made (yours win)
    if ($HadMap -and (Test-Path -LiteralPath $MapBackup)) {
        $Merged = $false
        $Helper = Join-Path $Root 'update_helper.py'
        $VenvPy = Join-Path $Root '.venv\Scripts\python.exe'
        try {
            if (Test-Path -LiteralPath $VenvPy) {
                & $VenvPy $Helper merge-game-map $MapBackup $MapPath
                $Merged = ($LASTEXITCODE -eq 0)
            } elseif (Get-Command py -ErrorAction SilentlyContinue) {
                & py -3 $Helper merge-game-map $MapBackup $MapPath 2>$null | Out-Null
                $Merged = ($LASTEXITCODE -eq 0)
            }
        } catch { $Merged = $false }
        if (-not $Merged) {
            Copy-Item -LiteralPath $MapBackup -Destination $MapPath -Force
        }
    }

    if ($Failed -gt 0) {
        Say "The update was not finished ($Failed files could not be replaced). It will try again next time. Your settings are safe."
        exit 1
    }

    # 6) Remember the version, so the next start does not download again
    [IO.File]::WriteAllText($Marker, $NewSha)
    if ($OldSha) {
        Say "Updated: $($OldSha.Substring(0, [Math]::Min(7, $OldSha.Length))) to $NewShort"
    } else {
        Say "Updated to $NewShort"
    }
    exit 0
} catch {
    Say "The update failed - the program will keep working as before. Your settings are safe. ($($_.Exception.Message))"
    exit 1
} finally {
    if (Test-Path -LiteralPath $TempDir) {
        Remove-Item -LiteralPath $TempDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
