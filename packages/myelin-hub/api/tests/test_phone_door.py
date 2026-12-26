"""Phone door over Tailscale (ADR-0019): who may come in, what is served, what never is."""

from __future__ import annotations

import http.client
import json
import ssl
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from myelin_hub_api import phone
from myelin_hub_api.__main__ import main
from myelin_hub_api.app import create_app
from myelin_hub_api.phone import Door, DoorError, DoorServer
from myelin_hub_api.service import HubService
from myelin_hub_api.team import ACCESS_LOG, TEAM_ROUTES, TeamAuth

from .conftest import CLICK, tree_hash
from .test_team_mode import (
    CONF_DRAFT,
    CONF_IP,
    CONF_NOTE,
    PUBLIC_DRAFT,
    READ_HASH,
    SECRET_WORD,
    _note,
)

OWN, PHONE, OTHER = "100.64.0.1", "100.64.0.2", "100.64.0.3"
NAME = "pc.example.ts.net"
DOOR = Door.make(NAME, 8782, [PHONE], OWN)


@pytest.fixture
def door_vault(vault_root: Path) -> Path:
    for rel, nid, status in (
        (CONF_NOTE, "20261018-0900-ph", "verified"),
        (CONF_DRAFT, "20261018-0901-ph", "draft"),
    ):
        p = vault_root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(_note(nid, "confidential", SECRET_WORD, status), encoding="utf-8")
    return vault_root


def _client(root: Path, peer: str = PHONE, base: str = DOOR.url) -> TestClient:
    return TestClient(
        create_app(root, serve_web=False, door=DOOR), base_url=base, client=(peer, 50000)
    )


@pytest.fixture
def away(door_vault: Path) -> Iterator[TestClient]:
    with _client(door_vault) as c:
        yield c


# ------------------------------------------------------------------ the door itself
@pytest.mark.parametrize(
    ("name", "devices"),
    [
        ("pc", [PHONE]),
        ("pc.example.com", [PHONE]),
        (NAME, []),
        (NAME, [OWN]),
        (NAME, [PHONE, OWN]),
        (NAME, ["192.168.0.7"]),
        (NAME, ["127.0.0.1"]),
        (NAME, ["0.0.0.0"]),
        (NAME, ["100.64.0.0/10"]),
        (NAME, ["*"]),
    ],
)
def test_door_refuses_unsafe_definitions(name: str, devices: list[str]) -> None:
    with pytest.raises(DoorError):
        Door.make(name, 8782, devices, OWN)


def test_own_address_must_be_a_tailnet_address(monkeypatch: pytest.MonkeyPatch) -> None:
    def answer(code: int, out: str) -> None:
        monkeypatch.setattr(
            phone.subprocess,
            "run",
            lambda *a, **k: subprocess.CompletedProcess(a, code, stdout=out, stderr=""),
        )

    answer(0, f"{OWN}\n")
    assert phone.own_address() == OWN
    for code, out in ((1, ""), (0, ""), (0, "192.168.0.7\n")):
        answer(code, out)
        with pytest.raises(DoorError):
            phone.own_address()


# ------------------------------------------------------------------ who may come in
def test_only_the_named_device_with_the_right_host_and_origin(door_vault: Path) -> None:
    for peer in (OTHER, OWN, "127.0.0.1", "192.168.0.7"):
        with _client(door_vault, peer=peer) as c:
            for path in ("/", "/api/health", "/api/notes"):
                assert c.get(path).status_code == 403, (peer, path)
            # a claimed address is never believed
            assert c.get("/api/notes", headers={"X-Forwarded-For": PHONE}).status_code == 403
    for base in (f"https://{OWN}:8782", f"https://{NAME}", "https://evil.example:8782"):
        with _client(door_vault, base=base) as c:
            assert c.get("/api/notes").status_code == 403, base
    with _client(door_vault) as c:
        assert c.get("/api/notes").status_code == 200
        assert c.get("/api/notes", headers={"Origin": DOOR.url}).status_code == 200
        for origin in ("https://evil.example", f"https://{NAME}", "null"):
            assert c.get("/api/notes", headers={"Origin": origin}).status_code == 403


