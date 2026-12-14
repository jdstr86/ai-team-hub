#!/bin/bash
# AI 허브 켜기 (맥) - 이 창을 닫거나 맥이 잠들면 허브도 멈춰요, 끄려면 이 창에서 control+C
cd "$(dirname "$0")" || exit 1
chflags -R nouchg . 2>/dev/null
xattr -dr com.apple.quarantine . 2>/dev/null
if [ ! -f config.json ] || [ ! -f .env ]; then
  echo "아직 설정 전이에요, '1_처음설정_맥.command'를 먼저 열어 주세요"
  read -n 1 -s -r -p "아무 키나 누르면 끝나요"
  exit 1
fi
python3 hub.py --check || echo "확인 필요 항목이 있지만 일단 켜 볼게요"
echo ""
echo "허브를 켜요 (켜져 있는 동안 맥이 잠들지 않게 해 둘게요)"
caffeinate -i python3 hub.py --open
echo ""
read -n 1 -s -r -p "허브가 멈췄어요, 아무 키나 누르면 창을 닫아요"
echo ""
