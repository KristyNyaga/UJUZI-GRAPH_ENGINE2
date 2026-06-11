# BERT NER setup: DistilBERT base + optional fine-tuned skill-ner model
# Run from project root:  .\install_bert_ner.ps1
#
# Pipeline uses models/skill-ner/ at runtime (optional Layer 2).
# Training needs models/distilbert-base-uncased/ as the base model.

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$baseDir = Join-Path $PSScriptRoot "models\distilbert-base-uncased"
$nerDir = Join-Path $PSScriptRoot "models\skill-ner"
$hfBase = "https://huggingface.co/distilbert-base-uncased/resolve/main"

Write-Host "`nUjuziGraph - BERT NER model setup" -ForegroundColor Cyan
Write-Host ""

Write-Host "=== STEP 1: Python packages ===" -ForegroundColor Cyan
Write-Host "transformers, datasets, accelerate (in requirements.txt)"
py -3.9 -m pip install --trusted-host pypi.org --trusted-host pypi.python.org `
    --trusted-host files.pythonhosted.org transformers datasets accelerate

Write-Host "`n=== STEP 2: DistilBERT base model (for training) ===" -ForegroundColor Cyan
$baseConfig = Join-Path $baseDir "config.json"
if (-not (Test-Path $baseConfig)) {
    New-Item -ItemType Directory -Force -Path $baseDir | Out-Null
    Write-Host "Downloading base files via curl -k ..." -ForegroundColor Yellow
    $files = @(
        "config.json",
        "model.safetensors",
        "tokenizer.json",
        "tokenizer_config.json",
        "vocab.txt"
    )
    foreach ($f in $files) {
        $dest = Join-Path $baseDir $f
        if (-not (Test-Path $dest)) {
            Write-Host "  $f"
            curl.exe -k -L -o $dest "$hfBase/$f"
        }
    }
} else {
    Write-Host "Base model already at: $baseDir" -ForegroundColor Green
}

Write-Host "`n=== STEP 3: Fine-tuned skill-ner (runtime, optional) ===" -ForegroundColor Cyan
$nerConfig = Join-Path $nerDir "config.json"
if (Test-Path $nerConfig) {
    Write-Host "skill-ner already at: $nerDir" -ForegroundColor Green
} else {
    Write-Host "skill-ner not found." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Option A - Copy from backup:"
    Write-Host "  .\scripts\restore_models.ps1"
    Write-Host ""
    Write-Host "Option B - Train your own (when training/ exists):"
    Write-Host "  py -3.9 training\generate_ner_dataset.py"
    Write-Host "  py -3.9 training\train_skill_ner.py"
    Write-Host ""
    Write-Host "Option C - Download distilbert in browser:"
    Write-Host "  https://huggingface.co/distilbert-base-uncased/tree/main"
    Write-Host "  Save to: $baseDir"
}

Write-Host "`n=== Verify ===" -ForegroundColor Cyan
py -3.9 -c @"
from pathlib import Path
base = Path('models/distilbert-base-uncased/config.json')
ner = Path('models/skill-ner/config.json')
print('distilbert-base-uncased:', base.is_file())
print('skill-ner (optional):', ner.is_file())
try:
    from ujuzi_graph.services.bert_ner_extraction import bert_ner_ready
    print('bert_ner_ready():', bert_ner_ready())
except Exception as e:
    print('bert_ner check:', e)
"@

Write-Host ""
Write-Host "PhraseMatcher + SBERT work without skill-ner." -ForegroundColor Green
