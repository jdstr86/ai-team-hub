#!/bin/bash
# AI 허브 처음 설정 (맥) - 더블클릭하거나, 터미널에 bash 를 쓰고 한 칸 띄운 뒤 이 파일을 끌어다 놓고 엔터
cd "$(dirname "$0")" || exit 1
echo "AI 허브 폴더: $(pwd)"
# 압축을 풀면 파일이 잠기거나 '인터넷에서 받은 파일' 표시가 붙어 저장이 안 되는 문제 풀기
chflags -R nouchg . 2>/dev/null
xattr -dr com.apple.quarantine . 2>/dev/null
chmod -R u+w . 2>/dev/null
chmod +x ./*.command 2>/dev/null
if ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1; then
  echo ""
  echo "파이썬 3가 없어요"
  echo "python.org 에서 macOS용 Python 3를 설치하거나, 방금 뜬 '개발자 도구 설치' 창에서 설치한 뒤 이 파일을 다시 열어 주세요"
  read -n 1 -s -r -p "아무 키나 누르면 끝나요"
  exit 1
fi
echo "내부 점검 중..."
if ! python3 hub.py --test > /dev/null 2>&1; then
  python3 hub.py --test
  echo "내부 점검에 실패했어요, 위 내용을 캡처해서 GitHub Issues에 남겨 주세요"
  read -n 1 -s -r -p "아무 키나 누르면 끝나요"
  exit 1
fi
echo "내부 점검 통과"
python3 hub.py --setup && python3 hub.py --check
echo ""
echo "이제 '2_허브켜기_맥.command'를 더블클릭하면 허브가 켜져요"
read -n 1 -s -r -p "아무 키나 누르면 끝나요"
echo ""
