# ADR-0019: 폰에서 Hub 열기 (Tailscale)

- 상태: Accepted · 일자: 2026-12-26 · Phase: P11 (Brian 지시 "MYELIN Hub도 Tailscale에서 실행 가능하게")
- 바꾸는 것: ADR-0009 §7 "Hub 는 localhost 전용(Personal 모드)" — 기본값은 그대로이고, 선택으로 폰 전용 문을 하나 더 연다.
- 따른 방식: Second Brain 콘솔(그 저장소의 ADR 0012), BrianBoard 의 `TLS_HOST`·`ALLOW_IPS`, AEGIS 의 edge gateway

## 결정

1. `myelin-hub` 는 지금처럼 `127.0.0.1` 에 연다. `--tailnet <PC 이름> --allow <폰 주소>` 를 주면 **같은 프로세스가 HTTPS 문을 하나 더** 연다. 기본은 꺼짐이다. 두 앱은 `HubService` 하나를 함께 쓴다(색인·설정 재적재·쓰기 잠금이 하나).
2. **여는 주소는 이 PC 의 Tailscale IPv4 하나다.** `tailscale ip -4` 로 묻고 100.64.0.0/10 이 아니면 열지 않는다. `0.0.0.0` 과 집 네트워크에는 열지 않는다.
3. **들어올 기기를 주소로 적는다**(`--allow`). 적지 않거나, tailnet 주소가 아니거나, 이 PC 의 주소를 적으면 열지 않는다. 로그인이 없으므로 이것이 문이다. Tailscale 은 주소를 기기의 키에 묶는다.
4. **프록시를 두지 않는다.** `tailscale serve` 를 쓰면 모든 접속이 이 PC 에서 온 것으로 보인다. `X-Forwarded-For` 는 믿지 않는다. `Host` 는 `<이름>:<포트>`, `Origin` 은 있으면 `https://<이름>:<포트>` 와 같아야 한다.
5. **폰에서는 읽기만 한다.** 허용 경로는 Team 모드의 `read` 역할 목록(ADR-0016 `TEAM_ROUTES`)을 그대로 쓴다. 목록에 없는 경로와 `write` 경로는 403 이다. 승격·기각은 PC 에서 본문을 읽고 누른다(ADR-0009). 도우미 질문과 Pack 검사는 POST 지만 Vault 를 바꾸지 않아 허용하고 본문을 256 KiB 로 제한한다.
6. **기밀은 설정과 관계없이 나가지 않는다.** `classification: confidential`·`40_IP/**`·분류를 알 수 없는 노트는 목록·검색·대기열·백링크·도우미에서 빠지고 단건은 404 다(ADR-0016 §6 과 같은 코드). Vault 경로와 소유자 메일도 보내지 않는다.
7. 인증서는 `tailscale cert` 가 만든 파일을 쓴다. MYELIN 은 발급하지 않는다(관리자 권한 필요). 다른 사람이 읽을 수 있는 키는 거부한다. 파일이 바뀌면 1분 남짓 안에 다시 읽고, 짝이 맞지 않으면 옛것을 계속 쓴다.
8. 설정은 명령 옵션과 환경 변수(`MYELIN_TAILNET`, `_ALLOW`, `_PORT`, `_CERT`, `_KEY`)에만 둔다. `myelin.yaml` 에는 두지 않는다 — Vault 안의 파일을 고쳐서 문을 열 수 없어야 한다.
9. **문을 열지 못하면 Hub 도 시작하지 않는다.** Vault 가 없거나(온보딩 전) 화면이 빌드되지 않은 경우도 같다. Team 모드와는 함께 쓰지 않는다.
10. 폰의 요청과 거부는 `<Vault>/.myelin/hub-access.log` 에 남는다.
11. 화면: 폰에서는 첫 화면이 **찾기**(검색과 최근 검증한 지식)이고 노트를 Hub 안에서 읽는다. 쓰기 단추·Settings·Packs·`obsidian://` 링크는 없다. 서버가 막는 것이 본체이고 화면은 거드는 것이다.

## 검토한 다른 방법

- **Team 모드를 Tailscale 주소에 바인딩** — 이미 가능하지만 PC 의 Hub 까지 토큰·기밀 제외가 적용되고, 폰에서 토큰을 매번 붙여 넣어야 한다.
- **폰에서 승격 허용** — BrianBoard 는 폰에서 쓰기를 허용한다. Hub 의 승격은 "사람이 이해했다"는 기록이므로 잃어버린 폰이나 스친 손가락이 만들 수 없게 한다. 필요하면 AEGIS 처럼 기기 키 서명을 갖춘 별도 ADR 로 다룬다.

## 남는 위험

- 허용한 폰을 잃어버리면 그 폰으로 비기밀 노트를 읽을 수 있다. Tailscale 관리 화면에서 기기를 지운다.
- 비기밀 노트의 본문에 적힌 기밀 노트의 **제목**(`[[링크]]` 포함)은 가리지 않는다. Team 모드도 같다. Second Brain 콘솔은 링크 속 제목을 가린다.
- 방화벽은 MYELIN 이 바꾸지 않는다. 가이드가 폰 한 대에만 여는 규칙을 알려 준다.

## 결과

- 코드: `myelin_hub_api/phone.py`(문·관문·HTTPS 서버), `app.py`(`door=`), `__main__.py`(옵션), 웹 `pages/Find.tsx`·`components/NoteLink.tsx`
- 테스트: `test_phone_door.py`, `e2e/phone.spec.ts` · 위협 모델 T27 · 가이드 [`docs/guides/phone.md`](../guides/phone.md)
