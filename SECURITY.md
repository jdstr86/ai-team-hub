# 보안 / Security

- 봇 토큰은 `.env` 에만 저장돼요, 절대 이슈·PR·채팅에 붙이지 마세요
  Your bot token lives only in `.env`. Never paste it in issues, PRs or chats
- 토큰이 새어 나갔다면 바로 @BotFather 에서 `/revoke` 로 폐기하고 새로 받아요
  If a token leaks, revoke it in @BotFather right away
- 허브의 보안 문제를 찾았다면 공개 이슈 말고 GitHub 의 **Security → Report a vulnerability** 로 알려 주세요
  Please report vulnerabilities privately via GitHub Security Advisories, not public issues

허브가 지키는 것 / What the hub enforces
- 대표(owner_id) 한 사람이 쓴 글만 일로 받아요 / Only the owner's messages become tasks
- 게시·결제·삭제는 승인 버튼으로만 / Publishing, payments and deletions need an approval button
- 현황판은 127.0.0.1 에만 열리고 Host 머리글을 확인해요 / Dashboard binds to 127.0.0.1 and checks the Host header
