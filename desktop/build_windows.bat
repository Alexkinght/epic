@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === 打包 Epic 免费游戏领取 v2.0.0 (Windows) ===
pip install -r requirements.txt pyinstaller
pyinstaller --clean --noconfirm EpicClaimer.spec
if exist "C:\Program Files (x86)\NSIS\makensis.exe" (
    "C:\Program Files (x86)\NSIS\makensis.exe" installer.nsi
    echo [完成] 已生成安装包: Epic免费游戏领取-安装程序-2.0.0.exe
) else (
    echo [完成] 已生成绿色免安装目录: dist\Epic免费游戏领取\
    echo [提示] 如需生成 NSIS 安装程序，请安装 NSIS 后运行: makensis installer.nsi
)
pause
