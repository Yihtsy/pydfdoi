Option Explicit

Dim shell, fso, scriptDir, runner, mode, i, command, exitCode

Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
runner = scriptDir & "\run_pdf_doi_silent.cmd"

If WScript.Arguments.Count < 1 Then
    WScript.Quit 0
End If

mode = WScript.Arguments(0)
command = Q(runner) & " --mode " & Q(mode) & " --max-pages 20"

For i = 1 To WScript.Arguments.Count - 1
    command = command & " " & Q(WScript.Arguments(i))
Next

command = "%COMSPEC% /c " & Q(command)
exitCode = shell.Run(command, 0, True)

' Stay silent even when processing fails. The Python tool already skips failed
' files and returns a non-zero code for the caller.
WScript.Quit exitCode

Function Q(value)
    Q = """" & Replace(value, """", """""") & """"
End Function
