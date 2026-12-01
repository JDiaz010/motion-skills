<#
  Archive production — one-time setup of the Windows render PC (AMD Radeon, HIP).
  Run in PowerShell (not as Administrator unless winget asks):  powershell -ExecutionPolicy Bypass -File tools\windows\setup.ps1

  What it does (and nothing else):
    1. Checks Windows, the GPU and the AMD driver version (prints them; does not change drivers).
    2. Installs pinned-by-ID tools with winget: Git, Node.js 22 LTS, Python 3.12, FFmpeg, rclone.
       Installed versions are written to C:\Archive\versions.lock.txt.
    3. Downloads Blender 5.2.5 (the exact version the cloud uses: bpy 5.2.5) from download.blender.org and
       VERIFIES its SHA-256 against blender.org's published checksum before extracting.
    4. Creates a Python venv with the pinned packages used by post/QA/audio (numpy 2.5.5, Pillow 13.0.0).
    5. Installs cmudict 1.1.3 into Blender's bundled Python (needed to BUILD shots locally).
    6. Clones the project repository (you sign in to GitHub in the browser; no token is stored by this script).
  It never asks for or stores API keys. Storage credentials (rclone) are configured interactively, by you, later.
#>
param(
  [string]$Root = "C:\Archive",
  [string]$Repo = "https://github.com/JDiaz010/motion-skills.git",
  [string]$Branch = "claude/archive-003-before-santa",
  [string]$BlenderVersion = "5.2.5"
)
$ErrorActionPreference = "Stop"
function Step($m) { Write-Host "`n==> $m" -ForegroundColor Cyan }

Step "System check"
$os = Get-CimInstance Win32_OperatingSystem
Write-Host "Windows: $($os.Caption) $($os.Version)"
Get-CimInstance Win32_VideoController | ForEach-Object { Write-Host "GPU: $($_.Name)  driver $($_.DriverVersion)" }
Write-Host "Tip: keep the AMD Software: Adrenalin Edition driver current (recommended WHQL build) for HIP and HIP RT."
New-Item -ItemType Directory -Force -Path $Root, "$Root\tools" | Out-Null

Step "Tools via winget (IDs are exact; versions recorded to versions.lock.txt)"
$pkgs = @("Git.Git", "OpenJS.NodeJS.LTS", "Python.Python.3.12", "Gyan.FFmpeg", "Rclone.Rclone")
foreach ($p in $pkgs) {
  winget install --id $p -e --accept-package-agreements --accept-source-agreements --silent | Out-Host
}
$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
$lock = foreach ($p in $pkgs) { (winget list --id $p -e | Select-Object -Last 1) }
$lock | Set-Content "$Root\versions.lock.txt"

Step "Blender $BlenderVersion (verified download)"
$mm = ($BlenderVersion -split "\.")[0..1] -join "."
$zipName = "blender-$BlenderVersion-windows-x64.zip"
$base = "https://download.blender.org/release/Blender$mm"
$zip = "$Root\tools\$zipName"
$bdir = "$Root\tools\blender-$BlenderVersion-windows-x64"
if (-not (Test-Path "$bdir\blender.exe")) {
  Invoke-WebRequest "$base/$zipName" -OutFile $zip
  $sums = (Invoke-WebRequest "$base/blender-$BlenderVersion.sha256").Content
  $expected = ($sums -split "`n" | Where-Object { $_ -match [regex]::Escape($zipName) }) -split "\s+" | Select-Object -First 1
  $actual = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
  if (-not $expected -or $actual -ne $expected.ToLower()) { throw "Blender checksum mismatch ($actual vs $expected). Not extracting." }
  Write-Host "SHA-256 OK: $actual"
  Expand-Archive $zip -DestinationPath "$Root\tools" -Force
}
& "$bdir\blender.exe" --version | Select-Object -First 1 | Out-Host

Step "Python venv for post / QA / audio (pinned)"
if (-not (Test-Path "$Root\venv\Scripts\python.exe")) { py -3.12 -m venv "$Root\venv" }
& "$Root\venv\Scripts\python.exe" -m pip install --upgrade pip | Out-Null
& "$Root\venv\Scripts\python.exe" -m pip install numpy==2.5.5 pillow==13.0.0 fonttools==4.69.1 brotli==1.2.1 | Out-Host

Step "cmudict into Blender's Python (local shot builds)"
$bpy = Get-ChildItem "$bdir\*\python\bin\python.exe" | Select-Object -First 1
& $bpy.FullName -m pip install cmudict==1.1.3 | Out-Host

Step "Project repository"
if (-not (Test-Path "$Root\motion-skills\.git")) {
  git clone $Repo "$Root\motion-skills"      # Git Credential Manager opens a browser sign-in; no token in this script
}
git -C "$Root\motion-skills" fetch origin $Branch
git -C "$Root\motion-skills" checkout $Branch
Get-ChildItem "$Root\motion-skills\videos" -Directory | Where-Object { Test-Path "$($_.FullName)\package-lock.json" } | ForEach-Object {
  Write-Host "npm ci in $($_.Name)"; Push-Location $_.FullName; npm ci; Pop-Location
}

Step "CC0 instrument samples for the score (VSCO 2 CE + VCSL, ~630 MB; licence re-checked on fetch)"
& "$Root\venv\Scripts\python.exe" "$Root\motion-skills\production\assets\asset_tool.py" fetch-samples

Step "Config"
@"
`$Archive = @{
  Root    = '$Root'
  Repo    = '$Root\motion-skills'
  Blender = '$bdir\blender.exe'
  Python  = '$Root\venv\Scripts\python.exe'
  Remote  = 'archive:'            # rclone remote name (optional backup; configure with: rclone config)
}
"@ | Set-Content "$Root\archive.config.ps1"
Write-Host "`nDone. Next: run  tools\windows\archive.ps1 bench  to measure your GPU, then  archive.ps1 render <episode>."
Write-Host "Mobile control: in this folder run  claude remote-control  (or add the folder in Claude Desktop > Settings > Claude Code > Remote Control)."
