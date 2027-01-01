param([string]$Dest)
$p = [Environment]::GetEnvironmentVariable('Path', 'User')
$parts = $p -split ';' | Where-Object { $_ -and $_ -ne $Dest }
[Environment]::SetEnvironmentVariable('Path', ($parts -join ';'), 'User')
Remove-Item -Path 'HKCU:\Software\Classes\.zt' -Force -ErrorAction SilentlyContinue
Remove-Item -Path 'HKCU:\Software\Classes\ZaatarLang.File' -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item -Path ([Environment]::GetFolderPath('Programs') + '\ZaatarLang.lnk') -Force -ErrorAction SilentlyContinue
