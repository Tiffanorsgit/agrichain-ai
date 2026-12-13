# One-click deploy of Agrichain AI to Hugging Face Spaces.
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File agrichain\deploy.ps1
Set-Location $PSScriptRoot
python -c "import huggingface_hub" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing huggingface_hub..."
    python -m pip install -q -U huggingface_hub
}
python deploy_hf.py @args
