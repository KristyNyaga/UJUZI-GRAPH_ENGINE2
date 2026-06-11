# End-to-end BERT NER fine-tuning pipeline
# Run from project root:  .\training\run_finetune.ps1

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

Write-Host "`n=== Ujuzi BERT NER fine-tuning ===" -ForegroundColor Cyan

Write-Host "`n[1/4] Install DistilBERT base..." -ForegroundColor Yellow
powershell -ExecutionPolicy Bypass -File .\install_bert_ner.ps1
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`n[2/4] Generate training data..." -ForegroundColor Yellow
py -3.9 training\generate_ner_dataset.py --max-skills 150 --sentences-per-skill 3
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`n[3/4] Train skill-ner (2 epochs, ~10 min on CPU)..." -ForegroundColor Yellow
py -3.9 training\train_skill_ner.py --epochs 2 --batch-size 8
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`n[4/4] Verify model..." -ForegroundColor Yellow
py -3.9 training\verify_ner_model.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "`nDone. Restart server: py -3.9 manage.py runserver 8001" -ForegroundColor Green
