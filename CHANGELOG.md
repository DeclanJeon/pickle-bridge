# Changelog

모든 주요 변경은 이 파일에 기록합니다. 형식: [Keep a Changelog](https://keepachangelog.com/ko/1.1.0/), 버전은 [SemVer](https://semver.org/lang/ko/).

## [0.1.0] - 2026-12-02

첫 공개 릴리스 (PyPI).

### 추가
- `pickle` CLI — `ask`, `list`, `show`, `cancel`, `ping`, `config`, `doctor`, `prompt`, `setup`, `mcp`
- `pickle setup` 마법사: 토큰 생성, `Code.gs` 생성, 배포 안내·연결 검증, 피클용 안내문 클립보드 복사
- `pickle-mcp` MCP 서버: `pickle_ask`, `pickle_status`, `pickle_cancel` (stdio JSON-RPC 2.0, 외부 의존성 없음)
- 구글 시트 + Apps Script 웹앱 브리지 (`assets/Code.gs`): `add/list/get/cancel/ping`
- OS별 설정 경로 (Linux/macOS/Windows), `PICKLE_BRIDGE_HOME` 오버라이드, 파일 권한 600
- 목 웹앱 기반 테스트 12건 (구글 계정 불필요)
- GitHub Actions Trusted Publishing 워크플로 (`.github/workflows/publish.yml`, OIDC — API 토큰 불필요)
- 한국어/영어 README, MIT 라이선스

### 알려진 제한
- 응답까지 최대 5분(피클 앱의 시트 확인 주기)
- 같은 버전 재업로드 불가 → 수정 시 패치 버전 증가
