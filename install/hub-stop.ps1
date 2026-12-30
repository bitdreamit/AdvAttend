# ============================================================
#  AdvAttend v2.3.12 - bullet-proof hub stop
#  Used by the Setup (upgrade), the Uninstaller and the .bat
#  installers: the service and EVERY hub process are stopped
#  BEFORE any file is overwritten or deleted.
#  Run:  powershell -NoProfile -ExecutionPolicy Bypass -File hub-stop.ps1 [old-install-folder]
#
#  v2.2.5 adds step 3: a COMMAND-LINE based kill.  It catches
#  every process the other steps can miss:
#    - pythonw.exe running advattend.py from ANY folder
#    - wscript.exe running the START-*.vbs launchers
#    - any exe running from a folder named ...\AdvAttend\
#  (the script excludes its own process and its parent, so it
#   can never kill the Setup / uninstaller that called it).
# ============================================================
$ErrorActionPreference = 'SilentlyContinue'

Write-Host "  [1/5] stopping the AdvAttend service (if installed)..."
$svc = Get-Service -Name AdvAttend -ErrorAction SilentlyContinue
if ($svc) {
  Stop-Service -Name AdvAttend -Force
  $i = 0
  while ($svc.Status -ne 'Stopped' -and $i -lt 20) {
    Start-Sleep -Milliseconds 500
    $svc.Refresh()
    $i++
  }
  if ($svc.Status -ne 'Stopped') {
    # stuck in STOP_PENDING: kill the service process by PID
    $p = (Get-CimInstance Win32_Service -Filter "Name='AdvAttend'").ProcessId
    if ($p -and $p -ne 0) { Stop-Process -Id $p -Force }
    Start-Sleep -Milliseconds 800
  }
  # remove the registration so no half-dead service survives an
  # upgrade - Setup re-installs it when wanted
  sc.exe delete AdvAttend | Out-Null
  Write-Host "        service stopped and deregistered"
} else {
  Write-Host "        no service installed"
}

Write-Host "  [2/5] stopping hub processes from the package folder..."
$dir = "$args"
if ($dir) {
  $dir = $dir.TrimEnd('\')
  Get-Process | Where-Object { $_.Path -like ($dir + '\*') } |
    Stop-Process -Force
}

#  v2.2.5: catch EVERY AdvAttend process by command line / path -
#  including elevated copies when this script itself is elevated.
Write-Host "  [3/5] stopping every AdvAttend process found by command line..."
$me = $PID
$pp = 0
try {
  $pp = (Get-CimInstance Win32_Process -Filter "ProcessId=$me").ParentProcessId
} catch {}
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
  Where-Object {
    ($_.ProcessId -ne $me) -and ($_.ProcessId -ne $pp) -and (
      ($_.CommandLine  -and ($_.CommandLine  -match '(?i)\\AdvAttend\\')) -or
      ($_.CommandLine  -and ($_.CommandLine  -match '(?i)advattend\.py')) -or
      ($_.ExecutablePath -and ($_.ExecutablePath -match '(?i)\\AdvAttend\\'))
    )
  } | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
  }

Write-Host "  [4/5] stopping anything listening on TCP 9236..."
Get-NetTCPConnection -LocalPort 9236 -State Listen -ErrorAction SilentlyContinue |
  Select-Object -ExpandProperty OwningProcess -Unique |
  ForEach-Object { Stop-Process -Id $_ -Force }

Write-Host "  [5/5] stopping renamed hub images..."
Stop-Process -Name AdvAttend -Force
Start-Sleep -Milliseconds 700

Write-Host "  hub stopped - files are free now."
exit 0
