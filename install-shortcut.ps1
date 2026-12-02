$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
if (!(Test-Path -LiteralPath $python -PathType Leaf)) {
    throw 'Complete the Windows Python setup in the README first.'
}
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$path = Join-Path $desktop 'Tape Deck.lnk'
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($path)
$launcher = Join-Path $PSScriptRoot 'launch.pyw'
if ((Test-Path -LiteralPath $path) -and ($link.Arguments -ne ('"' + $launcher + '"') -or $link.TargetPath -ne $python)) {
    throw "A different Tape Deck shortcut already exists at $path."
}
$link.TargetPath = $python
$link.Arguments = '"' + $launcher + '"'
$link.WorkingDirectory = $PSScriptRoot
$link.IconLocation = (Join-Path $PSScriptRoot 'static\tape-deck.ico') + ',0'
$link.Description = 'Open the Tape Deck YouTube to MP3 converter'
$link.Save()
Write-Output "Installed $path"
