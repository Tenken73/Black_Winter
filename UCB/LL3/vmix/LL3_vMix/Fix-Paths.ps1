# Run this only if LL3_vMix is NOT at C:\LL3_vMix. Right-click > Run with PowerShell (from inside the LL3_vMix folder).
$here = (Split-Path -Parent $MyInvocation.MyCommand.Path) -replace '\\','/'
Get-ChildItem "$PSScriptRoot\Titles\*.xaml" | ForEach-Object {
  (Get-Content $_.FullName -Raw -Encoding UTF8) -replace 'file:///[^"#]*?/LL3_vMix', "file:///$here" | Set-Content $_.FullName -Encoding UTF8
}
Write-Host "Titles now point at $here"; Pause
