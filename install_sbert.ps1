# Install sentence-transformers + torch when pip fails with SSL errors.
# Same issue as install_spacy_model.ps1 on some Windows setups.
# Run from project root:  .\install_sbert.ps1
#
# OPTION A (this script): trusted-host pip install
# OPTION B: upgrade certifi
#   py -3.9 -m pip install --upgrade pip certifi
#   py -3.9 -c "import certifi; print(certifi.where())"
#
# If behind a corporate proxy, ask IT for the CA bundle and set:
#   $env:REQUESTS_CA_BUNDLE = "C:\path\to\corp-ca.pem"

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "`nUjuziGraph - sentence-transformers + torch" -ForegroundColor Cyan
Write-Host "(torch is large; may take several minutes)" -ForegroundColor Yellow
Write-Host ""

py -3.9 -m pip install --trusted-host pypi.org --trusted-host pypi.python.org `
    --trusted-host files.pythonhosted.org sentence-transformers torch

Write-Host "`nVerify..." -ForegroundColor Cyan
py -3.9 -c "from sentence_transformers import SentenceTransformer; print('SBERT package OK')"

Write-Host ""
Write-Host "Next: download model weights into models\all-MiniLM-L6-v2\" -ForegroundColor Green
Write-Host "  .\install_sbert_model.ps1"
