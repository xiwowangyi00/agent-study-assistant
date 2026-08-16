@echo off
chcp 65001 >nul
REM agent - 一键启动（Windows）
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] 创建虚拟环境...
  python -m venv .venv || goto :err
)

echo [2/4] 安装依赖...
".venv\Scripts\python.exe" -m pip install -r requirements.txt -q || goto :err

if not exist ".env" (
  echo [提示] 未找到 .env，已从 .env.example 复制，请填入 DEEPSEEK_API_KEY
  copy /y ".env.example" ".env" >nul
)

echo [3/4] 启动服务: http://127.0.0.1:8000
start "" http://127.0.0.1:8000
echo [4/4] 按 Ctrl+C 停止
".venv\Scripts\python.exe" -m app.main
goto :eof

:err
echo.
echo 启动失败，请确认已安装 Python 3.10+ 并加入 PATH。
pause
