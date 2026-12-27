# ============================================================
#  AdvAttendance v2.0.0 - bullet-proof hub stop
#  Used by the Setup (upgrade) and the Uninstaller: the service
#  and every hub process are stopped AND the service removed
#  BEFORE any file is overwritten or deleted.
#  Run:  powershell -NoProfile -ExecutionPolicy Bypass -File hub-stop.ps1
# ============================================================
$ErrorActionPreference = 'SilentlyContinue'

Write-Host "  [1/4] stopping the AdvAttendance service (if installed)..."
$svc = Get-Service -Name AdvAttendance -ErrorAction SilentlyContinue
if ($svc) {
  Stop-Service -Name AdvAttendance -Force
  $i = 0
  while ($svc.Status -ne 'Stopped' -and $i -lt 20) {
    Start-Sleep -Milliseconds 500
    $svc.Refresh()
    $i++
  }
  if ($svc.Status -ne 'Stopped') {
    # stuck in STOP_PENDING: kill the service process by PID
    $p = (Get-CimInstance Win32_Service -Filter "Name='AdvAttendance'").ProcessId
    if ($p -and $p -ne 0) { Stop-Process -Id $p -Force }
    Start-Sleep -Milliseconds 800
  }
  # remove the registration so no half-dead service survives an
  # upgrade - Setup re-installs it when wanted
  sc.exe delete AdvAttendance | Out-Null
  Write-Host "        service stopped and deregistered"
} else {
  Write-Host "        no service installed"
}

Write-Host "  [2/4] stopping hub processes from the package folder..."
$dir = "$args"
if ($dir) {
  $dir = $dir.TrimEnd('\')
  Get-Process | Where-Object { $_.Path -like ($dir + '\*') } |
    Stop-Process -Force
}

Write-Host "  [3/4] stopping anything listening on TCP 9236..."
Get-NetTCPConnection -LocalPort 9236 -State Listen -ErrorAction SilentlyContinue |
  Select-Object -ExpandProperty OwningProcess -Unique |
  ForEach-Object { Stop-Process -Id $_ -Force }

Write-Host "  [4/4] stopping renamed hub images..."
Stop-Process -Name AdvAttendance -Force
Start-Sleep -Milliseconds 700

Write-Host "  hub stopped - files are free now."
exit 0
