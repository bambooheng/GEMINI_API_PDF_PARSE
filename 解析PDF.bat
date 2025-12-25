@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

REM =============================================================
REM PDF OCR 解析工具
REM =============================================================

set PYTHON_EXE=D:\Computer\Anaconda\envs\googlegemini\python.exe
set OUTPUT_DIR=.\output

REM 检查是否提供了文件路径参数
if "%~1"=="" (
    echo.
    echo ============================================================
    echo PDF OCR 解析工具
    echo ============================================================
    echo.
    echo 请拖拽PDF文件到此批处理文件上，或者使用命令行:
    echo   解析PDF.bat "文件路径.pdf"
    echo.
    echo 或者手动输入文件路径:
    set /p PDF_PATH="请输入PDF文件路径: "
) else (
    set PDF_PATH=%~1
)

REM 去除路径两端的引号
set PDF_PATH=!PDF_PATH:"=!

REM 检查文件是否存在
if not exist "!PDF_PATH!" (
    echo.
    echo ✗ 错误: 文件不存在: !PDF_PATH!
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo 开始解析...
echo ============================================================
echo 源文件: !PDF_PATH!
echo 输出目录: %OUTPUT_DIR%
echo ============================================================
echo.

REM 运行解析脚本
"%PYTHON_EXE%" parse_pdf.py "!PDF_PATH!" "%OUTPUT_DIR%"

echo.
echo ============================================================
echo 完成
echo ============================================================
pause
