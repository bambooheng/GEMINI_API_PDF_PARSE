@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

REM =============================================================
REM PDF OCR 批量解析工具
REM =============================================================

set PYTHON_EXE=D:\Computer\Anaconda\envs\googlegemini\python.exe
set OUTPUT_DIR=.\output

echo.
echo ============================================================
echo PDF OCR 批量解析工具
echo ============================================================
echo.

REM 如果有参数，处理所有参数（支持拖拽多个文件）
if not "%~1"=="" (
    echo 检测到 %* 个文件
    echo.
    
    "%PYTHON_EXE%" pdf_ocr_parser.py %* --output-dir "%OUTPUT_DIR%"
    
) else (
    REM 否则询问目录
    set /p FOLDER_PATH="请输入包含PDF文件的文件夹路径: "
    set FOLDER_PATH=!FOLDER_PATH:"=!
    
    if not exist "!FOLDER_PATH!" (
        echo ✗ 错误: 文件夹不存在
        pause
        exit /b 1
    )
    
    echo.
    echo 搜索PDF文件...
    echo.
    
    REM 批量处理文件夹中的所有PDF
    for %%F in ("!FOLDER_PATH!\*.pdf") do (
        echo 找到: %%~nxF
    )
    
    echo.
    set /p CONFIRM="确认处理以上文件? (Y/N): "
    
    if /i "!CONFIRM!"=="Y" (
        "%PYTHON_EXE%" pdf_ocr_parser.py "!FOLDER_PATH!\*.pdf" --output-dir "%OUTPUT_DIR%"
    ) else (
        echo 已取消
    )
)

echo.
echo ============================================================
echo 完成
echo ============================================================
pause
