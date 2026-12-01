<#
  Archive production — local render PC commands (Windows, AMD HIP). Everything is resumable: re-run the same
  command after a crash, reboot or driver reset and it continues from the first unfinished frame / chunk.

  tools\windows\archive.ps1 sync                         # git pull (code, plate data, docs) — fast-forward only
  tools\windows\archive.ps1 build   <episode> [shot|all] [-Res 1080x1920]   # build scene .blend files locally
  tools\windows\archive.ps1 render  <episode> [shot|all] [-Device HIP] [-NoRT] [-Profile file.json]
  tools\windows\archive.ps1 status  <episode>            # per-shot progress, next frame, s/frame, failures
  tools\windows\archive.ps1 post    <episode>            # haze + bloom (skips up-to-date frames)
  tools\windows\archive.ps1 assemble <episode> [-Out final\file.mp4]   # chunked Remotion + FFmpeg (recoverable)
  tools\windows\archive.ps1 bench   <episode>            # time/quality: CPU vs HIP vs HIP RT vs EEVEE
  tools\windows\archive.ps1 backup  <episode>            # optional: rclone copy frames + finals to storage
  <episode> is a folder under videos\, e.g. archive-003-before-santa
#>
param(
  [Parameter(Position = 0, Mandatory = $true)][ValidateSet("sync", "build", "render", "status", "post", "assemble", "bench", "backup")][string]$Cmd,
  [Parameter(Position = 1)][string]$Episode,
  [Parameter(Position = 2)][string]$Shot = "all",
  [string]$Res = "1080x1920",
  [string]$Device = "HIP",
  [switch]$NoRT,
  [string]$Profile,
  [string]$Out,
  [int]$Retries = 3
)
$ErrorActionPreference = "Stop"
. "C:\Archive\archive.config.ps1"
$R = $Archive.Repo
$EP = if ($Episode) { Join-Path $R "videos\$Episode" } else { $null }
$Log = Join-Path $Archive.Root "logs"; New-Item -ItemType Directory -Force -Path $Log | Out-Null
function Run($exe, $argList, $name) {
  # Streams output to the console and a log file; returns only the exit code.
  $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
  & $exe @argList 2>&1 | Tee-Object -FilePath (Join-Path $Log "$name-$stamp.log") -Append | Out-Host
  return $LASTEXITCODE
}
function Shots() {
  if ($Shot -ne "all") { return @($Shot) }
  Get-ChildItem "$EP\src\data\plates\*.json" | ForEach-Object { $_.BaseName }
}

switch ($Cmd) {
  "sync" {
    git -C $R pull --ff-only
  }
  "build" {
    $env:RES = $Res
    foreach ($s in Shots) {
      Run $Archive.Blender @("-b", "--python", "$EP\blender\shots.py", "--", "build", $s) "build-$s" | Out-Null
    }
    git -C $R status --short -- "$EP\src\data\plates"   # plate JSON should be unchanged if the build matches the cloud
  }
  "render" {
    $env:EP_DEVICE = $Device; $env:EP_HIPRT = if ($NoRT) { "0" } else { "1" }
    foreach ($s in Shots) {
      $blend = "$EP\blender\scenes\$s.blend"
      if (-not (Test-Path $blend)) { Write-Warning "${s}: no scene file; run 'build' first"; continue }
      foreach ($kind in @("beauty", "mist")) {
        $a = @("-b", $blend, "--python", "$R\production\render\render_manager.py", "--", "render",
               "--out", "$EP\blender\frames\$s", "--kind", $kind, "--device", $Device)
        if (-not $NoRT) { $a += "--hiprt" }
        if ($kind -eq "mist") { $a += "--mist" }
        if ($Profile) { $a += @("--profile", $Profile, "--shot", $s) }
        for ($i = 1; $i -le $Retries; $i++) {                       # a crashed Blender (driver reset) restarts and resumes
          $code = Run $Archive.Blender $a "render-$s-$kind"
          if ($code -eq 0) { break }
          Write-Warning "${s}/${kind} exited $code (attempt $i); resuming"
        }
      }
    }
    & $Archive.Python "$R\production\render\render_manager.py" status "$EP\blender\frames"
  }
  "status" { & $Archive.Python "$R\production\render\render_manager.py" status "$EP\blender\frames" }
  "post" { & $Archive.Python "$R\production\blender\post.py" $EP all }
  "assemble" {
    if (-not $Out) { $Out = "$EP\final\final_1080x1920.mp4" }
    & $Archive.Python "$EP\audio\score.py"
    & $Archive.Python "$R\production\render\assemble.py" $EP $Out --scale 1 --crf 17
    & $Archive.Python "$R\production\qa\qa_episode.py" $EP $Out
  }
  "bench" {
    $o = Join-Path $Archive.Root "bench\$Episode"
    Run $Archive.Blender @("-b", "--python", "$R\production\render\benchmark.py", "--", "--episode", $EP,
        "--shots", "s01_village:60,s04_myra_walk:50,s10_book:40,s14_finale:120", "--res", "1080x1920",
        "--variants", "ref_hip64,hip16,hiprt16,hiprt8,hiprt32,cpu16,eevee,eevee64", "--out", $o) "bench" | Out-Null
    Import-Csv "$o\results.csv" | Format-Table -AutoSize
  }
  "backup" {
    rclone copy "$EP\blender\frames" "$($Archive.Remote)archive/$Episode/frames" --progress --transfers 8
    rclone copy "$EP\final" "$($Archive.Remote)archive/$Episode/final" --progress
  }
}
