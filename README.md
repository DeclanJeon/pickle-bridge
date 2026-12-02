# pickle-bridge 🥒

**폰의 피클(Pickle) AI 비서에게 터미널과 AI 에이전트에서 일을 맡기는 CLI.**

피클은 모바일 전용이라 PC용 앱·API가 없습니다. 이 도구는 **구글 시트를 우편함으로 쓰는 다리**를 만들어 줍니다.

```
터미널 / AI 에이전트
   │  pickle ask "..."
   ▼
Apps Script 웹앱 (HTTP API)
   │  Tasks 탭에 행 추가 (Status=pending)
   ▼
구글 시트  ◀── 5분마다 확인 ──  폰의 피클 앱
   │                              └ 결과를 Reply / Result 에 기록, Status=done
   ▼
PC 가 폴링해서 답변 출력
```

- PC 쪽에 구글 로그인·OAuth·서비스 계정이 **필요 없습니다** (웹앱 URL + TOKEN 만).
- 폰의 피클 계정을 그대로 씁니다. 새 가입 없음.
- 지연: 보통 5분 이내(피클 확인 주기).

## 설치

```bash
pipx install pickle-bridge        # 가장 간단
uv tool install pickle-bridge     # uv 사용자
pip install pickle-bridge         # 가상환경 안에서
```

소스에서 설치(개발):
```bash
pipx install .        # 또는: uv tool install --editable .
```

설치하면 두 명령이 생깁니다: `pickle`, `pickle-mcp`.
PyPI: https://pypi.org/project/pickle-bridge/

## 빠른 시작 (4단계, 약 5분)

```bash
pickle setup
```

마법사가 **TOKEN 을 만들어 `Code.gs` 를 현재 폴더에 저장**하고, 아래를 순서대로 안내합니다.

1. https://sheets.new 로 새 스프레드시트 생성 (탭 이름 `Tasks` 권장 — 없으면 자동 생성)
2. 시트 → **확장 프로그램 → Apps Script** → 기본 코드 삭제 → `Code.gs` 내용 전체 붙여넣기
3. **배포 → 새 배포 → 유형: 웹 앱** / 실행: 나 / 액세스: **모든 사용자** → `.../exec` 주소 복사
4. 그 주소를 마법사에 입력 → 연결 확인 → **피클 앱에 붙여넣을 문장**을 출력/클립보드 복사

폰의 피클 앱에 그 문장(시트 링크 포함)을 보내면 피클이 5분 주기로 시트를 확인하기 시작합니다.
(피클 앱에 구글 연동이 안 되어 있으면 "구글 연동해 줘"라고 먼저 말하세요.)

확인:
```bash
pickle ping
pickle ask "오늘 서울 날씨 알려줘" --wait 900
```

## 명령어

| 명령 | 설명 |
|---|---|
| `pickle setup` | 설정 마법사 (Code.gs 생성, 토큰 발급, 연결 확인) |
| `pickle ask "할 일"` | 일 맡기고 결과까지 대기 (기본 900초) |
| `pickle ask "..." --no-wait` | 접수만 하고 id 출력 |
| `pickle list` / `pickle show <id>` | 목록 / 한 건 상세 |
| `pickle cancel <id>` | 대기 작업 취소 |
| `pickle ping` | 연결 확인 |
| `pickle doctor` | 설정·연결·대기 적체 점검 |
| `pickle prompt --sheet <시트URL> --copy` | 피클에 보낼 연결 문장 출력·복사 |
| `pickle config` | 현재 설정 확인 (토큰 마스킹) |
| `pickle mcp` / `pickle-mcp` | MCP 서버 실행 (에이전트 연동) |

종료 코드: `0` 완료 · `2` 피클이 실패/확인필요로 표시 · `3` 시간 초과 · `1` 오류

설정 파일 위치:
- Linux `~/.config/pickle-bridge/config.json`
- macOS `~/Library/Application Support/pickle-bridge/config.json`
- Windows `%APPDATA%\pickle-bridge\config.json`

`PICKLE_BRIDGE_HOME` 환경변수로 위치를 바꿀 수 있습니다.

## AI 에이전트에서 쓰기 (MCP)

`pickle-mcp` 는 stdio MCP 서버입니다. 도구 3개를 제공합니다.

| 도구 | 인자 | 동작 |
|---|---|---|
| `pickle_ask` | `task`, `wait_seconds`(600), `category` | 맡기고 결과까지 대기 |
| `pickle_status` | `id?`, `limit?` | 특정 작업 또는 최근 목록 |
| `pickle_cancel` | `id` | 취소 표시 |

free-pi / Claude Desktop 등에 등록:
```json
{
  "mcpServers": {
    "pickle": { "command": "pickle-mcp" }
  }
}
```
그러면 에이전트에게 "피클에게 물어봐: ○○" 이라고 말하면 됩니다.

### 런타임별 등록 예시

