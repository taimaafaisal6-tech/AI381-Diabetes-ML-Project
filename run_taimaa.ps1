# Runs Taimaa's whole part: install, pull models, evaluate, fill the memo, test.
$ErrorActionPreference = "Stop"

function Step($name, [scriptblock]$cmd) {
    Write-Host "`n=== $name ===" -ForegroundColor Cyan
    & $cmd
    if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $name" -ForegroundColor Red; exit 1 }
}

if (-not (Test-Path .venv)) { Step "Create virtual env" { py -3.12 -m venv .venv } }
$py = ".\.venv\Scripts\python.exe"
$env:OTEL_CONSOLE_EXPORTER = "false"

Step "Install packages" { & $py -m pip install -q -r requirements-dev.txt }
foreach ($m in "qwen2.5:1.5b", "qwen2.5:0.5b", "llama3.2:1b") {
    Step "Pull $m" { ollama pull $m }
}
Step "Baseline (deployed model)" { & $py -m llm_eval.evaluate --update-baseline }
Step "Check the gate" { & $py -m llm_eval.evaluate }
Step "Evaluate qwen2.5:0.5b" { & $py -m llm_eval.evaluate --model qwen2.5:0.5b --no-gate }
Step "Evaluate llama3.2:1b" { & $py -m llm_eval.evaluate --model llama3.2:1b --no-gate }
Step "Fill the memo table" { & $py -m llm_eval.compare --vm-usd-per-hour 0.10 --memo MODEL_MEMO.md }
Step "Tests" { & $py -m pytest -q }
Write-Host "`nDONE" -ForegroundColor Green
