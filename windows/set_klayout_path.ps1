# Chay trong PowerShell (khong can admin). Can da chep sky130_klayout vao thu muc nguoi dung (xem README).
$u = $env:USERPROFILE
New-Item -ItemType Directory -Force "$u\KLayout\pymacros" | Out-Null
Copy-Item "$PSScriptRoot\sky130_fa_pcells.lym" "$u\KLayout\pymacros\" -Force
[Environment]::SetEnvironmentVariable("KLAYOUT_PATH", "$u\KLayout;$u\sky130_klayout", "User")
Write-Host "Da cai PCell SKY130_FA va dat KLAYOUT_PATH=$u\KLayout;$u\sky130_klayout"
Write-Host "Dong han KLayout roi mo lai."