# ------------------------------------------------------------------ what it may do
def test_every_route_but_the_reading_ones_is_refused(away: TestClient, door_vault: Path) -> None:
    before = tree_hash(door_vault)
    allowed = 0
    for route in away.app.routes:  # type: ignore[attr-defined]
        path = getattr(route, "path", "")
        if not path.startswith("/api/") or path == "/api/health":
            continue
        concrete = path.replace("{ref:path}", PUBLIC_DRAFT).replace("{name}", "x")
        for method in route.methods - {"HEAD"}:
            reads = any(
                m == method and p.match(concrete) and r == "read" for m, p, r in TEAM_ROUTES
            )
            res = away.request(method, concrete, headers=CLICK, json={})
            if reads:
                allowed += 1
                assert res.status_code != 403, (method, path)
            else:
                assert res.status_code == 403, (method, path)
    assert allowed >= 10
    assert tree_hash(door_vault) == before


def test_no_click_can_promote_from_the_phone(away: TestClient, door_vault: Path) -> None:
    before = tree_hash(door_vault)
    for url in (f"/api/review/promote/{PUBLIC_DRAFT}", f"/api/review/reject/{PUBLIC_DRAFT}"):
        assert away.post(url, headers=CLICK, json={}).status_code == 403
    assert away.put("/api/settings", headers=CLICK, json={}).status_code == 403
    assert tree_hash(door_vault) == before


def test_large_bodies_are_refused(away: TestClient) -> None:
    big = "x" * (phone.MAX_BODY + 1)
    assert away.post("/api/packs/validate", json={"pack_yaml": big}).status_code == 413


# ------------------------------------------------------------------ what it never says
def test_confidential_notes_never_reach_the_phone(away: TestClient, door_vault: Path) -> None:
    for ref in (CONF_NOTE, CONF_IP, CONF_DRAFT):
        assert away.get(f"/api/notes/{ref}").status_code == 404
    everything = "".join(
        away.get(u).text
        for u in (
            "/api/notes?limit=1000",
            f"/api/search?q={SECRET_WORD}",
            "/api/review",
            "/api/vault",
            "/api/patches",
        )
    )
    for hidden in (SECRET_WORD, "기밀 설계 메모", "기밀 초안", Path(CONF_IP).stem, str(door_vault)):
        assert hidden not in everything
    assert away.app.state.assistant.force_external is True  # type: ignore[attr-defined]


def test_the_vault_answer_is_marked_and_has_no_owner_details(away: TestClient) -> None:
    v = away.get("/api/vault").json()
    assert (v["mode"], v["root"]) == ("phone", "")
    assert "email" not in v["owner"]
    assert away.get("/api/health").json() == {
        "ok": True,
        "mode": "phone",
        "version": away.get("/api/health").json()["version"],
    }


def test_requests_and_refusals_are_logged(door_vault: Path) -> None:
    with _client(door_vault) as c:
        c.get("/api/notes")
    with _client(door_vault, peer=OTHER) as c:
        c.get("/")
    rows = [json.loads(x) for x in (door_vault / ACCESS_LOG).read_text().splitlines()]
    assert [(r["client"], r["status"]) for r in rows] == [(PHONE, 200), (OTHER, 403)]


# ------------------------------------------------------------------ beside the Personal Hub
def test_the_pc_keeps_its_own_view_on_the_shared_service(door_vault: Path) -> None:
    svc = HubService.open(door_vault)
    here = create_app(door_vault, serve_web=False, service=svc)
    there = create_app(door_vault, serve_web=False, service=svc, door=DOOR)
    assert here.state.assistant.force_external is False
    with (
        TestClient(here) as pc,
        TestClient(there, base_url=DOOR.url, client=(PHONE, 50000)) as away,
    ):
        assert pc.get(f"/api/notes/{CONF_NOTE}").status_code == 200
        assert away.get(f"/api/notes/{CONF_NOTE}").status_code == 404
        r = pc.post(f"/api/review/promote/{CONF_DRAFT}", headers=CLICK, json={"domain": "D2"})
        assert r.status_code == 200, r.text
        assert SECRET_WORD not in away.get(f"/api/search?q={SECRET_WORD}").text


def test_one_app_is_one_channel(door_vault: Path) -> None:
    team = TeamAuth.from_mapping(
        {"users": [{"name": "a", "role": "read", "token_sha256": READ_HASH}]}
    )
    with pytest.raises(ValueError, match="one channel"):
        create_app(door_vault, serve_web=False, team=team, door=DOOR)


# ------------------------------------------------------------------ TLS
def _certificate(where: Path, name: str = NAME) -> tuple[Path, Path]:
    cert, key = where / "hub.crt", where / "hub.key"
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
         "-nodes", "-days", "2", "-subj", f"/CN={name}", "-addext", f"subjectAltName=DNS:{name}",
         "-keyout", str(key), "-out", str(cert)],
        check=True, capture_output=True,
    )  # fmt: skip
    key.chmod(0o600)
    return cert, key


