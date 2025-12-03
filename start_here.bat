@echo off
REM GeoWorld V2 启动脚本 (从v2目录运行)
REM CMD script to start GeoWorld V2 from v2 directory

echo 🌍 Starting GeoWorld V2 from v2 directory...
echo 📂 Checking virtual environment...

REM Check if parent .venv exists
if not exist "../.venv" (
    echo ❌ Virtual environment not found in parent directory
    echo Please run from the project root directory or create .venv
    pause
    exit /b 1
)

REM Check virtual environment type
if exist "../.venv/Scripts/activate.bat" (
    REM Windows-style venv
    call ../.venv/Scripts/activate.bat
    python3 run_cli.py
) else if exist "../.venv/bin/activate" (
    REM WSL/Linux-style venv
    echo ⚠️  检测到 WSL/Linux 虚拟环境
    echo 请在 CMD/PowerShell 中运行:
    echo bash -c "source ../.venv/bin/activate && python3 run_cli.py"
    echo.
    echo 或者切换到 WSL/Ubuntu 终端运行:
    echo source ../.venv/bin/activate && python3 run_cli.py
    pause
) else (
    echo ❌ 无法找到虚拟环境激活脚本
    pause
    exit /b 1
)

pause