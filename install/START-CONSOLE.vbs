' AdvAttendance v2.0.0 - console launcher (the premium window)
' Starts gui_app v2: the native window hosting THE ONE UI console
' (pywebview -> Qt WebEngine -> GTK WebKit -> Chrome app window ->
' default browser). The hub is auto-started by gui_app when needed
' and the console auto-logs in with the hub token.
' Hidden-hub-only launcher: START-ADVATTENDANCE.vbs.

Option Explicit
Dim sh, fso, base, hub, gui
Dim py, candidates, v, wout, wline

Set sh  = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
hub  = base & "\tool\windows\hub\advattendance.py"
gui  = base & "\tool\windows\hub\gui_app.py"

' ---- 1) resolve the launcher -------------------------------------------
py = ""

' 1pre) bundled runtime (full package)
If fso.FileExists(base & "\installer\runtime\AdvAttendance.exe") Then
  py = base & "\installer\runtime\AdvAttendance.exe"
ElseIf fso.FileExists(base & "\installer\runtime\pythonw.exe") Then
  py = base & "\installer\runtime\pythonw.exe"
ElseIf fso.FileExists(base & "\runtime\AdvAttendance.exe") Then
  py = base & "\runtime\AdvAttendance.exe"
ElseIf fso.FileExists(base & "\runtime\python.exe") Then
  py = base & "\runtime\python.exe"
End If

' 1a) whatever is on PATH
On Error Resume Next
If fso.FileExists(sh.ExpandEnvironmentStrings("%SystemRoot%\System32\where.exe")) Then
  Set wout = sh.Exec("%ComSpec% /c where python.exe 2>nul")
  Do While Not wout.StdOut.AtEndOfStream
    wline = Trim(wout.StdOut.ReadLine())
    If py = "" And wline <> "" And fso.FileExists(wline) Then py = wline
  Loop
End If
On Error GoTo 0

' 1b/1c) per-user and all-users Python installs
If py = "" Then
  candidates = Array( _
    sh.ExpandEnvironmentStrings("%LocalAppData%\Programs\Python"), _
    "C:\Program Files\" )
  Dim root, vers
  vers = Array("314","313","312","311","310")
  For Each root In candidates
    For Each v In vers
      If fso.FileExists(root & "\Python" & v & "\python.exe") Then
        py = root & "\Python" & v & "\python.exe"
        Exit For
      End If
    Next
    If py <> "" Then Exit For
  Next
End If

' 1d) py launcher then bare PATH fallback
If py = "" And fso.FileExists("C:\Windows\py.exe") Then py = "C:\Windows\py.exe"
If py = "" Then py = "python.exe"

' ---- 2) launch the console window (hub auto-starts if needed) ----------
If Not fso.FileExists(gui) Then
  MsgBox "gui_app.py not found next to advattendance.py:" & vbCrLf & gui, _
         16, "AdvAttendance"
  WScript.Quit 1
End If
sh.CurrentDirectory = base & "\tool\windows\hub"
sh.Run """" & py & """ """ & gui & """", 0, False
