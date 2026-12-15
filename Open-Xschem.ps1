# Start the interactive Linux schematic editor through WSLg.
$linuxProject = (& wsl.exe -d Ubuntu -- wslpath -a $PSScriptRoot).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Unable to resolve project path in Ubuntu WSL.' }
& wsl.exe -d Ubuntu -- bash "$linuxProject/scripts/open_xschem.sh"
