#!/bin/bash
# AI 허브 자동 실행 끄기 (맥)
LABEL="com.aihub.hub"
PL="$HOME/Library/LaunchAgents/$LABEL.plist"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || launchctl unload -w "$PL" 2>/dev/null
rm -f "$PL"
echo "자동 실행을 껐어요, 이제 허브는 '2_허브켜기_맥.command'로 켤 때만 돌아요"
read -n 1 -s -r -p "아무 키나 누르면 끝나요"
echo ""
