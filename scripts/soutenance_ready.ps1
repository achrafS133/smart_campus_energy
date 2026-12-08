# Regénère les livrables clés dans l'ordre (soutenance)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $Root

Write-Host "== Architecture diagram =="
python scripts/generate_architecture_diagram.py

Write-Host "== 10-modeles ML (Smart-Eng) =="
python scripts/train_and_compare_models.py

Write-Host "== Charts ML =="
python scripts/generate_ml_charts.py

Write-Host "== IoT trainers =="
Push-Location apps/iot-edge
python -m src.ml.pipeline.dataset_builder --source ashrae
python -m src.ml.pipeline.trainer --model anomaly_detector
Pop-Location

Write-Host "== Rapport PDF =="
Push-Location deliverables/reports
pdflatex -interaction=nonstopmode rapport_avancement.tex 2>$null
pdflatex -interaction=nonstopmode rapport_avancement.tex 2>$null
Pop-Location

Write-Host "== Presentation PFE =="
python deliverables/presentation/build_presentation_complete.py

Write-Host "Done. Ouvrir: deliverables/presentation/Presentation_PFE_Energie_COMPLETE.pptx"
