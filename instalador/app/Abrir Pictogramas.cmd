@echo off
setlocal
set "PERFIL="
rem Abre la herramienta instalada en este PC (no necesita internet)
set "HTML=%LOCALAPPDATA%\PinguinoPictogramas\Pinguino_Pictogramas.html"
if not exist "%HTML%" set "HTML=%~dp0Pinguino_Pictogramas.html"
set "FURL=file:///%HTML:\=/%"
set "EDGE=%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE%" set "EDGE=%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
if exist "%EDGE%" (
  start "" "%EDGE%" --app="%FURL%%PERFIL%"
) else (
  start "" "%HTML%"
)
