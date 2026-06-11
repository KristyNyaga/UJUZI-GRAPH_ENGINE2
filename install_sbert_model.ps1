# Install SBERT model into models\all-MiniLM-L6-v2
# Run from project root:  .\install_sbert_model.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$modelDir = Join-Path $PSScriptRoot "models\all-MiniLM-L6-v2"
$poolDir = Join-Path $modelDir "1_Pooling"
$configPath = Join-Path $modelDir "config.json"
$weightsPath = Join-Path $modelDir "model.safetensors"
$weightsBin = Join-Path $modelDir "pytorch_model.bin"
$hfBase = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main"

Write-Host "`nUjuziGraph - SBERT model install" -ForegroundColor Cyan
Write-Host ""

function Test-SbertModel {
    if (-not (Test-Path $configPath)) { return $false }
    if ((Test-Path $weightsPath) -or (Test-Path $weightsBin)) { return $true }
    return $false
}

function Download-SbertCurl {
    New-Item -ItemType Directory -Force -Path $modelDir | Out-Null
    New-Item -ItemType Directory -Force -Path $poolDir | Out-Null

    $files = @(
        "config.json",
        "model.safetensors",
        "tokenizer.json",
        "tokenizer_config.json",
        "vocab.txt",
        "special_tokens_map.json",
        "modules.json",
        "config_sentence_transformers.json",
        "sentence_bert_config.json"
    )

    Write-Host "Downloading via curl -k ..." -ForegroundColor Yellow
    foreach ($f in $files) {
        $dest = Join-Path $modelDir $f
        if (-not (Test-Path $dest)) {
            Write-Host "  $f"
            curl.exe -k -L -o $dest "$hfBase/$f"
        }
    }

    $poolConfig = Join-Path $poolDir "config.json"
    if (-not (Test-Path $poolConfig)) {
        Write-Host "  1_Pooling/config.json"
        curl.exe -k -L -o $poolConfig "$hfBase/1_Pooling/config.json"
    }
}

if (Test-SbertModel) {
    $count = (Get-ChildItem $modelDir -Recurse -File -ErrorAction SilentlyContinue).Count
    Write-Host "Model OK at: $modelDir ($count files)" -ForegroundColor Green
} else {
    Download-SbertCurl
    if (-not (Test-SbertModel)) {
        Write-Host "`nTrying scripts\download_sbert_model.py ..." -ForegroundColor Cyan
        py -3.9 scripts\download_sbert_model.py
    }
}

if (Test-SbertModel) {
    $count = (Get-ChildItem $modelDir -Recurse -File -ErrorAction SilentlyContinue).Count
    Write-Host "Model OK ($count files)" -ForegroundColor Green
    py -3.9 -c @"
from pathlib import Path
from ujuzi_graph.services.sbert_extraction import sbert_status
print(sbert_status())
"@
    exit 0
}

Write-Host "Download failed. Manual: https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2" -ForegroundColor Red
exit 1
