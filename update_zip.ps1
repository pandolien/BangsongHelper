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
#    - Written to also run on old Windows PowerShell (2.0 / 3.0 / 4.0):
#      no Invoke-WebRequest, no Expand-Archive, no ConvertFrom-Json needed.
#  NOTE: keep this file ASCII only (Windows PowerShell 5.1 reads it as ANSI).
# ==========================================================================

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'   # the progress bar makes downloads very slow on PowerShell 5.1

$Repo = 'pandolien/BangsongHelper'
$Branch = 'main'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path   # $PSScriptRoot does not exist on PowerShell 2.0
$Marker = Join-Path $Root '.update_version'

function Say([string]$Text) { Write-Host "[update] $Text" }

# Older Windows PowerShell does not turn TLS 1.2 on by itself, and GitHub needs it.
# 3072 = Tls12, written as a number because old .NET does not know the name.
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]3072
} catch {
    try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]3072 } catch { }
}

function New-Client {
    $Client = New-Object Net.WebClient
    $Client.Headers.Add('User-Agent', 'BangsongHelper-updater')
    $Client.Encoding = [Text.Encoding]::UTF8
    return $Client
}

# Unzip: Expand-Archive (PowerShell 5+) or the Windows Explorer zip support (older Windows).
function Expand-Zip([string]$ZipFile, [string]$Dest) {
    New-Item -ItemType Directory -Path $Dest -Force | Out-Null
    if (Get-Command Expand-Archive -ErrorAction SilentlyContinue) {
        Expand-Archive -LiteralPath $ZipFile -DestinationPath $Dest -Force
        return
    }
    $Shell = New-Object -ComObject Shell.Application
    $Zip = $Shell.NameSpace($ZipFile)
    $Target = $Shell.NameSpace($Dest)
    if (-not $Zip -or -not $Target) { throw 'Windows could not open the zip file.' }
    # 4 = no progress window, 16 = yes to all, 512 = no new-folder prompt, 1024 = no error UI
    $Target.CopyHere($Zip.Items(), 1556)
    # CopyHere runs in the background: wait until the files stop growing (up to 3 minutes)
    $Last = -1
    for ($i = 0; $i -lt 180; $i++) {
        Start-Sleep -Seconds 1
        $Count = @(Get-ChildItem -LiteralPath $Dest -Recurse -Force -ErrorAction SilentlyContinue).Count
        if ($Count -gt 0 -and $Count -eq $Last) { return }
        $Last = $Count
    }
}

# Files the download must never replace once they exist here (your settings).
$KeepIfExists = @('data\init.json', 'no_update.txt', '.update_version')

$TempDir = Join-Path ([IO.Path]::GetTempPath()) ("BangsongHelper_update_" + [Guid]::NewGuid().ToString('N'))

try {
    # 1) What is the newest version?
    $NewSha = ''
    try {
        $Json = (New-Client).DownloadString("https://api.github.com/repos/$Repo/branches/$Branch")
        # The first "sha" in the answer is the newest commit of the branch
        $Found = [regex]::Match($Json, '"sha"\s*:\s*"([0-9a-f]{40})"')
        if ($Found.Success) { $NewSha = $Found.Groups[1].Value }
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
    (New-Client).DownloadFile("https://github.com/$Repo/archive/$NewSha.zip", $ZipPath)
    $Unpacked = Join-Path $TempDir 'files'
    Expand-Zip $ZipPath $Unpacked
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
