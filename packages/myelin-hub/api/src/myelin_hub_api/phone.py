"""The Hub for the owner's own phone, over Tailscale (ADR-0019).

Beside the Personal Hub on 127.0.0.1 the same process opens one more door: HTTPS on this PC's
Tailscale IPv4 address, for the devices named with `--allow` only. The door is a *reading*
channel: it serves what the team role `read` may see (ADR-0016 allow-list), never a confidential
note, and no write — promoting stays a click on the PC (ADR-0009).

There is no login and no proxy. The Hub itself takes the connection, so the peer address is the
real one; Tailscale ties it to the device's key. `tailscale serve` would make every request look
local and is therefore not used, and `X-Forwarded-For` is never believed.
"""

from __future__ import annotations

import contextlib
import ipaddress
import logging
import re
import subprocess
import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from myelin_hub_api.team import ROLE_READ, AccessLog, route_role

LOG = logging.getLogger("uvicorn.error")
TAILNET = ipaddress.ip_network("100.64.0.0/10")
PORT = 8782  # 8781 is the Second Brain console, 8766 BrianBoard, 4443 the AEGIS edge gateway
TLS = Path("~/.config/myelin/tls")  # expanded when it is used
TAILNET_ENV = "MYELIN_TAILNET"
ALLOW_ENV = "MYELIN_TAILNET_ALLOW"
PORT_ENV = "MYELIN_TAILNET_PORT"
CERT_ENV = "MYELIN_TAILNET_CERT"
KEY_ENV = "MYELIN_TAILNET_KEY"
READ_ONLY = "폰에서는 읽기만 합니다. 승격·기각·설정은 PC 의 Hub 에서 하세요"
MAX_BODY = 256 * 1024
RENEW_EVERY = 600  # uvicorn ticks of 0.1 s
START_WITHIN = 15.0  # seconds
_NAME_RE = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+\.ts\.net")


class DoorError(ValueError):
    """The Hub is not opened to the phone."""


def tailnet_address(text: str) -> str:
    """An IPv4 address of a tailnet device — never one of the home network or the internet."""
    try:
        address = ipaddress.ip_address(text.strip())
    except ValueError:
        raise DoorError(f"IP 주소가 아닙니다: {text!r}") from None
    if address not in TAILNET:
        raise DoorError(f"Tailscale 의 IPv4 주소(100.64.0.0/10)가 아닙니다: {address}")
    return str(address)


def own_address() -> str:
    """The only address the door opens on: not the home network, not 0.0.0.0."""
    try:
        done = subprocess.run(
            ["tailscale", "ip", "-4"], capture_output=True, text=True, check=False, timeout=10
        )
    except (OSError, subprocess.TimeoutExpired):
        raise DoorError("tailscale 을 부를 수 없습니다. 설치했는지 보세요") from None
    if done.returncode or not done.stdout.strip():
        raise DoorError("이 PC 의 Tailscale 주소가 없습니다. `tailscale status` 를 보세요")
    return tailnet_address(done.stdout.split()[0])


@dataclass(frozen=True)
class Door:
    name: str  # of this PC in the tailnet — what the certificate is for
    port: int
    devices: frozenset[str]

    @classmethod
    def make(cls, name: str, port: int, devices: Sequence[str], own: str) -> Door:
        name = name.strip().rstrip(".").lower()
        if not _NAME_RE.fullmatch(name):
            raise DoorError(
                "--tailnet 에 이 PC 의 Tailscale 이름을 적으세요(<PC>.<tailnet>.ts.net)"
            )
        if not devices:
            raise DoorError("--allow 에 들어올 기기의 Tailscale 주소를 적으세요")
        allowed = frozenset(map(tailnet_address, devices))
        if own in allowed:  # whatever a proxy on this PC passes on would come in
            raise DoorError("--allow 에는 이 PC 가 아니라 폰의 주소를 적으세요")
        return cls(name, port, allowed)

    @property
    def host(self) -> str:
        """As a browser sends it."""
        return self.name if self.port == 443 else f"{self.name}:{self.port}"

    @property
    def url(self) -> str:
        return f"https://{self.host}"

    def refusal(self, peer: str, host: str, origin: str | None) -> str | None:
        if peer not in self.devices:
            return "허용하지 않은 기기입니다"
        if host.lower() != self.host:
            return "이 Host 로는 열지 않습니다"
        if origin is not None and origin.lower() != self.url:
            return "다른 사이트에서 온 요청은 받지 않습니다"
        return None


