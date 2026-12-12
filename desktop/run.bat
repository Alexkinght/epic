@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv" (
    echo [初始化] 正在创建 Python 虚拟环境并安装依赖...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)
python main.py %*
