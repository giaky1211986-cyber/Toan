@echo off
chcp 65001 >nul
echo ======================================================
echo   Dong goi AEC-MCP-1Click-Installer.exe tren Windows
echo ======================================================
where python >nul 2>nul
if errorlevel 1 (
    echo [LOI] Khong tim thay Python. Vui long cai Python 3.10+ truoc.
    pause
    exit /b 1
)

python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt
if errorlevel 1 (
    echo [LOI] Cai thu vien PySide6/PyInstaller that bai.
    pause
    exit /b 1
)

pyinstaller --noconfirm --clean --onefile --windowed --name "AEC-MCP-1Click-Installer" --add-data "mcp_servers;mcp_servers" --exclude-module fastmcp --exclude-module win32com --exclude-module pythoncom main.py
if errorlevel 1 (
    echo [LOI] PyInstaller dong goi that bai.
    pause
    exit /b 1
)

echo.
echo [HOAN TAT] File da duoc tao tai: dist\AEC-MCP-1Click-Installer.exe
explorer dist
pause