def _served(port: int) -> bytes | None:
    ctx = ssl.create_default_context()
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
    conn = http.client.HTTPSConnection("127.0.0.1", port, timeout=5, context=ctx)
    conn.connect()
    try:
        assert conn.sock is not None
        return conn.sock.getpeercert(binary_form=True)
    finally:
        conn.close()


def test_tls_door_answers_refuses_and_renews(door_vault: Path, tmp_path: Path) -> None:
    import socket

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    cert, key = _certificate(tmp_path)
    door = Door(NAME, port, frozenset({"127.0.0.1"}))  # loopback: only a test can say so
    app = create_app(door_vault, serve_web=False, door=door)
    server = DoorServer(app, host="127.0.0.1", port=port, cert=cert, key=key)
    server.begin()
    try:
        ctx = ssl.create_default_context(cafile=str(cert))
        ctx.check_hostname = False
        conn = http.client.HTTPSConnection("127.0.0.1", port, timeout=5, context=ctx)
        conn.request("GET", "/api/vault", headers={"Host": door.host})
        res = conn.getresponse()
        assert (res.status, json.loads(res.read())["mode"]) == (200, "phone")
        # a header cannot turn an allowed device into another one, or the other way round
        conn.request("GET", "/api/vault", headers={"Host": "x", "X-Forwarded-For": "127.0.0.1"})
        res = conn.getresponse()
        res.read()
        assert res.status == 403
        conn.close()

        first = _served(port)
        cert.write_text("half written")
        server.renew()
        assert _served(port) == first  # the old one still serves
        _certificate(tmp_path)
        key.chmod(0o644)
        server.renew()
        assert _served(port) == first  # a key others can read is not used
        key.chmod(0o600)
        server.stamp = ()
        server.renew()
        assert _served(port) != first
        # the port is taken now: a second door says so instead of hanging
        with pytest.raises(DoorError, match=str(port)):
            DoorServer(app, host="127.0.0.1", port=port, cert=cert, key=key).begin()
    finally:
        server.should_exit = True


def test_unusable_certificates_stop_the_start(door_vault: Path, tmp_path: Path) -> None:
    app = create_app(door_vault, serve_web=False, door=DOOR)
    with pytest.raises(DoorError):
        DoorServer(app, host=OWN, port=8782, cert=tmp_path / "no.crt", key=tmp_path / "no.key")
    cert, key = _certificate(tmp_path)
    key.chmod(0o640)
    with pytest.raises(DoorError, match="chmod 600"):
        DoorServer(app, host=OWN, port=8782, cert=cert, key=key)


# ------------------------------------------------------------------ the command
def test_cli_refuses_before_serving_anything(
    door_vault: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import uvicorn

    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("x")
    monkeypatch.setattr("myelin_hub_api.app.WEB_DIST", dist)
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: pytest.fail("served"))
    monkeypatch.setattr(phone, "own_address", lambda: OWN)
    for var in (phone.TAILNET_ENV, phone.ALLOW_ENV, phone.PORT_ENV, phone.CERT_ENV, phone.KEY_ENV):
        monkeypatch.delenv(var, raising=False)
    vault = ["--vault", str(door_vault)]
    empty = tmp_path / "empty"
    empty.mkdir()
    auth = tmp_path / "auth.yaml"
    auth.write_text(f"users: [{{name: a, role: read, token_sha256: {READ_HASH}}}]\n")
    auth.chmod(0o600)
    missing = ["--tailnet-cert", str(tmp_path / "no.crt"), "--tailnet-key", str(tmp_path / "no")]
    for args, said in (
        ([*vault, "--allow", PHONE], "--tailnet"),
        ([*vault, "--tailnet", NAME], "--allow"),
        ([*vault, "--tailnet", NAME, "--allow", OWN], "폰의 주소"),
        ([*vault, "--tailnet", NAME, "--allow", PHONE, "--auth-file", str(auth)], "team mode"),
        (["--vault", str(empty), "--tailnet", NAME, "--allow", PHONE], "온보딩"),
        ([*vault, "--tailnet", NAME, "--allow", PHONE, *missing], "인증서"),
    ):
        assert main(args) == 2, args
        assert said in capsys.readouterr().err, args
    monkeypatch.setenv(phone.TAILNET_ENV, NAME)
    monkeypatch.setenv(phone.ALLOW_ENV, f"{PHONE}, 10.0.0.1")
    assert main(vault) == 2
    assert "10.0.0.1" in capsys.readouterr().err
    (dist / "index.html").unlink()
    assert main(vault) == 2
    assert "make web" in capsys.readouterr().err
