$ServiceName = "OutlookWappBridge"
$DisplayName = "Outlook-Telegram Bridge Service"
$Description = "Bidirectional bridge that forwards Outlook emails to WhatsApp and sends replies back to Outlook."

$PythonPath = (Get-Command python).Source
$ScriptPath = Join-Path $PSScriptRoot "..\src\main.py" -Resolve

# Create the service using NSSM or python
# Option 1: Using python directly (requires pywin32 for Windows service support)
Write-Host "Installing Windows Service: $ServiceName"

# Check if nssm is available
$nssm = Get-Command nssm -ErrorAction SilentlyContinue
if ($nssm) {
    & nssm install $ServiceName $PythonPath $ScriptPath
    & nssm set $ServiceName DisplayName $DisplayName
    & nssm set $ServiceName Description $Description
    & nssm set $ServiceName Start SERVICE_AUTO_START
    & nssm set $ServiceName AppStdout "C:\ProgramData\OutlookWappBridge\logs\stdout.log"
    & nssm set $ServiceName AppStderr "C:\ProgramData\OutlookWappBridge\logs\stderr.log"
    Write-Host "Service installed with NSSM"
} else {
    Write-Host "NSSM not found. Install NSSM from https://nssm.cc/"
    Write-Host "Alternative: Use 'python src/main.py' as a scheduled task or run manually."
}

# Option 2: Create scheduled task as alternative
Write-Host ""
Write-Host "Alternative - Create Scheduled Task (run at startup):"
Write-Host "schtasks /CREATE /SC ONSTART /TN `"$DisplayName`" /TR `"$PythonPath $ScriptPath`" /RU SYSTEM /F"