class DoorGate(BaseHTTPMiddleware):
    """Device → Host → Origin → reading routes only. Every `/api/*` request and every refused
    device is written to the access log."""

    def __init__(self, app: Any, door: Door, log: AccessLog) -> None:
        super().__init__(app)
        self.door, self.log = door, log

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        path, method = request.url.path, request.method
        peer = request.client.host if request.client else "?"

        def note(status: int) -> None:
            self.log.write(
                user="phone", role=ROLE_READ, method=method, path=path, status=status, client=peer
            )

        def deny(status: int, detail: str) -> Response:
            note(status)
            return JSONResponse({"detail": detail}, status_code=status)

        why = self.door.refusal(
            peer, request.headers.get("host", ""), request.headers.get("origin")
        )
        if why:
            return deny(403, why)
        if not path.startswith("/api/"):
            return await call_next(request) if method in ("GET", "HEAD") else deny(403, READ_ONLY)
        if path != "/api/health" and route_role(method, path) != ROLE_READ:
            return deny(403, READ_ONLY)
        if method == "POST":  # the assistant and the Pack check: read-only, but they take a body
            size = request.headers.get("content-length", "")
            if not size.isdigit() or int(size) > MAX_BODY:
                return deny(413, "요청이 너무 큽니다")
        response = await call_next(request)
        note(response.status_code)
        response.headers["Cache-Control"] = "no-store"
        return response


class DoorServer(uvicorn.Server):
    """The HTTPS door. Reads a renewed certificate without a restart."""

    def __init__(self, app: FastAPI, *, host: str, port: int, cert: Path, key: Path) -> None:
        self.files = (cert.expanduser(), key.expanduser())
        try:
            if not self._private():
                raise DoorError(f"다른 사람도 읽을 수 있는 키입니다. chmod 600 {key}")
            super().__init__(
                uvicorn.Config(
                    app,
                    host=host,
                    port=port,
                    log_level="warning",
                    server_header=False,
                    proxy_headers=False,  # the peer address must be the device's own
                    ssl_certfile=self.files[0],
                    ssl_keyfile=self.files[1],
                )
            )
            self.stamp = self._stamp()
            self.config.load()
        except OSError as exc:  # ssl.SSLError is one
            raise DoorError(
                f"인증서를 읽을 수 없습니다({type(exc).__name__}): {cert}, {key}"
            ) from None

    def _private(self) -> bool:
        return not self.files[1].stat().st_mode & 0o077

    def _stamp(self) -> tuple[int, ...]:
        return tuple(p.stat().st_mtime_ns for p in self.files)

    def renew(self) -> None:
        serving = self.config.ssl
        try:
            stamp = self._stamp()
            if serving is None or stamp == self.stamp:
                return
            if not self._private():
                LOG.error("새 인증서 키를 다른 사람도 읽을 수 있어 쓰지 않습니다. chmod 600")
                return
            # first into one that serves nobody: a mismatched pair must not break the live one
            type(serving)(serving.protocol).load_cert_chain(*self.files)
            serving.load_cert_chain(*self.files)
            self.stamp = stamp
        except OSError as exc:  # half written or gone: the old one still serves, look again later
            LOG.error("인증서를 다시 읽지 못했습니다: %s", type(exc).__name__)

    async def on_tick(self, counter: int) -> bool:
        if counter % RENEW_EVERY == 0:
            self.renew()
        return await super().on_tick(counter)

    def begin(self) -> None:
        """Serve in a thread that ends with the process. Returns once it answers."""

        def serve() -> None:
            with contextlib.suppress(SystemExit):  # uvicorn's answer to a port that is taken
                self.run()

        thread = threading.Thread(target=serve, name="phone-door", daemon=True)
        thread.start()
        until = time.monotonic() + START_WITHIN
        while not self.started:
            if not thread.is_alive() or time.monotonic() > until:
                raise DoorError(
                    f"포트 {self.config.port} 를 열지 못했습니다. 다른 프로그램이 쓰는지 보세요"
                )
            time.sleep(0.05)
