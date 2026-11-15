; Windows installer of the PyInstaller onedir app (nmr5_rtu.exe + _internal).
; Built by build_python_w11.ps1:
;   makensis /DAPP_VERSION=<version> /DAPP_DIR=<onedir folder> /DOUT_FILE=<installer.exe> nmr5_rtu_installer.nsi
Unicode true
!define APP_NAME "NMR5 RTU"
!define APP_EXE "nmr5_rtu.exe"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\nmr5-rtu-pyqt"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "${OUT_FILE}"
; Version resource of the installer exe (Properties > Details).
VIProductVersion "${APP_VERSION}.0"
VIFileVersion "${APP_VERSION}.0"
VIAddVersionKey "ProductName" "${APP_NAME}"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "FileVersion" "${APP_VERSION}"
VIAddVersionKey "FileDescription" "NMR5 RTU (PyQt6) installer"
VIAddVersionKey "CompanyName" "Mauricio Menon"
VIAddVersionKey "LegalCopyright" "Mauricio Menon"
InstallDir "$PROGRAMFILES64\nmr5-rtu-pyqt"
RequestExecutionLevel admin
SetCompressor /SOLID lzma
Page directory
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles

Section
  SetShellVarContext all
  SetRegView 64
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
  RMDir /r "$INSTDIR\_internal"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKLM "${UNINSTALL_KEY}"
SectionEnd
