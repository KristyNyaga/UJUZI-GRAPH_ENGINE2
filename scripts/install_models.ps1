# Install all ML dependencies + download models for MyUjuziGraph
# Run from project root:  .\scripts\install_models.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "`n=== 1/5 Python packages (pip) ===" -ForegroundColor Cyan
py -3.9 -m pip install --trusted-host pypi.org --trusted-host pypi.python.org `
    --trusted-host files.pythonhosted.org -r requirements.txt
py -3.9 -m pip install certifi

Write-Host "`n=== 2/5 Presidio + spaCy ===" -ForegroundColor Cyan
& "$Root\setup_presidio.ps1"

Write-Host "`n=== 3/5 SBERT packages ===" -ForegroundColor Cyan
& "$Root\install_sbert.ps1"

Write-Host "`n=== 4/5 SBERT model weights ===" -ForegroundColor Cyan
# Remove broken junction / empty folder if present
$sbert = Join-Path $Root "models\all-MiniLM-L6-v2"
if (Test-Path $sbert) {
    $item = Get-Item $sbert -Force
    if ($item.LinkType -eq "Junction" -or $item.LinkType -eq "SymbolicLink") {
        Remove-Item $sbert -Force
        Write-Host "Removed broken symlink: $sbert"
    }
}
$configPath = Join-Path $sbert "config.json"
if (-not (Test-Path $configPath)) {
    py -3.9 scripts\download_sbert_model.py
} else {
    Write-Host "SBERT model already present." -ForegroundColor Green
}

Write-Host "`n=== 5/5 Optional: BERT NER ===" -ForegroundColor Cyan
& "$Root\install_bert_ner.ps1"

Write-Host "`n=== Verify ===" -ForegroundColor Cyan
py -3.9 -c @"
from pathlib import Path
sbert = Path('models/all-MiniLM-L6-v2/config.json')
ner = Path('models/skill-ner/config.json')
print('SBERT config.json:', sbert.is_file())
print('skill-ner config.json:', ner.is_file(), '(optional)')
import spacy
print('spaCy en_core_web_sm:', 'en_core_web_sm' in spacy.util.get_installed_models())
"@

Write-Host "`nDone. Start server:  py -3.9 manage.py runserver 8001" -ForegroundColor Green
