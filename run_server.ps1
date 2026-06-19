$Port = if ($args.Count -gt 0) { $args[0] } else { "8000" }
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
if (-not (Test-Path "data")) {
    New-Item -ItemType Directory -Force "data" | Out-Null
}
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$logPath = "data\server-$Port.log"
$command = '"' + $python + '" -m uvicorn app.main:app --host 127.0.0.1 --port ' + $Port + ' > ' + $logPath + ' 2>&1'
cmd.exe /c $command
