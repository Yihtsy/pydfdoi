Option Explicit

Dim shell, fso, toolDir, pythonExe, pythonScript, command, argument, exitCode, mode, ownerName, ownerRequested, i
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
toolDir = fso.GetParentFolderName(WScript.ScriptFullName)
pythonExe = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python314\pythonw.exe"
pythonScript = fso.BuildPath(toolDir, "pdf_doi_tool.py")

If fso.FileExists(pythonExe) Then
    command = Quote(pythonExe) & " " & Quote(pythonScript)
Else
    pythonExe = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python314\python.exe"
    If fso.FileExists(pythonExe) Then
        command = Quote(pythonExe) & " " & Quote(pythonScript)
    Else
        command = "py -3.14 " & Quote(pythonScript)
    End If
End If

mode = ""
ownerRequested = False
For i = 0 To WScript.Arguments.Count - 2
    If WScript.Arguments(i) = "--mode" Then
        mode = WScript.Arguments(i + 1)
        If mode = "owner-copy" Then ownerRequested = True
    End If
Next

If ownerRequested Then
    ownerName = InputBox("请输入Owner名称:", "输入Owner名称")
    If Len(Trim(ownerName)) = 0 Then WScript.Quit 0
End If

For Each argument In WScript.Arguments
    command = command & " " & Quote(argument)
Next

If ownerRequested Then command = command & " --owner-name " & Quote(ownerName)

exitCode = shell.Run(command, 0, True)
If exitCode <> 0 Then
    MsgBox "PyDF DOI processing failed (exit code " & exitCode & ").", vbCritical, "PyDF DOI Tool"
End If
WScript.Quit exitCode

Function Quote(value)
    Quote = Chr(34) & Replace(value, Chr(34), Chr(34) & Chr(34)) & Chr(34)
End Function
