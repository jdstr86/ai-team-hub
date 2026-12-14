#!/bin/bash
# AI 허브 자동 실행 켜기 (맥) - 로그인하면 허브가 저절로 켜지고, 멈추면 30초 뒤 다시 켜져요
# 끄려면 '4_자동실행_끄기_맥.command'
cd "$(dirname "$0")" || exit 1
DIR="$(pwd)"
LABEL="com.aihub.hub"
PL="$HOME/Library/LaunchAgents/$LABEL.plist"
UIDN="$(id -u)"
pause() { read -n 1 -s -r -p "아무 키나 누르면 끝나요"; echo ""; }

if [ ! -f config.json ] || [ ! -f .env ] || [ ! -f hub.py ]; then
  echo "아직 설정 전이에요, '1_처음설정_맥.command'를 먼저 열어 주세요"; pause; exit 1
fi
PY="$(command -v python3)"
if [ -z "$PY" ] || ! "$PY" -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1; then
  echo "파이썬 3.8 이상을 못 찾았어요"; pause; exit 1
fi
case "$DIR" in
  "$HOME/Downloads"*|"$HOME/Desktop"*|"$HOME/Documents"*)
    echo "알림: 이 폴더는 다운로드·데스크톱·문서 폴더 안에 있어요"
    echo "맥 보안 설정 때문에 자동 실행된 허브가 이 폴더를 못 읽을 수 있어요"
    echo "켜 본 뒤 안 되면 이 스크립트가 알려 드려요, 그때는 폴더를 홈 폴더로 옮기는 게 가장 쉬워요"
    echo "";;
esac

echo "맥이 저절로 잠들지 않게 할까요?"
echo "  1) 전원에 연결돼 있을 때만 깨어 있기 (추천)"
echo "  2) 배터리일 때도 깨어 있기 (배터리가 빨리 닳아요)"
echo "  3) 잠들기 막지 않기"
read -r -p "번호 (엔터는 1): " A
case "$A" in
  2) CAF="-i -s"; CAFKO="배터리일 때도 깨어 있음";;
  3) CAF=""; CAFKO="잠들기 안 막음";;
  *) CAF="-s"; CAFKO="전원 연결 중에만 깨어 있음";;
esac

esc() { printf '%s' "$1" | sed -e 's/&/\&amp;/g' -e 's/</\&lt;/g' -e 's/>/\&gt;/g'; }
ARGS=""
if [ -n "$CAF" ]; then
  ARGS="<string>/usr/bin/caffeinate</string>"
  for a in $CAF; do ARGS="$ARGS<string>$a</string>"; done
fi
ARGS="$ARGS<string>$(esc "$PY")</string><string>-u</string><string>$(esc "$DIR/hub.py")</string><string>--service</string>"
mkdir -p "$HOME/Library/LaunchAgents" logs
cat > "$PL" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>$ARGS</array>
  <key>WorkingDirectory</key><string>$(esc "$DIR")</string>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>30</integer>
  <key>StandardOutPath</key><string>$(esc "$DIR/logs/launchd.log")</string>
  <key>StandardErrorPath</key><string>$(esc "$DIR/logs/launchd.log")</string>
  <key>EnvironmentVariables</key><dict><key>PYTHONIOENCODING</key><string>utf-8</string><key>LANG</key><string>ko_KR.UTF-8</string></dict>
</dict></plist>
PLIST
plutil -lint "$PL" >/dev/null || { echo "설정 파일을 못 만들었어요"; pause; exit 1; }

launchctl bootout "gui/$UIDN/$LABEL" 2>/dev/null
launchctl bootstrap "gui/$UIDN" "$PL" 2>/dev/null || launchctl load -w "$PL"
echo "자동 실행을 켰어요, 확인 중이에요..."
sleep 8
if tail -n 30 logs/launchd.log 2>/dev/null | grep -qi "operation not permitted"; then
  echo ""
  echo "맥 보안 설정이 이 폴더 읽기를 막았어요"
  echo "가장 쉬운 방법: '4_자동실행_끄기_맥.command'를 연 뒤, 폴더를 홈 폴더로 옮기고 거기서 이 파일을 다시 열어 주세요"
  echo "예: mv \"$DIR\" ~/ai-hub"
elif launchctl print "gui/$UIDN/$LABEL" 2>/dev/null | grep -q "state = running"; then
  if tail -n 30 logs/launchd.log 2>/dev/null | grep -q "기다려요"; then
    echo "터미널에서 켠 허브가 이미 돌고 있어요, 그 창에서 control+C로 끄면 자동 실행 쪽이 30초 안에 이어받아요"
  else
    echo "허브가 자동으로 돌고 있어요 ($CAFKO)"
    echo "이제 터미널 창을 닫아도 되고, 로그인하면 저절로 켜져요, 멈추면 30초 뒤 다시 켜져요"
  fi
else
  echo "아직 안 켜졌어요, logs/launchd.log 마지막 줄을 확인해 주세요:"
  tail -n 5 logs/launchd.log 2>/dev/null
fi
echo ""
echo "한계: 맥을 끄거나 노트북 덮개를 닫으면 허브도 멈추고, 그동안은 경보도 못 보내요"
pause
