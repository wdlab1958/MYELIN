"""`myelin-hub --vault <path> [--port 8787]` — web dashboard.

Personal mode (default): loopback only, no authentication — unchanged.
Team mode (ADR-0016): `--auth-file team-auth.yaml` turns on bearer-token auth, roles, the
confidentiality filter and the access log. A non-loopback `--host` is refused unless team mode is
configured *and* the channel is encrypted (`--tls-cert/--tls-key`, or `--behind-tls-proxy`).
Phone door (ADR-0019): `--tailnet <pc>.<tailnet>.ts.net --allow <phone address>` also serves the
owner's own phone over Tailscale — HTTPS, read-only, confidential notes withheld.
`myelin-hub --new-token <name> [--role read|write]` prints a token and its auth-file entry.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from myelin_core.product import PRODUCT_NAME
from myelin_hub_api import phone
from myelin_hub_api.team import (
    AUTH_ENV,
    ROLE_READ,
    ROLES,
    LiveTeamAuth,
    TeamAuth,
    TeamConfigError,
    check_bind,
    is_loopback_bind,
    new_token,
)


def _port(text: str) -> int:
    port = int(text)
    if not 1 <= port <= 65535:
        raise argparse.ArgumentTypeError(f"not a port: {text}")
    return port


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="myelin-hub", description=f"{PRODUCT_NAME} Hub (dashboard)")
    ap.add_argument(
        "--vault", type=Path, default=None, help="Vault path (default: $MYELIN_VAULT or cwd)"
    )
    ap.add_argument("--port", type=int, default=int(os.environ.get("MYELIN_HUB_PORT", "8787")))
    ap.add_argument(
        "--host",
        default="127.0.0.1",
        help="bind address. Anything but loopback needs --auth-file and TLS (team mode)",
    )
    ap.add_argument("--no-web", action="store_true", help="API only")
    ap.add_argument(
        "--auth-file",
        type=Path,
        default=None,
        help=f"team mode: YAML with users/token hashes/allowed_hosts (or ${AUTH_ENV})",
    )
    ap.add_argument("--tls-cert", type=Path, default=None, help="team mode: TLS certificate (PEM)")
    ap.add_argument("--tls-key", type=Path, default=None, help="team mode: TLS private key (PEM)")
    ap.add_argument(
        "--behind-tls-proxy",
        action="store_true",
        help="team mode: a TLS-terminating reverse proxy fronts this Hub (plain HTTP behind it)",
    )
    door = ap.add_argument_group("phone door over Tailscale (ADR-0019, docs/guides/phone.md)")
    door.add_argument(
        "--tailnet",
        metavar="NAME",
        default=os.environ.get(phone.TAILNET_ENV) or None,
        help=f"also serve the owner's phone: this PC's Tailscale name (or ${phone.TAILNET_ENV})",
    )
    door.add_argument(
        "--allow",
        metavar="ADDR",
        action="append",
        default=None,
        help=f"Tailscale IPv4 of a device that may read; repeatable (or ${phone.ALLOW_ENV})",
    )
    door.add_argument(
        "--tailnet-port",
        type=_port,
        default=os.environ.get(phone.PORT_ENV) or str(phone.PORT),
        help=f"HTTPS port of the door (default {phone.PORT}, or ${phone.PORT_ENV})",
    )
    door.add_argument(
        "--tailnet-cert",
        type=Path,
        default=Path(os.environ.get(phone.CERT_ENV) or phone.TLS / "hub.crt"),
        help=f"certificate from `tailscale cert` (or ${phone.CERT_ENV})",
    )
    door.add_argument(
        "--tailnet-key",
        type=Path,
        default=Path(os.environ.get(phone.KEY_ENV) or phone.TLS / "hub.key"),
        help=f"its private key, mode 600 (or ${phone.KEY_ENV})",
    )
    ap.add_argument(
        "--new-token", metavar="NAME", default=None, help="print a new team token and exit"
    )
    ap.add_argument("--role", choices=ROLES, default=ROLE_READ, help="role for --new-token")
    return ap


def main(argv: list[str] | None = None) -> int:
    ns = build_parser().parse_args(argv)
    if ns.new_token is not None:
        try:
            TeamAuth.from_mapping(
                {"users": [{"name": ns.new_token, "role": ns.role, "token_sha256": "0" * 64}]}
            )
        except TeamConfigError as exc:
            print(f"myelin-hub: {exc}", file=sys.stderr)
            return 2
        token, digest = new_token()
        print(f"token (shown once — give it to {ns.new_token}; it is not stored anywhere):")
        print(f"  {token}")
        print("auth-file entry (only the SHA-256 is kept on the server):")
        print(f"  - {{ name: {ns.new_token}, role: {ns.role}, token_sha256: {digest} }}")
        return 0
    auth_path = ns.auth_file or (Path(os.environ[AUTH_ENV]) if os.environ.get(AUTH_ENV) else None)
    live: LiveTeamAuth | None = None
    team: TeamAuth | None = None
    if auth_path is not None:
        try:
            live = LiveTeamAuth.open(auth_path)  # re-read on change: revocation without restart
            team = live.current()
        except TeamConfigError as exc:
            print(f"myelin-hub: {exc}", file=sys.stderr)
            return 2
    if bool(ns.tls_cert) != bool(ns.tls_key):
        print("myelin-hub: --tls-cert and --tls-key go together", file=sys.stderr)
        return 2
    tls = bool(ns.tls_cert and ns.tls_key)
    refusal = check_bind(ns.host, team, tls=tls, behind_tls_proxy=ns.behind_tls_proxy)
    if refusal:
        print(f"myelin-hub: {refusal}", file=sys.stderr)
        return 2
    allow = ns.allow or os.environ.get(phone.ALLOW_ENV, "").replace(",", " ").split()
    if allow and not ns.tailnet:
        print("myelin-hub: --allow without --tailnet opens nothing", file=sys.stderr)
        return 2
    if ns.tailnet and (team is not None or not is_loopback_bind(ns.host)):
        print(
            "myelin-hub: --tailnet goes with Personal mode on loopback, not team mode",
            file=sys.stderr,
        )
        return 2
    root = (ns.vault or Path(os.environ.get("MYELIN_VAULT") or Path.cwd())).resolve()
    import uvicorn

    from myelin_hub_api.app import WEB_DIST, create_app

    app = create_app(root, serve_web=not ns.no_web, team=live)
    if team is not None and not app.state.service.ready:
        print(
            "myelin-hub: team mode needs an initialised Vault — run onboarding in Personal mode "
            "first",
            file=sys.stderr,
        )
        return 2
    away: phone.DoorServer | None = None
    if ns.tailnet:  # what is wrong with the door is said before anything is served
        try:
            if not app.state.service.ready:
                raise phone.DoorError("Vault 가 아직 없습니다. 먼저 PC 에서 온보딩을 마치세요")
            if not (WEB_DIST / "index.html").is_file():
                raise phone.DoorError("화면이 없습니다. 저장소에서 `make web` 을 실행하세요")
            own = phone.own_address()
            door = phone.Door.make(ns.tailnet, ns.tailnet_port, allow, own)
            away = phone.DoorServer(
                create_app(root, door=door, service=app.state.service),
                host=own,
                port=door.port,
                cert=ns.tailnet_cert,
                key=ns.tailnet_key,
            )
            away.begin()
        except phone.DoorError as exc:
            print(f"myelin-hub: {exc}", file=sys.stderr)
            return 2
    scheme = "https" if tls else "http"
    mode = (
        f"team mode: {len(team.users)} user(s), confidential notes withheld, access log on"
        if team is not None
        else "personal mode"
    )
    print(
        f"{PRODUCT_NAME} Hub → {scheme}://{ns.host}:{ns.port}  (vault: {root}"
        f"{'' if app.state.service.ready else ' — onboarding'} · {mode})"
    )
    if away is not None:
        print(f"  폰에서(읽기 전용): {door.url}  (허용 기기 {len(door.devices)}대)", flush=True)
    if team is not None and is_loopback_bind(ns.host):
        print("  team mode on loopback: reachable only through a local proxy / SSH tunnel")
    uvicorn.run(
        app,
        host=ns.host,
        port=ns.port,
        log_level="warning",
        ssl_certfile=str(ns.tls_cert) if tls else None,
        ssl_keyfile=str(ns.tls_key) if tls else None,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
