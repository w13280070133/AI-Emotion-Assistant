@echo off
chcp 65001 >nul
title 情绪识别系统 - 启动器

echo.
echo ========================================
echo   情绪识别系统 - 一键启动
echo ========================================
echo.

REM 获取当前目录
set "CURRENT_DIR=%CD%"

REM 检查必要的目录
if not exist "%CURRENT_DIR%\python-service" (
    echo [错误] 未找到 python-service 目录
    echo 请确保在项目根目录运行此脚本
    pause
    exit /b 1
)

if not exist "%CURRENT_DIR%\java-backend" (
    echo [错误] 未找到 java-backend 目录
    pause
    exit /b 1
)

if not exist "%CURRENT_DIR%\emotion-frontend" (
    echo [错误] 未找到 emotion-frontend 目录
    pause
    exit /b 1
)

echo [检查] 所有目录存在
echo.

REM 启动 Python 服务
echo [1/3] 启动 Python 视觉服务...
start "Python服务-9100" cmd /k "cd /d "%CURRENT_DIR%\python-service" && .\venv\Scripts\activate && uvicorn app.main:app --reload --port 9100"
timeout /t 3 /nobreak >nul
echo [完成] Python 服务已启动
echo.

REM 启动 Java 后端
echo [2/3] 启动 Java 后端服务...
start "Java后端-9200" cmd /k "cd /d "%CURRENT_DIR%\java-backend" && .\mvnw.cmd spring-boot:run"
timeout /t 5 /nobreak >nul
echo [完成] Java 后端已启动
echo.

REM 启动前端
echo [3/3] 启动前端服务...
start "前端服务-5173" cmd /k "cd /d "%CURRENT_DIR%\emotion-frontend" && npm run dev"
timeout /t 3 /nobreak >nul
echo [完成] 前端服务已启动
echo.

echo ========================================
echo   所有服务已启动
echo ========================================
echo.
echo 服务地址:
echo   Python 服务: http://127.0.0.1:9100
echo   Java 后端:   http://127.0.0.1:9200
echo   前端界面:    http://localhost:5173
echo.
echo 提示: 等待10-15秒让服务完全启动
echo       在浏览器打开 http://localhost:5173
echo       关闭各服务窗口即可停止
echo.
pause
