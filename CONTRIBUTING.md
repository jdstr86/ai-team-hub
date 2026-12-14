# 함께 만들기 / Contributing

고마워요 / Thanks for helping

## 규칙 / Rules
- 파이썬 표준 라이브러리만 써요 (pip 설치가 필요한 패키지는 넣지 않아요)
  Standard library only, no third-party packages
- 파이썬 3.8 에서도 돌아가야 해요 / Must run on Python 3.8+
- 보내기 전에 두 시험이 모두 통과해야 해요 / Both self-tests must pass
  ```
  python3 hub.py --test
  python3 notion_import.py --test
  ```
- 새 기능에는 `--test` 안에 시험을 하나 이상 더해 주세요 / Add a check to `--test` for new features
- 토큰·채팅 ID·개인 기록을 코드나 이슈에 넣지 마세요 / Never commit tokens, chat IDs or personal logs

## 할 일 후보 / Good first issues
- 영어 안내 문구 (지금 허브 메시지는 한국어만) / English UI messages
- 윈도우 자동 실행 / Windows auto-start
- 텔레그램 말고 다른 메신저 어댑터 / Adapters for other messengers
