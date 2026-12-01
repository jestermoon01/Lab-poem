@echo off
REM Double-click this to plant 92.119.165.74 on the Windows host + open the firewall.
REM It self-elevates (you will get one UAC prompt).
setlocal
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process cmd.exe -Verb RunAs -ArgumentList '/c','\"%~f0\"'"
    exit /b
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup-address.ps1"
echo.
echo Done. The host now answers at 92.119.165.74 (and at 192.168.1.6).
pause
