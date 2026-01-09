@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ============================================================
echo 雨课堂视频自动化工具 - 启动脚本
echo ============================================================
echo.

REM 检测 Python 环境
echo [INFO] 正在检测 Python 环境...
py --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到 Python 环境!
    echo.
    echo 请先安装 Python 3.7 或更高版本
    echo 下载地址: https://www.python.org/downloads/
    echo.
    start https://www.python.org/downloads/
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('py --version 2^>^&1') do set PYTHON_VERSION=%%i
echo [SUCCESS] Python 版本: %PYTHON_VERSION%
echo.

REM 检测 pip
echo [INFO] 正在检测 pip...
python -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到 pip!
    echo.
    echo 请确保 Python 安装正确,并且 pip 已安装
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python -m pip --version 2^>^&1') do set PIP_VERSION=%%i
echo [SUCCESS] pip 版本: %PIP_VERSION%
echo.

REM 检查 requirements.txt 是否存在
if not exist "requirements.txt" (
    echo [ERROR] 未找到 requirements.txt 文件!
    echo 请确保在项目根目录下运行此脚本
    pause
    exit /b 1
)

REM 检查并安装依赖
echo [INFO] 正在检查依赖...
echo.

REM 检查是否需要安装依赖
set NEED_INSTALL=0
for /f "usebackq tokens=1" %%a in ("requirements.txt") do (
    set "line=%%a"
    REM 跳过注释和空行
    if not "!line:~0,1!"=="#" if not "!line!"=="" (
        for /f "tokens=1 delims=;= " %%p in ("!line!") do (
            set "package=%%p"
            REM 检查包是否已安装
            python -c "import !package!" >nul 2>&1
            if errorlevel 1 (
                echo [INFO] 需要安装: !package!
                set NEED_INSTALL=1
            ) else (
                echo [INFO] 已安装: !package!
            )
        )
    )
)

echo.

if %NEED_INSTALL%==1 (
    echo [INFO] 正在安装依赖...
    echo [INFO] 这可能需要几分钟时间,请耐心等待...
    echo.
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] 依赖安装失败!
        echo.
        echo 请检查网络连接或手动安装依赖:
        echo   pip install -r requirements.txt
        pause
        exit /b 1
    )
    echo.
    echo [SUCCESS] 依赖安装完成!
) else (
    echo [SUCCESS] 所有依赖已安装,无需更新!
)

echo.
echo ============================================================
echo 启动主程序...
echo ============================================================
echo.

REM 检查主程序是否存在
if not exist "ykt_automation.py" (
    echo [ERROR] 未找到 ykt_automation.py 文件!
    echo 请确保在项目根目录下运行此脚本
    pause
    exit /b 1
)

REM 启动主程序
python ykt_automation.py

REM 程序结束后的处理
echo.
echo ============================================================
echo 程序已结束
echo ============================================================
echo.
pause
