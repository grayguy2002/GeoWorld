# GeoWorld V2 启动脚本 (从v2目录运行)
# PowerShell script to start GeoWorld V2 from v2 directory

Write-Host "🌍 Starting GeoWorld V2 from v2 directory..." -ForegroundColor Cyan
Write-Host "📂 Activating virtual environment..." -ForegroundColor Yellow

# Check if parent .venv exists
if (-not (Test-Path "../.venv")) {
    Write-Host "❌ Virtual environment not found in parent directory" -ForegroundColor Red
    Write-Host "Please run from the project root directory or create .venv" -ForegroundColor White
    Read-Host "Press Enter to exit"
    exit 1
}

# Check virtual environment type and provide instructions
if (Test-Path "../.venv/Scripts/Activate.ps1") {
    # Windows-style venv
    & "../.venv/Scripts/Activate.ps1"
    python3 run_cli.py
} elseif (Test-Path "../.venv/bin/activate") {
    # WSL/Linux-style venv
    Write-Host "检测到 WSL/Linux 虚拟环境" -ForegroundColor Yellow
    Write-Host "请在 PowerShell 中运行:" -ForegroundColor White
    Write-Host "bash -c `"source ../.venv/bin/activate && python3 run_cli.py`"" -ForegroundColor Green
    Write-Host ""
    Write-Host "或者切换到 WSL/Ubuntu 终端运行:" -ForegroundColor White
    Write-Host "source ../.venv/bin/activate && python3 run_cli.py" -ForegroundColor Green
    Read-Host "Press Enter to exit"
} else {
    Write-Host "❌ 无法找到虚拟环境激活脚本" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}