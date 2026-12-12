!include "MUI2.nsh"
Unicode True

Name "Epic免费游戏领取 2.0.0"
OutFile "Epic免费游戏领取-安装程序-2.0.0.exe"
InstallDir "$LOCALAPPDATA\Epic免费游戏领取"
RequestExecutionLevel user
SetCompressor /SOLID lzma

!define MUI_ICON "assets\app.ico"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_LANGUAGE "SimpChinese"

Section "Install"
  SetOutPath "$INSTDIR"
  File /r "dist\Epic免费游戏领取\*.*"
  CreateShortCut "$DESKTOP\Epic免费游戏领取.lnk" "$INSTDIR\Epic免费游戏领取.exe" "" "$INSTDIR\_internal\assets\app.ico"
  CreateDirectory "$SMPROGRAMS\Epic免费游戏领取"
  CreateShortCut "$SMPROGRAMS\Epic免费游戏领取\Epic免费游戏领取.lnk" "$INSTDIR\Epic免费游戏领取.exe"
  WriteUninstaller "$INSTDIR\uninstall.exe"
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\Epic免费游戏领取.lnk"
  RMDir /r "$SMPROGRAMS\Epic免费游戏领取"
  RMDir /r "$INSTDIR"
SectionEnd
