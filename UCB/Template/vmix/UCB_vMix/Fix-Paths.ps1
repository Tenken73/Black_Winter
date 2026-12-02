# Run this only if UCB_vMix is NOT at C:\UCB_vMix. Right-click > Run with PowerShell (from inside the UCB_vMix folder).
$here = (Split-Path -Parent $MyInvocation.MyCommand.Path) -replace '\\','/'
Get-ChildItem "$PSScriptRoot\Titles\*.xaml" | ForEach-Object {
  (Get-Content $_.FullName -Raw -Encoding UTF8) -replace 'file:///[^"#]*?/UCB_vMix', "file:///$here" | Set-Content $_.FullName -Encoding UTF8
}
Write-Host "Titles now point at $here"; Pause
