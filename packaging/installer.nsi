Unicode True
!include "MUI2.nsh"
!include "LogicLib.nsh"

!define APP_NAME "Music Aligner"
!define APP_VERSION "0.3.0"
!define APP_EXE "MusicAligner.exe"
!define APP_ICON "MusicAligner.ico"
!define APP_PUBLISHER "@miaoNNNNNNNN"
!define REPO_ROOT "${__FILEDIR__}\.."
!define SOURCE_DIR "${REPO_ROOT}\dist\MusicAligner"
!define OUTPUT_FILE "${REPO_ROOT}\dist\MusicAlignerSetup_0.3.0.exe"
!define APP_ICON_SOURCE "${REPO_ROOT}\resources\icon.ico"
!define UNINSTALL_REG "Software\Microsoft\Windows\CurrentVersion\Uninstall\MusicAligner"

Name "${APP_NAME} ${APP_VERSION}"
OutFile "${OUTPUT_FILE}"
InstallDir "$LOCALAPPDATA\Programs\MusicAligner"
InstallDirRegKey HKCU "Software\MusicAligner" "InstallDir"
RequestExecutionLevel user
ShowInstDetails show

VIProductVersion "0.3.0.0"
VIAddVersionKey "ProductName" "${APP_NAME}"
VIAddVersionKey "FileVersion" "${APP_VERSION}"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "FileDescription" "Local playlist screenshot music file aligner"
VIAddVersionKey "LegalCopyright" "Copyright (c) 2027 @miaoNNNNNNNN"
VIAddVersionKey "CompanyName" "@miaoNNNNNNNN"

!define MUI_ABORTWARNING
!define MUI_ICON "${APP_ICON_SOURCE}"
!define MUI_UNICON "${APP_ICON_SOURCE}"
!define MUI_FINISHPAGE_RUN "$INSTDIR\${APP_EXE}"
!define MUI_FINISHPAGE_RUN_TEXT "Launch Music Aligner"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "English"

Section "Main program" SecMain
    SectionIn RO
    SetOutPath "$INSTDIR"
    File /r "${SOURCE_DIR}\*.*"
    File "/oname=LICENSE.txt" "${SOURCE_DIR}\_internal\LICENSE"
    ; Standalone shortcut icon: gives Explorer a fresh icon path so a cached old EXE icon
    ; from a previous install cannot stick to the desktop shortcut.
    File "/oname=${APP_ICON}" "${APP_ICON_SOURCE}"

    WriteRegStr HKCU "Software\MusicAligner" "InstallDir" "$INSTDIR"
    WriteRegStr HKCU "${UNINSTALL_REG}" "DisplayName" "${APP_NAME}"
    WriteRegStr HKCU "${UNINSTALL_REG}" "DisplayVersion" "${APP_VERSION}"
    WriteRegStr HKCU "${UNINSTALL_REG}" "Publisher" "${APP_PUBLISHER}"
    WriteRegStr HKCU "${UNINSTALL_REG}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${UNINSTALL_REG}" "DisplayIcon" "$INSTDIR\${APP_ICON}"
    WriteRegStr HKCU "${UNINSTALL_REG}" "UninstallString" "$\"$INSTDIR\Uninstall.exe$\""
    WriteRegDWORD HKCU "${UNINSTALL_REG}" "NoModify" 1
    WriteRegDWORD HKCU "${UNINSTALL_REG}" "NoRepair" 1
    WriteUninstaller "$INSTDIR\Uninstall.exe"

    CreateDirectory "$SMPROGRAMS\Music Aligner"
    CreateShortCut "$SMPROGRAMS\Music Aligner\Music Aligner.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_ICON}" 0
    CreateShortCut "$SMPROGRAMS\Music Aligner\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
    CreateShortCut "$DESKTOP\Music Aligner.lnk" "$INSTDIR\${APP_EXE}" "" "$INSTDIR\${APP_ICON}" 0
    ; Notify the shell so Explorer reloads shortcut icons immediately after install/upgrade.
    System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0x0, p 0, p 0)'
SectionEnd

Section "Uninstall"
    Delete "$DESKTOP\Music Aligner.lnk"
    Delete "$SMPROGRAMS\Music Aligner\Music Aligner.lnk"
    Delete "$SMPROGRAMS\Music Aligner\Uninstall.lnk"
    RMDir "$SMPROGRAMS\Music Aligner"
    DeleteRegKey HKCU "${UNINSTALL_REG}"
    DeleteRegKey HKCU "Software\MusicAligner"
    RMDir /r "$INSTDIR"
SectionEnd
