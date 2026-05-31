param(
    [string]$EnvName = "ai_job"
)

$ErrorActionPreference = "Stop"

conda create -n $EnvName python=3.10 -y
conda run -n $EnvName python -m pip install --upgrade pip
conda run -n $EnvName python -m pip install -r requirements.txt

Write-Host "Environment '$EnvName' is ready."
Write-Host "Run: conda activate $EnvName"
Write-Host "Then: streamlit run app.py"
