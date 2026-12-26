# 폰에서 Hub 보기 (Tailscale)

집 PC 의 MYELIN Hub 를 밖에서 폰으로 연다. BrianBoard·Second Brain 콘솔과 같은 방식이다. 인터넷에는 공개되지 않고 적어 둔 폰만 들어온다. **폰에서는 읽기만 하고 기밀 노트는 나오지 않는다.** 까닭은 [ADR-0019](../adr/0019-hub-phone-over-tailscale.md) 에 있다.

먼저 있어야 하는 것: PC 와 폰이 같은 Tailscale 계정에 있고, Tailscale 관리 화면의 DNS 에서 MagicDNS 와 HTTPS Certificates 가 켜져 있다. `make web` 으로 화면을 빌드해 두었다.

아래에서 `<PC 이름>` 은 `pc.example.ts.net` 꼴의 이름, `<폰 주소>` 는 폰의 Tailscale IPv4 다. 둘 다 `tailscale status` 와 관리 화면에서 본다.

## 1. 인증서

```bash
mkdir -p ~/.config/myelin/tls && chmod 700 ~/.config/myelin/tls
sudo tailscale cert --cert-file ~/.config/myelin/tls/hub.crt --key-file ~/.config/myelin/tls/hub.key <PC 이름>
sudo chown "$USER": ~/.config/myelin/tls/hub.crt ~/.config/myelin/tls/hub.key
chmod 600 ~/.config/myelin/tls/hub.key
```

- 석 달짜리다. 만료 전에 둘째 줄부터 다시 실행한다. Hub 는 새 파일을 저절로 읽는다.
- 같은 PC 의 다른 프로그램(예: AEGIS edge)이 이 이름의 인증서를 이미 갱신하고 있으면 새로 만들지 않고 `--tailnet-cert`·`--tailnet-key` 로 그 파일을 가리킨다.

## 2. 방화벽

`tailscale0` 으로 들어오는 접속을 막아 두지 않았으면 할 일이 없다. nftables 로 막아 두었으면 막는 줄 **앞에** 폰 한 대만 여는 줄을 더한다.

```text
iifname "tailscale0" ip saddr <폰 주소> tcp dport 8782 ct state new accept
```

## 3. 띄우기

```bash
myelin-hub --vault ~/Vaults/me --tailnet <PC 이름> --allow <폰 주소>
```

`폰에서(읽기 전용): https://<PC 이름>:8782` 가 나오면 폰의 Tailscale 을 켜고 Chrome 에서 그 주소를 연다. "홈 화면에 추가" 를 하면 앱처럼 열린다. PC 에서는 전처럼 `http://127.0.0.1:8787` 이다.

- `--allow` 는 여러 번 쓸 수 있다. 로그인이 없으므로 **본인 기기만** 적는다.
- 환경 변수로도 준다: `MYELIN_TAILNET`, `MYELIN_TAILNET_ALLOW`(쉼표나 공백으로 구분), `MYELIN_TAILNET_PORT`, `MYELIN_TAILNET_CERT`, `MYELIN_TAILNET_KEY`. `run_myelin.sh` 로 띄울 때는 이 변수를 앞에 붙인다. 폰의 화면은 Vite 가 아니라 `make web` 의 결과물이다.

## 4. 늘 켜 두기

`~/.config/systemd/user/myelin-hub.service` 를 만든다. `<저장소>` 와 `<Vault>` 는 절대 경로다.

```ini
[Unit]
Description=MYELIN Hub
StartLimitIntervalSec=0

[Service]
# Vault 의 pre-commit 장치가 부르는 `myelin` 이 ~/.local/bin 에 있다. 없으면 승격 커밋이 거부된다
Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin
Environment=MYELIN_TAILNET=<PC 이름>
Environment=MYELIN_TAILNET_ALLOW=<폰 주소>
ExecStart=<저장소>/.venv/bin/myelin-hub --vault "<Vault>"
Restart=always
RestartSec=30
UMask=0077

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now myelin-hub.service
loginctl enable-linger   # 로그인하지 않아도 돌게 한다
```

부팅 때 Tailscale 이 늦게 뜨면 30초마다 다시 시도한다.

## 폰에서 할 수 있는 것

| 화면 | 하는 일 |
|---|---|
| 찾기 (첫 화면) | 기억나는 낱말로 노트를 찾아 읽는다. 낱말이 없으면 최근 검증한 지식이 나온다 |
| 현황 | 검증한 노트 수, 대기 중인 초안, 재사용 지표 |
| Domain | 분야별 노트와 MOC 읽기 |
| Inbox | AI 초안과 패치를 미리 읽는다. **승격·기각은 PC 에서 한다** |
| 도우미 | 이 Vault 를 근거로 묻는다. 기밀 노트는 근거에서 빠진다 |

## 열리지 않을 때

| 보이는 것 | 까닭과 할 일 |
|---|---|
| 한참 뒤 시간 초과 | 폰의 Tailscale 이 꺼졌거나 방화벽이 막는다(2장). PC 가 잠들었을 수도 있다 |
| 연결을 거부했다 | Hub 가 떠 있지 않거나 포트가 다르다 |
| `허용하지 않은 기기입니다` | `--allow` 의 주소가 폰의 것이 아니다. `tailscale status` 로 본다 |
| `이 Host 로는 열지 않습니다` | IP 로 열었다. 이름으로 연다 |
| 인증서 경고 | 만료됐거나 다른 이름의 인증서다. 넘어가지 말고 1장을 다시 한다 |
| 노트가 안 보인다 | 기밀(`confidential`, `40_IP/`)이거나 frontmatter 가 깨졌다. PC 의 Hub 에서 본다 |

폰을 잃어버리면 Tailscale 관리 화면에서 그 기기를 지우고, `--allow` 와 방화벽의 줄도 뺀다. 누가 무엇을 열었는지는 `<Vault>/.myelin/hub-access.log` 에 있다.
