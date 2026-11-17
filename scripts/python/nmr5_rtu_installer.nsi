; Windows installer of the PyInstaller onedir app (<slug>.exe + _internal).
; Built by build_python_w11.ps1:
;   makensis "/DAPP_NAME=<display name>" /DAPP_SLUG=<slug> /DAPP_VERSION=<version> /DAPP_DIR=<onedir folder>
;            /DOUT_FILE=<installer.exe> nmr5_rtu_installer.nsi
Unicode true
!include "LogicLib.nsh"
!define APP_EXE "${APP_SLUG}.exe"
!define UNINSTALL_ROOT "Software\Microsoft\Windows\CurrentVersion\Uninstall"
!define UNINSTALL_KEY "${UNINSTALL_ROOT}\${APP_SLUG}"
; Uninstall key of the releases before the rename (0.2.x, installed in Program Files\nmr5-rtu-pyqt).
!define OLD_UNINSTALL_KEY "${UNINSTALL_ROOT}\nmr5-rtu-pyqt"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "${OUT_FILE}"
; Version resource of the installer exe (Properties > Details).
VIProductVersion "${APP_VERSION}.0"
VIFileVersion "${APP_VERSION}.0"
VIAddVersionKey "ProductName" "${APP_NAME}"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "FileVersion" "${APP_VERSION}"
VIAddVersionKey "FileDescription" "${APP_NAME} installer"
VIAddVersionKey "CompanyName" "Mauricio Menon"
VIAddVersionKey "LegalCopyright" "Mauricio Menon"
InstallDir "$PROGRAMFILES64\${APP_NAME}"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
Page directory
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section
  SetShellVarContext all
  SetRegView 64
  ; Upgrade from the old name: run its uninstaller silently so two copies never stay installed.
  ReadRegStr $0 HKLM "${OLD_UNINSTALL_KEY}" "UninstallString"
  ReadRegStr $1 HKLM "${OLD_UNINSTALL_KEY}" "InstallLocation"
  ${If} $0 != ""
  ${AndIf} $1 != ""
    ; _?= makes the uninstaller run in place (and wait), so it cannot delete itself or the folder.
    ExecWait '$0 /S _?=$1'
    Delete "$1\uninstall.exe"
    ; Not recursive: files the user put in the old folder are kept.
    RMDir "$1"
  ${EndIf}
  ; An upgrade must not keep stale files of the previous runtime.
  RMDir /r "$INSTDIR\_internal"
  SetOutPath "$INSTDIR"
  File /r "${APP_DIR}\*.*"
  CreateShortCut "$SMPROGRAMS\${APP_NAME}.lnk" "$INSTDIR\${APP_EXE}"
  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "DisplayName" "${APP_NAME}"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "Publisher" "Mauricio Menon"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\${APP_EXE}"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKLM "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegDWORD HKLM "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKLM "${UNINSTALL_KEY}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  SetShellVarContext all
  SetRegView 64
  Delete "$SMPROGRAMS\${APP_NAME}.lnk"
  ; Only what the installer wrote: the folder itself goes away only when empty.
  Delete "$INSTDIR\${APP_EXE}"
  Delete "$INSTDIR\LICENSE"
  RMDir /r "$INSTDIR\_internal"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKLM "${UNINSTALL_KEY}"
SectionEnd
