# Install spaCy English model en_core_web_sm (SSL workarounds for Windows)
# Run from project root:  .\install_spacy_model.ps1
#
# The model installs into Python site-packages (not models/).
# Optional wheel is saved to project root, then pip-installed.

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$Py = "py"
$PyVer = "-3.9"
$WheelName = "en_core_web_sm-3.7.1-py3-none-any.whl"
$WheelUrl = "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.7.1/$WheelName"
$WheelPath = Join-Path $PSScriptRoot $WheelName

function Test-SpacyModel {
    & $Py $PyVer -c "import spacy; assert 'en_core_web_sm' in spacy.util.get_installed_models(); print('en_core_web_sm OK')"
}

Write-Host "`nUjuziGraph - spaCy model install (en_core_web_sm)" -ForegroundColor Cyan
Write-Host ""

# Already installed?
try {
    Test-SpacyModel
    Write-Host "Model already installed. Nothing to do." -ForegroundColor Green
    exit 0
} catch {
    Write-Host "Model not found yet; trying install methods..." -ForegroundColor Yellow
}

Write-Host "`n[1/4] spacy download (may fail on SSL)..." -ForegroundColor Cyan
& $Py $PyVer -m spacy download en_core_web_sm
if ($LASTEXITCODE -eq 0) {
    try { Test-SpacyModel; Write-Host "Done." -ForegroundColor Green; exit 0 } catch {}
}

Write-Host "`n[2/4] pip from PyPI with trusted-host..." -ForegroundColor Cyan
& $Py $PyVer -m pip install --trusted-host pypi.org --trusted-host pypi.python.org `
    --trusted-host files.pythonhosted.org en-core-web-sm==3.7.1
if ($LASTEXITCODE -eq 0) {
    try { Test-SpacyModel; Write-Host "Done." -ForegroundColor Green; exit 0 } catch {}
}

Write-Host "`n[3/4] Download wheel via curl -k, then pip install..." -ForegroundColor Cyan
if (-not (Test-Path $WheelPath)) {
    curl.exe -k -L -o $WheelPath $WheelUrl
}
if (Test-Path $WheelPath) {
    & $Py $PyVer -m pip install $WheelPath
    if ($LASTEXITCODE -eq 0) {
        try { Test-SpacyModel; Write-Host "Done." -ForegroundColor Green; exit 0 } catch {}
    }
}

Write-Host "`n[4/4] pip from GitHub wheel URL..." -ForegroundColor Cyan
& $Py $PyVer -m pip install --trusted-host github.com --trusted-host objects.githubusercontent.com $WheelUrl
if ($LASTEXITCODE -eq 0) {
    try { Test-SpacyModel; Write-Host "Done." -ForegroundColor Green; exit 0 } catch {}
}

Write-Host ""
Write-Host "All automatic methods failed." -ForegroundColor Red
Write-Host "Manual steps:" -ForegroundColor Yellow
Write-Host "  1. Download: $WheelUrl"
Write-Host "  2. Save as:  $WheelPath"
Write-Host "  3. Run:      py -3.9 -m pip install $WheelPath"
Write-Host ""
Write-Host "Presidio still works with blank spaCy fallback at models\en_blank (auto-created)." -ForegroundColor Yellow
exit 1
