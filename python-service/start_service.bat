@echo off
chcp 65001 >nul
echo ============================================================
echo EmotionAssistant Python Service 启动脚本
echo ============================================================
echo.

echo [1/2] 激活虚拟环境...
call .\venv\Scripts\activate.bat
echo.

echo [2/2] 启动服务（端口 9100）...
echo.
echo 提示：
echo   - 服务启动后访问：http://localhost:9100/docs
echo   - 按 Ctrl+C 停止服务
echo.
echo ============================================================
echo.

uvicorn app.main:app --host 0.0.0.0 --port 9100 --reload
