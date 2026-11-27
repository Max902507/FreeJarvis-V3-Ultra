# Project FreeJarvis · © Max Kröner · Lizenz: PolyForm Noncommercial 1.0.0 (siehe LICENSE)
# Project FreeJarvis · Mit Windows starten (unsichtbar im Hintergrund, ohne Fenster).
#
# Einrichten:   Rechtsklick auf diese Datei -> "Mit PowerShell ausführen"
# Entfernen:    powershell -ExecutionPolicy Bypass -File dienst\windows-autostart.ps1 -Entfernen
#
# Was passiert: Im Autostart-Ordner deines Benutzers entsteht eine Verknüpfung "FreeJarvis". Sie startet Jarvis mit
# pythonw (ohne Konsolenfenster) und ohne Browser. Keine Admin-Rechte, kein Systemdienst, nichts in der Registry.
# Danach erreichst du Jarvis am PC unter http://localhost:5050 und (im Heimnetz-Modus) vom Handy aus.
# Beenden: Task-Manager -> "pythonw.exe" (bzw. "Python") beenden, oder die Verknüpfung entfernen und neu anmelden.
param([switch]$Entfernen)

$ordner = Split-Path -Parent $PSScriptRoot
$link = Join-Path ([Environment]::GetFolderPath("Startup")) "FreeJarvis.lnk"

if ($Entfernen) {
    if (Test-Path $link) { Remove-Item $link; Write-Host "Autostart entfernt." } else { Write-Host "Kein Autostart eingerichtet." }
    return
}

$pythonw = $null
foreach ($name in @("pyw.exe", "pythonw.exe")) {
    $befehl = Get-Command $name -ErrorAction SilentlyContinue
    if ($befehl) { $pythonw = $befehl.Source; break }
}
if (-not $pythonw) {
    Write-Host "Python wurde nicht gefunden. Bitte Python 3.8 oder neuer installieren (Haken bei 'Add python.exe to PATH')."
    return
}

$shell = New-Object -ComObject WScript.Shell
$v = $shell.CreateShortcut($link)
$v.TargetPath = $pythonw
$v.Arguments = $(if ($pythonw -like "*pyw.exe") { "-3 -m jarvis --kein-browser" } else { "-m jarvis --kein-browser" })
$v.WorkingDirectory = $ordner
$v.Description = "Project FreeJarvis im Hintergrund"
$v.Save()
Write-Host "Fertig. Project FreeJarvis startet ab der nächsten Anmeldung automatisch im Hintergrund."
Write-Host "Jetzt sofort starten? Doppelklick auf die Verknüpfung: $link"
