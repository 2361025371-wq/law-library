Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "x64.nsh"
Name "法律法规库"
OutFile "..\..\outputs\法律法规库-2.0.3-Windows-x64-安装包.exe"
InstallDir "$LOCALAPPDATA\Programs\NationalLaws"
InstallDirRegKey HKCU "Software\NationalLaws" "InstallDir"
RequestExecutionLevel user
SetCompressor lzma
SetDatablockOptimize on
ShowInstDetails show
ShowUninstDetails show
BrandingText "法律法规库 · 离线安装版"
VIProductVersion "2.0.3.0"
VIAddVersionKey /LANG=2052 "ProductName" "法律法规库"
VIAddVersionKey /LANG=2052 "FileDescription" "法律法规库离线安装程序（非官方个人项目）"
VIAddVersionKey /LANG=2052 "FileVersion" "2.0.3"
VIAddVersionKey /LANG=2052 "LegalCopyright" "原产品及数据权利说明见 NOTICE.md"
!define MUI_ICON "app-icon.ico"
!define MUI_UNICON "app-icon.ico"
!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TITLE "安装法律法规库"
!define MUI_WELCOMEPAGE_TEXT "本软件为个人独立开发的非官方法律法规检索工具，采用本地离线数据快照，仅供法律学习、学术研究及法规查询参考，不构成正式法律意见。$\r$\n$\r$\n数据受采集时间、来源及技术处理影响，不保证完整、准确、实时或现行有效；法律适用请以有权机关正式公布的现行有效文本为准。指导案例已经脱敏处理，并非未经修改的官方原文。$\r$\n$\r$\n本安装包未进行代码签名，Windows 可能提示未知发布者；请核对发布页公布的 SHA-256 校验值。安装即表示您已阅读并同意随包提供的《使用声明》（安装后见 legal 目录）。请准备至少 6 GB 可用空间。"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\law-library.exe"
!define MUI_FINISHPAGE_RUN_TEXT "打开法律法规库"
!define MUI_FINISHPAGE_SHOWREADME "$INSTDIR\使用说明.txt"
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED
!define MUI_FINISHPAGE_TEXT "安装完成。$\r$\n$\r$\n接入 AI 客户端时，请复制安装目录 mcp-config.json 中的配置，或从工作台的 MCP 接入页面复制。$\r$\n$\r$\n完整声明、第三方许可与数据来源记录位于安装目录 legal 子目录，可从开始菜单“法律声明与第三方许可”打开。"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH
!insertmacro MUI_LANGUAGE "SimpChinese"

Var TestMode

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "此安装包需要 64 位 Windows 10 或更新系统。"
    Abort
  ${EndIf}
  SetShellVarContext current
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/TESTMODE" $1
  ${IfNot} ${Errors}
    StrCpy $TestMode "1"
  ${EndIf}
FunctionEnd

Function .onVerifyInstDir
  ${GetRoot} "$INSTDIR" $0
  ${If} $INSTDIR == "$0\"
  ${OrIf} $INSTDIR == "$WINDIR"
  ${OrIf} $INSTDIR == "$PROFILE"
  ${OrIf} $INSTDIR == "$LOCALAPPDATA"
  ${OrIf} $INSTDIR == "$PROGRAMFILES"
  ${OrIf} $INSTDIR == "$PROGRAMFILES64"
    Abort
  ${EndIf}
FunctionEnd

