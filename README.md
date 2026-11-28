# 삼행시마스터 자동 게시 봇

구글 트렌드(한국) 인기 검색어 → Gemini로 삼행시 작성 → 1080x1080 카드 → 인스타그램 게시.

- `bot.py` 본체, `render_card.py` 카드 그리기, `check_token.py` 토큰 확인(읽기 전용)
- GitHub Actions: `토큰 확인`, `삼행시 게시` (Actions 탭에서 수동 실행 가능)
- 필요한 Secrets: `IG_TOKEN`, `GEMINI_API_KEY`
- 글꼴: Pretendard (SIL Open Font License)