| 런타임 | 설정 파일 / 명령 |
|---|---|
| free-pi | `~/.free-pi/agent/mcp.json` → `mcpServers.pickle = {"command": "pickle-mcp"}` |
| Claude Code | `claude mcp add --scope user pickle pickle-mcp` |
| Codex | `~/.codex/config.toml` → `[mcp_servers.pickle]` / `command = "pickle-mcp"` / `args = []` |
| opencode | `opencode.jsonc` → `"mcp": {"pickle": {"type": "local", "command": ["pickle-mcp"], "enabled": true}}` |
| Hermes | `~/.hermes/config.yaml` → `mcp_servers: {pickle: {command: pickle-mcp, args: []}}` |
| Gemini CLI | `~/.gemini/settings.json` → `mcpServers.pickle = {"command": "pickle-mcp"}` |

GUI로 실행되는 앱은 PATH를 상속받지 않을 수 있으므로, 그런 환경에서는
`/home/<user>/.local/bin/pickle-mcp` 처럼 **절대 경로**를 쓰는 편이 안전합니다.

## 보안

- 웹앱이 "모든 사용자" 액세스입니다. **URL + TOKEN 이 곧 비밀번호**이므로 공유·커밋 금지.
- 노출됐다면 `Code.gs` 의 `TOKEN` 을 바꿔 재배포하고 `pickle config --token '<새 토큰>'` 으로 갱신하세요.
- 결제·본인인증·최종 확정 같은 일은 피클이 임의로 하지 않고 "확인 필요"로 남깁니다(프롬프트에 규칙 포함).
- 시트에는 요청/응답 내용이 남습니다. 민감한 개인정보는 넣지 마세요.

## 문제 해결

| 증상 | 조치 |
|---|---|
| `unauthorized` | Apps Script 의 `TOKEN` 과 설정 파일의 토큰이 같은지 확인 |
| `JSON 이 아닌 응답` / `액세스 거부됨` | 브라우저에서 배포 URL을 열어 '허용' 1회, 배포 액세스가 '모든 사용자'인지 확인 |
| `pending` 에서 멈춤 | 폰 피클에 연결 문장을 다시 보내 5분 스케줄 재등록. `pickle doctor` 로 적체 확인 |
| 코드를 고친 뒤 | Apps Script 에 새 코드를 붙이고 **배포 → 배포 관리 → 편집 → 새 버전** |

## 개발

```bash
uv venv && uv pip install -e . pytest
.venv/bin/python -m pytest -q
```

구조:
```
src/pickle_bridge/
  cli.py       명령줄 (argparse)
  wizard.py    pickle setup, Code.gs/프롬프트 생성, 클립보드
  client.py    웹앱 HTTP 클라이언트 (표준 라이브러리만)
  config.py    OS별 설정 파일
  mcp.py       MCP 서버 (stdio JSON-RPC)
  assets/      Code.gs 템플릿, 피클 프롬프트 템플릿
deploy/        실제 배포 중인 clasp 프로젝트 (Windows: clasp 미사용 시 무시)
docs/          이 PC의 배포 정보·레거시 파일
tests/         목 웹앱 기반 테스트 (구글 계정 불필요)
```

## PyPI 공개 배포

패키지 이름 `pickle-bridge` 로 **공개 배포 완료** (2026-12-02, v0.1.0). 로컬 빌드·메타데이터 검사도 통과한다.

### A. GitHub Trusted Publishing (권장, 토큰 불필요)

1. `pyproject.toml` 의 `[project.urls] Source` 를 본인 저장소 주소로 바꾼다.
2. GitHub 에 저장소를 만들고 push 한다(`.github/workflows/publish.yml` 포함).
3. PyPI 로그인 → **Publishing → Add a new pending publisher**
   - Project name: `pickle-bridge`
   - Owner/Repository: `<본인>/<저장소>`
   - Workflow name: `publish.yml`
   - Environment: `pypi`
4. 태그를 밀면 자동 업로드된다.
   ```bash
   git tag v0.1.0 && git push origin v0.1.0
   ```

### B. 수동 토큰 업로드

```bash
uv build && uvx twine check dist/*
UV_PUBLISH_TOKEN=pypi-... uv publish          # pypi.org/manage/account/token/
# 또는: uvx twine upload dist/*
```

연습은 TestPyPI 로:
```bash
uv publish --publish-url https://test.pypi.org/legacy/
pip install -i https://test.pypi.org/simple/ pickle-bridge
```

주의
- 같은 버전은 **한 번 올리면 덮어쓸 수 없다**. 수정은 `0.1.1` 처럼 올린다.
- 콘솔 스크립트 이름 `pickle` 은 다른 패키지와 겹칠 수 있다(설치 시 pipx 격리 권장).
- PyPI 프로젝트는 삭제보다 이름 유지가 어렵다. 이름을 먼저 확정할 것.

## 라이선스

MIT
