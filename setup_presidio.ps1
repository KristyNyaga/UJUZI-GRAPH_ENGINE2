# Presidio + spaCy one-time setup (Layer 1 PII redaction)
# Run from project root:  .\setup_presidio.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "`nUjuziGraph - Presidio + spaCy setup" -ForegroundColor Cyan
Write-Host ""

Write-Host "[1/3] Python packages (requirements.txt)..." -ForegroundColor Cyan
py -3.9 -m pip install --trusted-host pypi.org --trusted-host pypi.python.org `
    --trusted-host files.pythonhosted.org -r requirements.txt

Write-Host "`n[2/3] spaCy English model..." -ForegroundColor Cyan
& "$PSScriptRoot\install_spacy_model.ps1"
if ($LASTEXITCODE -ne 0) {
    Write-Host "spaCy model install incomplete; blank fallback will be used until en_core_web_sm is installed." -ForegroundColor Yellow
}

Write-Host "`n[3/3] Verify Presidio..." -ForegroundColor Cyan
py -3.9 -c @"
import json
from ujuzi_graph.services.pii_redaction import presidio_available, presidio_status
status = presidio_status()
print(json.dumps(status, indent=2))
print('Presidio ready:', presidio_available())
"@

Write-Host ""
Write-Host "Done. Start server:" -ForegroundColor Green
Write-Host "  py -3.9 manage.py runserver 8001"
Write-Host "Check health:  http://127.0.0.1:8001/health"
