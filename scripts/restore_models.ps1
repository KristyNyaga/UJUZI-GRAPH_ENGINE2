# Restore ML model folders (real copies — do NOT use junctions to ujuzi-graph).
# Run from project root:  .\scripts\restore_models.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Models = Join-Path $Root "models"
$Src = Join-Path (Split-Path $Root -Parent) "ujuzi-graph\models"

New-Item -ItemType Directory -Force -Path $Models | Out-Null

function Restore-FromRobocopy($Name) {
    $dest = Join-Path $Models $Name
    $source = Join-Path $Src $Name
    if (-not (Test-Path (Join-Path $source "config.json"))) {
        Write-Host "[SKIP] $Name — not found at $source" -ForegroundColor Yellow
        return $false
    }
    if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
    Write-Host "[COPY] $source -> $dest"
    robocopy $source $dest /E /NFL /NDL /NJH /NJS | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy failed for $Name (exit $LASTEXITCODE)" }
    Write-Host "[OK]   $Name restored" -ForegroundColor Green
    return $true
}

Write-Host "Ujuzi Graph — model restore" -ForegroundColor Cyan
Write-Host "Project: $Root`n"

$okSbert = Restore-FromRobocopy "all-MiniLM-L6-v2"
$okNer = Restore-FromRobocopy "skill-ner"

if (-not $okSbert) {
    Write-Host @"

SBERT not copied. Download manually (needs internet + working SSL):

  cd $Root
  py -3.9 -c "from sentence_transformers import SentenceTransformer; from pathlib import Path; p=Path('models/all-MiniLM-L6-v2'); p.mkdir(parents=True, exist_ok=True); SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2').save(str(p))"

Or copy the folder from a USB / old machine into:
  $Models\all-MiniLM-L6-v2\

"@ -ForegroundColor Yellow
}

if (-not $okNer) {
    Write-Host "[INFO] skill-ner is optional. PhraseMatcher + SBERT still work without it." -ForegroundColor DarkGray
    Write-Host "       Train later: py -3.9 training/train_skill_ner.py" -ForegroundColor DarkGray
}

Write-Host "`nVerify:" -ForegroundColor Cyan
Write-Host "  Test-Path models\all-MiniLM-L6-v2\config.json"
Write-Host "  py -3.9 manage.py runserver 8001"
