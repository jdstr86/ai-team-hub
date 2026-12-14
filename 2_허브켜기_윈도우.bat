@echo off
chcp 65001 > nul
set PYTHONUTF8=1
cd /d "%~dp0"
rem AI 허브 켜기 (윈도우) - 이 창을 닫거나 PC가 잠들면 허브도 멈춰요, 끄려면 Ctrl+C
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
if not exist config.json goto nosetup
if not exist .env goto nosetup
%PY% hub.py --check
echo.
echo 허브를 켜요
%PY% hub.py --open
pause
exit /b 0
:nosetup
echo 아직 설정 전이에요, 1_처음설정_윈도우.bat 을 먼저 실행해 주세요
pause
