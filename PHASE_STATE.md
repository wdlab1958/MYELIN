# PHASE_STATE

current_phase: P9
status: awaiting_approval   # in_progress | gate_pending | awaiting_approval
last_updated: 2026-12-26

> **P8 Gate PASS → `phase-P8` · `v1.0.0` 태그.** 정본 Rev 2.0 의 구현 Phase 는 모두 끝났다(`docs/reports/P8.md` 회고). P7 은 사람 참여 Gate 2항목이 열린 상태(`gate_pending`, 태그 없음).
> **P9 (Desktop 라인 기능 이식, Brian "1항으로 처리" 승인 2026-10-18)**: GitHub `main` 을 이 라인(`fable-main`)으로 확정하고, Desktop 구현에만 있던 기능을 이식했다 — 아래 P9 섹션. 이후 Desktop·Code 병행은 하지 않기로 함. **남은 사람 참여 항목**: ① P7 파일럿 기록(`scripts/pilot.py record`)과 피드백 리포트 → `make gate P=7` → `phase-P7` 태그 ② KIPRIS 국내 상표 직접 조회 결과를 `docs/reports/P8/naming-check.md` 에 기입 ③ (선택) 변리사 검토.

## Done
### P0
- [x] P0-T1 모노레포 골격 생성 (10.1 구조) · git init · .gitignore
- [x] P0-T2 docs/spec/MYELIN_Rev2.0.md 정본 등재 + docs/phases/P0~P8.md 분리
- [x] P0-T3 CLAUDE.md(부록 A) · PHASE_STATE.md(부록 B) 작성
- [x] P0-T4 uv workspace · 패키지 4종 골격(myelin-core/cli/mcp/hub-api) · ruff/mypy/pytest 설정
- [x] P0-T5 Makefile(gate/test/lint/typecheck) · scripts/gate.py Gate 체계
- [x] P0-T6 GitHub Actions CI (lint + typecheck + test + gate P=0)
- [x] P0-T7 ADR-0001 기술 스택 · ADR-0002 Claude Code Plugin/Hook 현행 사양 확인 메모
- [x] P0-T8 design/tokens.json 시드(8.1) · plugin/ · theme/ · tests/fixtures 자리표시
- [x] P0-T9 make gate P=0 통과 · docs/reports/P0.md · git tag phase-P0 · 멈추고 승인 요청
### P1
- [x] P1-T1 Frontmatter v2 Pydantic 모델 (6.2 정본: id/type/domain/status/origin/confidence/classification/share/source/created/reviewed/tags)
- [x] P1-T2 Note 파서 (YAML frontmatter + body, wikilink 추출) + 라운드트립 테스트
- [x] P1-T3 Pack 스키마 Pydantic 모델 (5.2: pack/version/kind/maintainer/requires/domains[])
- [x] P1-T4 Domain 모델 (id/name/accent/description/sub_mocs/note_types/taxonomy_seed/templates/interview_bank/classification_default/compose_targets)
- [x] P1-T5 Pack 로더 — 디렉터리 탐색, requires 의존성 해석(semver), 순환·누락 오류
- [x] P1-T6 JSON Schema export (frontmatter.schema.json, pack.schema.json) + CLI 없이 함수로 제공
- [x] P1-T7 packs/myelin.core 작성 (note types, 기본 템플릿, 공통 taxonomy)
- [x] P1-T8 packs/brian.physical-ai 작성 (5.5 D1~D4, Sub-MOC, interview bank 초안)
- [x] P1-T9 packs/a3.security-consulting 초안 작성 (5.2 예시 기준)
- [x] P1-T10 tests/fixtures/vaults/basic — 30+ 노트 fixture (모든 type·status·origin 조합 포함)
- [x] P1-T11 잘못된 Pack fixture 10종 + 각기 명확한 오류 메시지 테스트
- [x] P1-T12 커버리지 ≥ 90% 확인 · make gate P=1 · reports/P1.md · tag phase-P1
### P2
- [x] P2-T1 Typer CLI 골격 `myelin` (init/add-domain/doctor/stats) + --vault 옵션
- [x] P2-T2 myelin.yaml(5.3) 모델·로더 (owner/language/packs/domains/level/llm/commons)
- [x] P2-T3 대화형 init 마법사 — 이름, 3+1 Domain, Pack 선택, Level (비대화형 플래그 동일)
- [x] P2-T4 Vault 스캐폴더 — 6.1 폴더 구조, 기존 파일 존재 시 중단(fail-closed, 덮어쓰기 금지)
- [x] P2-T5 템플릿·MOC·taxonomy 렌더러 (Pack → 10_Domains/<ID>/_MOC.md, 90_System/*)
- [x] P2-T6 Vault CLAUDE.md 렌더러 (Pack 규칙 자동 생성 + 개인 섹션 보존)
- [x] P2-T7 add-domain — Pack에서 Domain 추가, 기존 노트 불변
- [x] P2-T8 doctor 규칙 8종 (스키마 위반 / fail-closed 링크 위반 / 고아 노트 / confidential+share 모순 / 깨진 링크 / id 중복 / 미등록 domain / 날짜 역전)
- [x] P2-T9 stats — 11.1 지표 7종 산출 (JSON/표)
- [x] P2-T10 golden snapshot 테스트 (init 결과 디렉터리 트리+내용 일치)
- [x] P2-T11 doctor fixture 시드 위반 100% 검출 · 오탐 0 · init < 10초 벤치
- [x] P2-T12 make gate P=2 · reports/P2.md · tag phase-P2
### P3
- [x] P3-T1 plugin/.claude-plugin/plugin.json + skills 디렉터리 골격 (ADR-0002 사양 준수)
- [x] P3-T2 hooks/hooks.json + guard_write.py (표준 라이브러리만, 판단 불가 → exit 2)
- [x] P3-T3 Guard 테스트 — 허용 외 경로·Vault 밖·심볼릭 링크·`..` 경로·빈 file_path·비JSON 입력 차단 100%
- [x] P3-T4 Vault용 .claude/settings.json 템플릿 (Bash 우회 deny 규칙) + CLI init에 포함
- [x] P3-T5 Level별 Skill 개방 로직 (myelin.yaml level 0~3 → Skill 노출/비활성)
- [x] P3-T6 /ingest SKILL.md + fixture e2e (literature 초안이 doctor 통과)
- [x] P3-T7 /distill SKILL.md + fixture e2e
- [x] P3-T8 /interview SKILL.md + Pack interview_bank 연동
- [x] P3-T9 /link SKILL.md (_patches 제안 형식 정의) · /compose · /review · /ip-scan SKILL.md
- [x] P3-T10 Level 0에서 쓰기 Skill 비활성 확인 테스트 · make gate P=3 · reports/P3.md · tag phase-P3
### P4
- [x] P4-T1 myelin-core 색인기 — SQLite FTS5 (.myelin/index.db), frontmatter 컬럼, 증분 갱신(mtime/hash)
- [x] P4-T2 stdio MCP 서버 골격 (MCP Python SDK) + Vault 루트 경계 검사 유틸
- [x] P4-T3 search_notes (FTS + domain/status/type 필터)
- [x] P4-T4 get_note (confidential 노출 정책: local 클라이언트만) · query_frontmatter
- [x] P4-T5 list_domains / vault_stats
- [x] P4-T6 write_draft — myelin.yaml 명시 허용 + Level ≥ 1일 때만 tool 등록
- [x] P4-T7 경로 이탈 테스트 (.., symlink, 절대경로) · 기본 읽기 전용 확인
- [x] P4-T8 5,000 노트 fixture 생성기 · search p95 < 300ms 벤치
- [x] P4-T9 Claude Desktop/Code 설정 가이드 문서 · make gate P=4 · reports/P4.md · tag phase-P4
### P5
- [x] P5-T1 design/tokens.json 정본 확정 (8.1·8.4 전량) + JSON Schema
- [x] P5-T2 생성 스크립트 tokens → CSS vars (emboss.css) / Tailwind preset / Obsidian theme.css
- [x] P5-T3 컴포넌트 스펙 문서 (8.3 8종) + 상태 의미 체계(8.2)
- [x] P5-T4 정적 컴포넌트 갤러리 (HTML, 토큰 CSS만 사용)
- [x] P5-T5 접근성 검사 스크립트 — 텍스트 대비 4.5:1, 네온 위 텍스트 = --ink 규칙
- [x] P5-T6 토큰 하드코딩 lint 규칙 (CSS/TSX에서 raw hex 금지)
- [x] P5-T7 theme/obsidian-myelin-emboss (manifest.json, theme.css 생성물)
- [x] P5-T8 갤러리 스크린샷 승인 · make gate P=5 · reports/P5.md · tag phase-P5
### P6
- [x] P6-T1 FastAPI 앱 골격 (myelin-core 재사용), localhost 바인딩, 읽기 API
- [x] P6-T2 React 18 + Vite + TS + Tailwind(Emboss preset) 골격, 토큰 외 색 금지 lint
- [x] P6-T3 Dashboard 화면 (KPI Tile, 지표 11.1)
- [x] P6-T4 My Domains 화면 (Domain Orb, Domain Map → MOC)
- [x] P6-T5 Inbox / Review Gate 화면 — Promote(Lime)/Reject, 승격 시 git commit
- [x] P6-T6 Domain Packs 화면 (Pack 편집기)
- [x] P6-T7 Settings 화면 + 온보딩 마법사 (init과 동일 로직 공유)
- [x] P6-T8 Playwright e2e: 신규 사용자 온보딩 → 첫 노트 승격 · 커밋 생성 확인
- [x] P6-T9 사용자 클릭 없이 Vault 쓰기 0 검증(쓰기 경로 감사 테스트) · 스크린샷 docs/reports/P6/ · make gate P=6 · tag phase-P6
### P7
- [x] P7-T1 Commons Git 구조 정의 (packs registry + notes) · 사내 Pack Registry 포맷
- [x] P7-T2 publish 흐름 — share:true + verified + classification ≤ internal 검사 → PR 생성, 사용자 확인 단계 필수
- [x] P7-T3 비식별 체크리스트(고객명·IP·기밀) + publish 전 자동 스캔
- [x] P7-T4 confidential / share:false publish 차단 100% 테스트
- [x] P7-T5 opt-in 익명 지표 집계 (11.2) — 개인 Vault 내용 미전송 보장
- [x] P7-T6 Org Pack 2종 확정 (팀 챔피언과) · Pack 진화 제안 흐름
- [x] P7-T7 파일럿 가이드 · 60분 워크숍 자료(9.3) · Day 1 체크리스트(부록 D)
- [ ] P7-T8 파일럿 5명+ 온보딩 15분 측정 · 피드백 리포트 · make gate P=7 · tag phase-P7
### P8
- [x] P8-T1 위협 모델(STRIDE) 문서 — Guard 우회, MCP 경로 이탈, Commons 유출, 공급망
- [x] P8-T2 High 항목 조치 및 회귀 테스트
- [x] P8-T3 설치 스크립트 (uv tool install, plugin 등록, MCP 설정, Theme 복사)
- [x] P8-T4 사용자 가이드 · 관리자 가이드 · 릴리스 노트(알려진 제약: 다크 모드 미지원 등)
- [x] P8-T5 KIPRIS 상표 검색(제9류·제42류) · 도메인 · GitHub 조직명 확인 결과 기록
- [x] P8-T6 신규 사용자 설치→첫 verified 노트 < 15분 측정
- [x] P8-T7 v1.0 태그 · 회고 · make gate P=8 · reports/P8.md

### P9 — Desktop 라인 기능 이식 (v1.1.0)
- [x] P9-T1 patches: `under` 제목 구획 append · `## set` 허용 키 집합(tags·source·projects·aliases·confidence) · plan(dry-run) → diff · digest · fail-closed 규칙(40_IP·confidential·verified→미검증 AI 링크·결과 frontmatter) · `_patches/applied|rejected/` 이동 (ADR-0006 보강)
- [x] P9-T2 hub: `GET /api/patches`, `GET /api/patches/{name}/preview`(diff+digest), Apply 는 digest 일치 필수(불일치 409), Review 화면 미리보기 버튼·diff 표시·검사 결과
- [x] P9-T3 commons: Pack 제안(확인·비식별·브랜치)·익명 지표 집계 — **이미 P7 에서 구현되어 있어 이식 불필요**(`myelin pack-propose`, `myelin metrics aggregate`)
- [x] P9-T4 install: `--claude` opt-in(plugin/MCP 등록은 플래그를 줄 때만), `--vault` 테마 복사는 기존대로(.bak 백업)
- [x] 검증: 417 tests · Playwright e2e · web build · ruff/mypy
- [x] P9-T5 (2026-10-19, v1.3.0) Hub 도움말 챗봇 — 우측 하단 말풍선 → 모달, `GET /api/assistant/status` · `POST /api/assistant/chat`, 내장 지식 `assistant_kb.md` + Vault FTS 발췌 + 상태 요약 → 로컬 Ollama, 비-loopback 이면 기밀 제외, kb 폴백, 입력 가드 (ADR-0013) · `test_assistant.py` 23 · e2e 12번째 시나리오 · 위협 모델 T22
- [x] P9-T6 (2026-10-19) Level 2 link-patch(Brian): fixture Vault `basic` 의 `[[_MOC]]` 10건을 `[[10_Domains/<D>/_MOC|_MOC]]` 로 — Domain 마다 `_MOC.md` 가 있어 Obsidian 이 임의의 MOC 를 열던 문제. `gen_fixture_vault.py` 가 생성 시 한정, 색인은 `link_stem()` 으로 경로형 링크도 stem 링크로 집계(index SCHEMA_VERSION 2 → 기존 index.db 자동 재생성), `.obsidian/` gitignore, Hub·MCP 테스트의 fixture 복사는 `.myelin`·`.obsidian` 제외(개발자가 fixture 를 Obsidian/Hub 로 직접 열어도 테스트 불변). **잔여(Backlog)**: 색인 backlinks 는 stem 기준이라 네 MOC 가 서로의 backlink 를 공유 — 경로 기준 해석은 doctor 만 수행

- [x] P9-T7 (2026-10-27) 운영: Vault `me` 에 개인 Pack `me.my-domains`(D1~D3 = reference 복사, **D4 AI_Project**) → `myelin add-domain D4`. `~/ai_project` 전수 조사(프로젝트 21 + 루트 문서, *.md 1,000+건) → D4 프로젝트 카드 21 + 루트 문서 1 + Sub-MOC 7 = 29 초안을 `00_Inbox/ai-drafts/` 에 생성(origin claude, Review Gate 승격 대기). `myelin commons init ~/ai_project/MYELIN/Local_Commons`. **ADR-0014** 공개 저장소·개인 Vault 분리(pre-push 거부 훅, `.gitignore`). 코드 변경 없음.
- [x] P9-T8 (2026-10-27, v1.3.1) **Obsidian Graph View 연동** — `myelin_core.obsidian`: init/add-domain 이 `.obsidian/{core-plugins,graph,app}.json` 을 쓰고 Domain 폴더마다 Emboss accent 색 그룹(tokens.json 단일 원천), 병합·보존·fail-closed. CLI `myelin obsidian setup|status`, Hub `GET /api/obsidian`·`POST /api/obsidian/setup` + Dashboard 카드, install.sh 연계, 골든 갱신, 테스트 9건. 운영: Vault `me` 설정 commit `415f736`, Obsidian 1.14.5 에 `~/Vaults/me` 등록·열림(이전엔 샘플 `~/ai_project/Myelin` 만 등록돼 Hub 의 `obsidian://` 링크가 닿지 않았음)
- [x] P9-T9 (2026-10-27) **사용자 가이드 v2.0.0** — `docs/guides/user-guide-v2.0/`(docx · pdf · xlsx 표 18개 · img 12장). 제품 v1.3.1 기준으로 v1.0 가이드를 갱신: 변경 요약 표(v1.0→v2.0), 읽음 확인 승격, 지표 9종·미엘린 강도·환류, 패치 미리보기/digest, 기밀 라우팅 장치(MYELIN_LLM=local · guard_read · pre-commit 훅), Commons push/PR·두 정체성, 도우미 챗봇, Obsidian Graph View, `--claude` opt-in 설치. Hub 스크린샷은 `make e2e` 로 재생성(`docs/reports/P6/`, 12 passed). 생성기 `gen_guide.py` 동봉(python-docx·openpyxl·Pillow, PDF 는 soffice). Brian 보강(3.4 Obsidian Graph View · 3.5 AiCarelink 그래프 그림) 반영 후 GitHub `main` 에 push(`c568e35`) — CI run 40468827503 **green**(check: ruff·mypy·pytest / gate: `make gate P=9` + Playwright e2e, 약 8분)
- [x] P9-T10 (2026-11-21, v1.3.2) **Hub 에서 Domain 추가** (Brian 보고: 도우미가 안내한 'Add Domain'·'Create' 메뉴가 없음 → "Hub 에 버튼 구현") — `POST /api/domains {id, pack?}`(클릭 헤더, core `add_domain` 재사용, 건드린 경로만 1 commit `[myelin:add-domain] <ID>`, 직렬화·실패 시 전부 롤백, 404/409/422 fail-closed), `GET /api/packs` `domains[].configured`, Domain Packs 카드의 `+ Domain 추가 · <ID>` 버튼, 도우미 지식 정정(① 개인 Pack 저장 → ② 버튼, 없는 버튼 명시). **ADR-0015** · 위협 모델 T23 · API 테스트 3건 + 클릭 헤더 감사 · e2e 13번째 시나리오 — 1,295 passed · e2e 13 passed · `make gate P=9` PASS · formal 대응 검사 0 broken

### P10 — One Cycle 선결 과제 (v1.4.0, 2026-11-26, 소유자 지시 "선결 과제로 남아 있는 부분도 모두 구현") — **커밋 전, 작업 트리에만 있음**
- [x] P10-T1 (WBS 2.5.1) formal: MCP `mcp-config-revocation-stale` F1 수정을 브랜치 `wdproof/20261121-115639-myelin` 에서 반영(소스·회귀 테스트·TLA+·Lean) · F3 CLI `git add -A` → 건드린 경로만 커밋 · 후보 C2·C3·C5·C6 재현 후 수정 · run_all 31개 설정 · Lean 감사 2개 · 포인터 재정렬. **미수정**: 후보 C4·C7·C8, MCP 부수 발견 F2·F4
- [x] P10-T2 (2.5.2) 버전 단일 원천 `myelin_core/_version.py` = 1.4.0 + `scripts/sync_version.py` + `tests/test_version.py`
- [x] P10-T3 (2.5.3) A3 Pack 2종 v1.0 구조(용어 37/40 · 템플릿 9/10 · 인터뷰 27/26). **A3 컨설턴트 용어 확인은 사람의 일**
- [x] P10-T4 (2.5.5) Hub Team 모드(선택) — ADR-0016, `team.py`, 테스트 39
- [x] P10-T5 (2.5.5) 고객정보 가드 — ADR-0017, `infoguard.py`, `myelin guard scan`, 지침 `docs/guides/knowledge-management-policy.md`
- [x] P10-T6 (2.5.4 · 1.6 준비물) `docs/guides/pilot-kit.md` · 표시 이름 상수 `myelin_core.product.PRODUCT_NAME`. **파일럿 수행·챔피언 지정·KIPRIS 조회는 사람의 일(미완료)**
- [x] P10-T7 (3.6 · 3.5) One Cycle 인계 수신 — ADR-0018, `onecycle.py`, `myelin onecycle import-findings`, Pack `wdlab.onecycle`, `docs/onecycle/`
- [x] P10-T8 공통: `THIRD_PARTY_LICENSES.md` · `docs/INSTALL.md` · `docs/RELEASE_READINESS.md` · README · CHANGELOG · 위협 모델 T24~T26
- [x] 검증: 1,418 passed · 1 skipped · ruff · mypy(strict) · tsc. **미실행**: `make web`/e2e, `make gate`, CI(커밋·push 안 함)
- [ ] 사람: 변경 검토 후 commit(`P10: …`) → `make web` · `make e2e` · `make gate P=9` → Hub/MCP 재시작

### P11 — 폰에서 Hub (2026-12-26, Brian 지시 "MYELIN Hub도 Tailscale에서 실행 가능하게 구현")
- [x] P11-T1 폰 전용 문 — ADR-0019, `phone.py`(Door·DoorGate·DoorServer), `--tailnet`/`--allow`, 테스트 23 · 위협 모델 T27
- [x] P11-T2 폰 화면 — 찾기·노트 읽기·한 열 배치, `e2e/phone.spec.ts` · 가이드 `docs/guides/phone.md`
- [x] 검증: 1,444 passed · 1 skipped · ruff · mypy(strict) · tsc · e2e 14 · 실제 Tailscale 주소에서 합성 Vault 로 기동(인증서 유효, 허용하지 않은 기기 403). 실제 폰에서 열림(Brian 확인, 2026-12-26)
- [x] P11-T3 운영: 방화벽 8782(폰 한 대) · systemd user 서비스 `myelin-hub`(자동 시작, 강제 종료 뒤 복구 확인). 재부팅 시험은 하지 않았다
- [x] P11-T4 개발용 실행 스크립트 `run_myelin.sh` — BE+FE 동시 기동·종료·상태·로그, 빈 포트 자동 선택, 자기가 띄운 프로세스만 종료 · 테스트 3 (전체 1,444 passed · 1 skipped)

## Next
- [ ] P7(사람): 파일럿 운영·기록 → `make gate P=7` → `git tag phase-P7`
- [ ] P8(사람): KIPRIS 직접 조회 결과 기입(제9류·제42류), 필요 시 결합형 명칭(MYELIN KOS) 결정
- (P8 이후는 구현이 아니라 운영: 정본 §9.2 Rollout Wave 1·2)

## Blockers
- 사람 참여: 파일럿 운영(3주), 챔피언 지정, KIPRIS 조회. 코드 측 블로커 없음.
- CI: **green** — github.com/wdlab1958/MYELIN `main` run 44285599369 (check + gate P=9 + e2e, 40c1d69, 2026-11-18) · `formal-verification` run 44285599066 (Lean trust audit · TLC three-config gate · W6 drift) 도 green. 직전 CI run 44282484680(f24742e)·43844042332(c29d83f) 는 `check` 실패 — f24742e 는 `formal/` 스크립트 ruff 오류 32건, 40c1d69 에서 정리. 이전 green: run 40468827503(c568e35, 2026-10-27)·39171277206(fc5ae4c)·39087153818(P=8). 기존 원격 main 은 `main-alt-2026-10-18` 브랜치에 보존.

## Decisions (→ ADR)
- ADR-0001~0010 (변경 없음) · ADR-0011·0012 (v1.2.0) · ADR-0013 Hub 도움말 챗봇 (v1.3.0, 2026-10-19) · **ADR-0014** 공개 저장소와 개인 Vault·로컬 Commons 분리 — Vault/Commons 는 push 금지, 코드만 재배포 (2026-10-27) · **ADR-0015** Hub 에서 Domain 추가 `POST /api/domains` (v1.3.2, 2026-11-21) · **ADR-0016** Hub Team 모드 · **ADR-0017** 고객정보 가드 · **ADR-0018** One Cycle 인계 수신 (v1.4.0, 2026-11-26) · **ADR-0019** 폰에서 Hub 열기 (2026-12-26)
- P8 결정(기록): 위협 모델 High 2건(T08 Hub Host/Origin 검증, T09 정적 서빙 경로 이탈) 조치 + 회귀 테스트. 스크립트 인터프리터 실행은 Vault settings.json 에서 ask(T02 완화). 설치는 `scripts/install.sh`(런처 = `uv --directory <repo> run …`, 기존 파일 보존, 테마 .bak). 로컬 plugin marketplace(`.claude-plugin/marketplace.json`, 이름 `myelin-local`), plugin 버전 1.0.0. 이름 확인: 미국 "MYELIN" 소프트웨어 상표 선출원(심사 중)·주요 도메인 점유·GitHub `myelin` 개인 계정 사용 중 → 사내 사용은 MYELIN 유지, 대외 공개 시 결합형. "설치→첫 verified" 자동 측정 1초 미만(캐시된 uv 기준; 신규 환경은 네트워크 의존).

## Backlog (v1.1+)
- QA 2026-10-18 Gap 보고서 이월 중 **v1.2.0 에서 해결**: LLM 라우팅 장치화(ADR-0011) · 재사용 지표·Commons 인용 집계(ADR-0012) · Hub push/PR · `commons.remote` origin. **남은 것**: Bash Guard 범위 밖(네트워크 송신 `curl -T`/`scp`, Vault 밖 스크립트) · 40_IP 밖 confidential 노트의 제목 노출(Grep)·`.myelin/index.db` 본문 캐시(ADR-0011 잔여) · Obsidian `cssclasses` 강도 표시(`mx-strength-N`, 골든 영향) · Pack `sub_mocs` 이름 제약(`/`, `..`) · Team 모드 시 "조직은 Vault 를 열람하지 않는다" 재설계 · P7 파일럿·KIPRIS 사람 작업
- 도우미(ADR-0013): 대화 저장·👍/👎 피드백 집계 · 스트리밍 응답 · `llm.default: claude` 연계 외부 어댑터(기밀 제외 판정 유지)
- `myelin init`/`doctor --install-hook` 가 Vault pre-push 거부 훅도 설치(ADR-0014 제품화, 테스트 포함)
- Hub Domain 추가 후속(ADR-0015): Domain 삭제/역할 변경 UI(되돌리기 어려움 → 별도 ADR) · `add_domain` 을 formal 모델(hub-config-stale-cache)에 편입 · 사용자 가이드 v2.0 에 '+ Domain 추가' 절·스크린샷 반영
- Team 모드 인증(Hub 비-loopback) · 다크 모드 토큰 · CI 에 Node 22/Chrome(e2e) 단계 · Commons CI 비식별 재스캔 · Hub 에서 Registry Pack 설치 · 20k+ Vault 색인 가속(safe 로더) · 정본 Rev 2.1 제안서(§8.1 값, §7.2 Level 누적, MCP 기밀 opt-in, Hub 쓰기 헤더, Commons 비식별 차단, 이름 결합형) · 로컬 임베딩 검색(선택)
- `myelin add-domain` 가 자기 변경분만이 아니라 작업 트리 전체를 커밋한다(`git add -A` 동작, 2026-10-23 myelin-demo 에서 `.obsidian/`·미완성 노트까지 `[myelin:add-domain]` 커밋에 포함됨) → touched 경로만 stage 하도록 수정 · Hub 가 `myelin.yaml` 변경(add-domain)을 재시작 없이 반영하지 못함(설정 캐시) → 설정 파일 변경 감지 또는 요청마다 재로드 · 일괄 /ingest(폴더 단위 가져오기) 와 Review Gate 다중 선택 승격
