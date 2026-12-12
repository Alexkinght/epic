@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === 构建 Epic 免费游戏领取 Android APK (Debug) ===
if exist "gradlew.bat" (
    call gradlew.bat assembleDebug
) else (
    gradle assembleDebug
)
echo [完成] APK 输出路径: app\build\outputs\apk\debug\app-debug.apk
pause
