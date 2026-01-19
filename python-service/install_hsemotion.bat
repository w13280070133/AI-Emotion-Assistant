@echo off
echo ============================================================
echo A-4-1 安装 HSEmotion
echo ============================================================
echo.

echo [1/3] 激活虚拟环境...
call venv\Scripts\activate.bat

echo.
echo [2/3] 安装 HSEmotion...
pip install hsemotion

echo.
echo [3/3] 验证安装...
python -c "import hsemotion; print('[成功] HSEmotion 安装成功')"
python -c "import torch; print('[信息] CUDA 可用:', torch.cuda.is_available())"

echo.
echo ============================================================
echo 安装完成！
echo ============================================================
echo.
echo 下一步：
echo   python app\emonet_model.py  (测试 EmoNet 分类器)
echo.

pause