Section "法律法规库（完整安装）"
  AddSize 3290000
  SetOutPath "$INSTDIR"
  IfFileExists "$INSTDIR\law-mcp.exe" 0 +3
    nsExec::ExecToLog '"$INSTDIR\law-mcp.exe" --stop'
    Pop $0
  SetOverwrite on
  File /r "dist\NationalLaws\*"
  SetCompress off
  File "payload.zip"
  SetCompress auto
  DetailPrint "正在解压完整法律库及原件，可能需要数分钟……"
  nsExec::ExecToLog /TIMEOUT=600000 '"$INSTDIR\law-mcp.exe" --install-payload "$INSTDIR\payload.zip"'
  Pop $0
  ${If} $0 != 0
    MessageBox MB_ICONSTOP "安装解压失败（$0）。请检查磁盘空间及目录权限，然后重新安装。"
    SetErrorLevel 1
    Abort
  ${EndIf}
  Delete "$INSTDIR\payload.zip"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ${If} $TestMode != "1"
    WriteRegStr HKCU "Software\NationalLaws" "InstallDir" "$INSTDIR"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NationalLaws" "DisplayName" "法律法规库"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NationalLaws" "DisplayVersion" "2.0.3"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NationalLaws" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NationalLaws" "DisplayIcon" "$INSTDIR\law-library.exe"
    WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NationalLaws" "UninstallString" '$\"$INSTDIR\Uninstall.exe$\"'
    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NationalLaws" "NoModify" 1
    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NationalLaws" "NoRepair" 1
    WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NationalLaws" "EstimatedSize" 3290000
    CreateDirectory "$SMPROGRAMS\法律法规库"
    CreateShortcut "$DESKTOP\法律法规库.lnk" "$INSTDIR\law-library.exe"
    CreateShortcut "$SMPROGRAMS\法律法规库\法律法规库.lnk" "$INSTDIR\law-library.exe"
    CreateShortcut "$SMPROGRAMS\法律法规库\停止法律法规库.lnk" "$INSTDIR\law-library.exe" "--stop"
    CreateShortcut "$SMPROGRAMS\法律法规库\MCP 配置.lnk" "$WINDIR\system32\notepad.exe" '$\"$INSTDIR\mcp-config.json$\"'
    CreateShortcut "$SMPROGRAMS\法律法规库\使用说明.lnk" "$INSTDIR\使用说明.txt"
    CreateShortcut "$SMPROGRAMS\法律法规库\法律声明与第三方许可.lnk" "$WINDIR\system32\notepad.exe" '$\"$INSTDIR\legal\THIRD_PARTY_LICENSES.md$\"'
    CreateShortcut "$SMPROGRAMS\法律法规库\卸载.lnk" "$INSTDIR\Uninstall.exe"
  ${Else}
    FileOpen $0 "$INSTDIR\.test-install" w
    FileClose $0
  ${EndIf}
SectionEnd

Section "Uninstall"
  SetShellVarContext current
  IfFileExists "$INSTDIR\.national-laws-install" +3 0
    MessageBox MB_ICONSTOP "未找到此产品的安装标记，已停止卸载。"
    Abort
  nsExec::ExecToLog '"$INSTDIR\law-mcp.exe" --stop'
  Pop $0
  Sleep 700
  IfFileExists "$INSTDIR\.test-install" skip_registration 0
  ReadRegStr $0 HKCU "Software\NationalLaws" "InstallDir"
  ${If} $0 == $INSTDIR
    DeleteRegKey HKCU "Software\NationalLaws"
    DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NationalLaws"
    Delete "$DESKTOP\法律法规库.lnk"
    Delete "$SMPROGRAMS\法律法规库\法律法规库.lnk"
    Delete "$SMPROGRAMS\法律法规库\停止法律法规库.lnk"
    Delete "$SMPROGRAMS\法律法规库\MCP 配置.lnk"
    Delete "$SMPROGRAMS\法律法规库\使用说明.lnk"
    Delete "$SMPROGRAMS\法律法规库\法律声明与第三方许可.lnk"
    Delete "$SMPROGRAMS\法律法规库\卸载.lnk"
    RMDir "$SMPROGRAMS\法律法规库"
  ${EndIf}
  skip_registration:
  !include "uninstall-files.nsh"
  Delete "$INSTDIR\mcp-config.json"
  Delete "$INSTDIR\.national-laws-install"
  Delete "$INSTDIR\.test-install"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
