# Work → Claude Review

ChatGPT Work에서 시작한 설계 검토를 GitHub 이슈를 통해 Claude에 넘기고, 이슈 댓글에서 답을 회수하는 작은 워크플로입니다.

Start a design review in ChatGPT Work, send it through a GitHub issue, and read Claude’s reply on that issue. The workflow sends the issue title and body to the Claude Messages API and posts the reply as one comment.

## 체험하기

GitHub 기본 브랜치에 `.github/workflows/claude-review.yml`과 `scripts/claude_review.py`를 추가하고 Actions와 Issues를 활성화합니다. 개인 저장소 소유자가 다음 이슈를 열면 고정된 예시 응답이 댓글로 달립니다. 이 단계에는 Claude API 키가 필요하지 않습니다.

**이슈 제목** `[claude-demo] 읽기 전환 검토`

**이슈 본문**

> 기존 설정과 새 설정을 동시에 기록합니다. 24시간 후 새 설정을 읽도록 바꿉니다.
> 전환 전에 확인할 조건과 롤백 기준을 검토해 주세요.

응답에 **Fixture only**가 표시됩니다. Actions 수행 기록에는 이슈 댓글을 등록한 단계가 표시됩니다.

[공개 데모 댓글 보기](https://github.com/chaja1830/work-claude-review/issues/1#issuecomment-7366252654)

로컬에서 같은 예시와 테스트를 실행할 수 있습니다. Python 3.10 이상이 필요합니다.

```bash
python3 scripts/claude_review.py --demo
python3 -m unittest discover -s tests -v
```

## 실제 Claude 검토

1. 해당 저장소의 **Settings → Secrets and variables → Actions**에서 Claude API 키를 `ANTHROPIC_API_KEY` 시크릿으로 설정합니다. Claude API 사용량에 따라 과금됩니다.
2. 기본 모델은 `claude-sonnet-5-5`입니다. 다른 모델을 사용하려면 Actions 변수 `CLAUDE_MODEL`에 API 모델 ID를 지정합니다.
3. 제목이 `[claude-review] `로 시작하는 새 이슈를 열고, 검토할 설계안과 확인하고 싶은 지점을 본문에 넣습니다. 이슈 본문 전체가 Anthropic으로 전송됩니다.
4. 이슈 이벤트가 발생하지 않았다면 **Actions → Claude issue review → Run workflow**에서 기본 브랜치와 이슈 번호를 선택합니다.

기본 요청자는 저장소 소유자입니다. 조직 저장소 또는 별도 GitHub 앱에서 요청하려면 Actions 변수 `CLAUDE_REVIEW_ACTORS`에 요청을 허용할 실제 계정명을 쉼표로 구분해 넣습니다. 예시 앱 이름을 추측해서 등록하는 대신, 실제 이슈 작성자 계정을 확인합니다.

## ChatGPT Work에서 쓰기

GitHub를 연결한 Work 채팅에서 다음처럼 요청합니다.

> 이 설계안에서 전환 실패 조건과 롤백 기준을 Claude에게 검토받아줘. 내가 지정한 GitHub 저장소에 [claude-review] 이슈를 열고, 검토에 필요한 내용만 본문에 넣어. 이슈의 Claude 리뷰 댓글을 읽은 후 검토 근거와 우리가 수정할 점을 이 채팅에 정리해줘.

Work는 이슈 생성과 댓글 회수를 맡습니다. 실제 검토는 GitHub Actions에서 실행됩니다. 검토 댓글에 **Review failed**가 표시되면 오류 원인을 바로잡고 새 이슈로 다시 요청합니다.

이슈마다 모델을 한 번만 호출하도록 실행을 직렬화하고 호출 전에 댓글을 등록합니다. 실행이 중간에 중단돼 **Review started**에서 멈추면 기존 실행을 확인한 뒤, 중복 과금 가능성을 감안해 새 이슈로 다시 검토할 수 있습니다. 이슈 본문은 최대 12,000 UTF-8 바이트, 한 번의 출력은 최대 2,000 토큰입니다. 검토에 쓸 코드나 로그는 이슈 본문에 필요한 범위만 가져옵니다.

## English quick start

Copy the workflow and Python script to your default branch. Open an issue titled `[claude-demo] Check rollback plan` with the sample above to exercise the no-key fixture. For live reviews, set `ANTHROPIC_API_KEY` in Actions secrets and use the `[claude-review] ` title prefix. Only the repository owner and accounts in `CLAUDE_REVIEW_ACTORS` can request reviews. Give ChatGPT Work the repository name and ask it to open the issue and summarize its review comment in your chat.

## License

MIT
