; What the Windows installer does beyond what electron-builder's own does.

!macro customInstall
  ; Links that begin with ocsr://. What comes after -- is never taken for a switch.
  WriteRegStr HKCU "Software\Classes\ocsr" "" "URL:ocsr"
  WriteRegStr HKCU "Software\Classes\ocsr" "URL Protocol" ""
  WriteRegStr HKCU "Software\Classes\ocsr\DefaultIcon" "" "$appExe,0"
  WriteRegStr HKCU "Software\Classes\ocsr\shell\open\command" "" '"$appExe" -- "%1"'
  ; electron-builder keeps a copy of the installer for its own way of updating. Ours (update.js) has no use for it.
  Delete "$LOCALAPPDATA\${APP_INSTALLER_STORE_FILE}"
  RMDir "$LOCALAPPDATA\ocsr-updater"
!macroend

; Everything of the app goes, but not when a newer version takes its place. The work is on the machine, not here.
!macro customUnInstall
  ${ifNot} ${isUpdated}
    DeleteRegKey HKCU "Software\Classes\ocsr"
    RMDir /r "$LOCALAPPDATA\ocsr"
  ${endIf}
!macroend
