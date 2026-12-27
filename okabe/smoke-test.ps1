# Start the packed app the way a user would and check name, window, plugins, data folder and network use. PowerShell 7.
param([string]$App, [string]$Audio, [string]$GstLaunch, [string]$Shot)
$ErrorActionPreference = 'Stop'
$python = (Get-Command python).Source
$logs = Split-Path $Shot
$env:PATH = "$env:SystemRoot\System32;$env:SystemRoot"   # nothing of the build machine may help
$exe = Join-Path $App 'strawberry-okabe.exe'
$data = Join-Path $App 'data'
$strays = @("$env:LOCALAPPDATA\Strawberry", "$env:APPDATA\Strawberry", "$env:TEMP\strawberry", 'HKCU:\Software\Strawberry')
foreach ($s in $strays) { if (Test-Path $s) { throw "$s exists before the test" } }
if (Test-Path $data) { throw 'the package already holds a data folder' }

Add-Type @'
using System; using System.Collections.Generic; using System.Runtime.InteropServices; using System.Text;
public static class Win {
  delegate bool CB(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(CB cb, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  public static List<KeyValuePair<IntPtr,string>> Of(int pid) {
    var r = new List<KeyValuePair<IntPtr,string>>();
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p);
      if (p == pid && IsWindowVisible(h)) { var s = new StringBuilder(512); GetWindowText(h, s, 512); if (s.Length > 0) r.Add(new KeyValuePair<IntPtr,string>(h, s.ToString())); }
      return true; }, IntPtr.Zero);
    return r;
  }
}
'@
function Get-Shot([string]$file) {
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  $r = [Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = [Drawing.Bitmap]::new($r.Width, $r.Height)
  [Drawing.Graphics]::FromImage($bmp).CopyFromScreen(0, 0, 0, 0, $bmp.Size)
  $bmp.Save($file)
}

'== the packed GStreamer plugins decode every kind of test file'
Copy-Item $GstLaunch $App
$env:GST_PLUGIN_PATH = $env:GST_PLUGIN_SYSTEM_PATH = Join-Path $App 'gstreamer-plugins'
$env:GST_REGISTRY = Join-Path ([IO.Path]::GetTempPath()) 'okabe-test-registry.bin'
$bad = 0
foreach ($f in Get-ChildItem $Audio -File) {
  $o = & (Join-Path $App 'gst-launch-1.0.exe') -q filesrc "location=$($f.FullName -replace '\\', '/')" ! decodebin ! audioconvert ! fakesink 2>&1
  "$($f.Name): exit $LASTEXITCODE"
  if ($LASTEXITCODE) {
    $o | Select-Object -First 5
    # known: GStreamer's flacparse finds no frame in this one test file (FLAC in Ogg, written by an old ffmpeg); a normal one is tried below
    if ($f.Name -eq 'strawberry.oga') { 'KNOWN LIMIT: strawberry.oga does not decode' } else { $bad++ }
  }
}
$ogg = (Join-Path ([IO.Path]::GetTempPath()) 'okabe-test.oga') -replace '\\', '/'
$gst = Join-Path $App 'gst-launch-1.0.exe'
& $gst -q audiotestsrc num-buffers=200 ! audioconvert ! flacenc ! oggmux ! filesink "location=$ogg"
if ($LASTEXITCODE) { throw 'could not write an Ogg FLAC file for the test' }
& $gst -q filesrc "location=$ogg" ! decodebin ! audioconvert ! fakesink
"FLAC in Ogg, freshly written ($((Get-Item $ogg).Length) bytes): exit $LASTEXITCODE"
if ($LASTEXITCODE) { $bad++ }
Remove-Item $ogg
Remove-Item (Join-Path $App 'gst-launch-1.0.exe'), $env:GST_REGISTRY
Remove-Item Env:GST_PLUGIN_PATH, Env:GST_PLUGIN_SYSTEM_PATH, Env:GST_REGISTRY
if ($bad) { throw "$bad files could not be decoded" }

'== first start'
$env:QT_LOGGING_RULES = 'kdsingleapplication.localsocket.debug=true'
$p = Start-Process $exe -ArgumentList '--verbose' -PassThru -RedirectStandardOutput "$logs\app-1.out.log" -RedirectStandardError "$logs\app-1.err.log"
$net = @()
for ($i = 0; $i -lt 15; $i++) {
  Start-Sleep 2; $p.Refresh()
  if ($p.HasExited) { throw "ended early, code $($p.ExitCode)" }
  $net += @(Get-NetTCPConnection -OwningProcess $p.Id -ErrorAction SilentlyContinue)
}
Get-Shot $Shot
$titles = [Win]::Of($p.Id); $titles | ForEach-Object { "window: $($_.Value)" }
$main = $titles | Where-Object { $_.Value -eq 'Strawberry Music Player (Okabe build)' } | Select-Object -First 1
if (-not $main) { throw 'no window titled as the Okabe build' }
$remote = @($net | Where-Object { $_.RemoteAddress -notin '0.0.0.0', '::', '127.0.0.1', '::1' })
if ($remote.Count) { $remote | Format-Table | Out-String; throw 'it made a connection without being asked' }
'no network connection during the first 30 seconds'
$mods = @($p.Modules | ForEach-Object FileName)
foreach ($m in 'Qt6Core.dll', 'platforms\qwindows.dll', 'sqldrivers\qsqlite.dll', 'gstreamer-1.0-0.dll', 'vcruntime140.dll', 'msvcp140.dll') {
  if ((Join-Path $App $m) -notin $mods) { throw "$m was not loaded from the app folder" }
}
$foreign = @($mods | Where-Object { $_ -notlike "$App*" -and $_ -notlike "$env:SystemRoot\*" }); "modules from elsewhere: $($foreign.Count)"; $foreign

function Send-Song([string]$name) {
  $q = Start-Process $exe -ArgumentList '--verbose', "`"$(Join-Path $Audio $name)`"" -PassThru -RedirectStandardOutput "$logs\send-$name.out.log" -RedirectStandardError "$logs\send-$name.err.log"
  if (-not $q.WaitForExit(30000)) { $q.Kill(); throw 'a second copy kept running' }
  "second copy with ${name}: ended with code $($q.ExitCode)"
  if ($q.ExitCode) { throw 'hand-over failed' }
  Start-Sleep 8
}
function Close-App($p) {
  $w = [Win]::Of($p.Id) | Where-Object { $_.Value -eq 'Strawberry Music Player (Okabe build)' -or $_.Value -like '*- Strawberry Music Player (Okabe build)' }
  foreach ($x in $w) { [void][Win]::PostMessage($x.Key, 0x10, 0, 0); Start-Sleep 2 }
  if (-not $p.WaitForExit(15000)) { 'closing the window left it in the tray (upstream behaviour); ending it'; $p.Kill(); $p.WaitForExit() }
  else { "closed, exit code $($p.ExitCode)" }
}
# Upstream 1.2.31: in the very first session (new database) songs from outside are not added to the playlist,
# because AllPlaylistsLoaded is never sent then (fixed later in upstream 1c8180e61). So only the hand-over is checked here.
'== first session: a second start does not stay open'
Send-Song 'strawberry.wav'
foreach ($w in [Win]::Of($p.Id) | Where-Object { $_.Key -ne $main.Key }) { [void][Win]::PostMessage($w.Key, 0x10, 0, 0) }
Start-Sleep 2
Close-App $p

'== second session: started with a song, then a song handed over with the sponsor message open, then one without'
$p = Start-Process $exe -ArgumentList '--verbose', "`"$(Join-Path $Audio 'strawberry.ogg')`"" -PassThru -RedirectStandardOutput "$logs\app-2.out.log" -RedirectStandardError "$logs\app-2.err.log"
Start-Sleep 12
Send-Song 'strawberry.flac'
Get-Shot ($Shot -replace '\.png$', '-2.png')
foreach ($w in [Win]::Of($p.Id) | Where-Object { $_.Value -like 'Sponsoring*' }) { [void][Win]::PostMessage($w.Key, 0x10, 0, 0) }
Start-Sleep 2
Send-Song 'strawberry.mp3'
Get-Shot ($Shot -replace '\.png$', '-3.png')
[Win]::Of($p.Id) | ForEach-Object { "window: $($_.Value)" }
Close-App $p
Get-ChildItem $data -Recurse -File | ForEach-Object { "$($_.FullName.Substring($App.Length)) $($_.Length)" }
foreach ($f in 'strawberry.ini', 'strawberry.db') { if (-not (Test-Path (Join-Path $data $f))) { throw "$f is not in the data folder" } }
foreach ($s in $strays) { if (Test-Path $s) { Get-ChildItem $s -Recurse | Out-String; throw "something was written to $s" } }
'settings, database and cache are all in the data folder'

'== the songs are in the saved playlist'
$rows = & $python -I -c "import sqlite3,sys; [print(*r) for r in sqlite3.connect(sys.argv[1]).execute('select playlist, url, title from playlist_items')]" (Join-Path $data 'strawberry.db') 2>&1
$rows
if ($rows -match 'strawberry\.wav') { 'the song from the first session arrived too' } else { 'KNOWN LIMIT: the song from the first session is not there' }
foreach ($f in 'strawberry.flac', 'strawberry.mp3', 'strawberry.ogg') { if (-not ($rows -match [regex]::Escape($f))) { "MISSING: $f"; $lost = $true } }
if ($lost) { throw 'a song given on the command line did not reach the playlist' }
