param([string]$Dest)
$p = [Environment]::GetEnvironmentVariable('Path', 'User')
if ($p -notlike ('*' + $Dest + '*')) {
    [Environment]::SetEnvironmentVariable('Path', ($p.TrimEnd(';') + ';' + $Dest), 'User')
}
$cmd = 'cmd /c ""' + $Dest + '\zaatar.cmd" "%1" & pause"'
New-Item -Path 'HKCU:\Software\Classes\.zt' -Force | Out-Null
Set-ItemProperty -Path 'HKCU:\Software\Classes\.zt' -Name '(Default)' -Value 'ZaatarLang.File'
New-Item -Path 'HKCU:\Software\Classes\ZaatarLang.File\shell\open\command' -Force | Out-Null
Set-ItemProperty -Path 'HKCU:\Software\Classes\ZaatarLang.File' -Name '(Default)' -Value 'ZaatarLang Source File'
Set-ItemProperty -Path 'HKCU:\Software\Classes\ZaatarLang.File\shell\open\command' -Name '(Default)' -Value $cmd
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut([Environment]::GetFolderPath('Programs') + '\ZaatarLang.lnk')
$shortcut.TargetPath = 'cmd.exe'
$shortcut.Arguments = '/k zaatar repl'
$shortcut.WorkingDirectory = $Dest
$shortcut.Save()
