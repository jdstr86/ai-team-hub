@echo off
chcp 65001 > nul
set PYTHONUTF8=1
cd /d "%~dp0"
rem AI 허브 처음 설정 (윈도우)
set "PY=python"
where py >nul 2>nul && set "PY=py -3"
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >nul 2>nul
if errorlevel 1 (
  echo 파이썬 3가 없어요, python.org 에서 Windows용 Python 3를 설치할 때 Add python.exe to PATH 를 꼭 체크해 주세요
  pause
  exit /b 1
)
echo 내부 점검 중...
%PY% hub.py --test >nul 2>nul
if errorlevel 1 (
  %PY% hub.py --test
  echo 내부 점검에 실패했어요, 위 내용을 캡처해서 GitHub Issues에 남겨 주세요
  pause
  exit /b 1
)
echo 내부 점검 통과
%PY% hub.py --setup
if not errorlevel 1 %PY% hub.py --check
echo.
echo 이제 2_허브켜기_윈도우.bat 을 더블클릭하면 허브가 켜져요
pause
