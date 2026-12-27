"""run_myelin.sh — argument handling and fail-closed paths (no server is started)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _run(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "MYELIN_VAULT"}
    env |= {"HOME": str(tmp_path), "MYELIN_RUN_DIR": str(tmp_path / "run")}
    return subprocess.run(
        [str(REPO / "run_myelin.sh"), *args], env=env, capture_output=True, text=True, timeout=30
    )


def test_help_and_unknown_argument(tmp_path: Path) -> None:
    assert "--vault" in _run(tmp_path, "--help").stdout
    assert _run(tmp_path, "--bogus").returncode == 2


def test_start_refuses_missing_or_ambiguous_vault(tmp_path: Path) -> None:
    assert _run(tmp_path, "start", "--vault", str(tmp_path / "nope")).returncode == 1
    for name in ("a", "b"):
        (tmp_path / "Vaults" / name).mkdir(parents=True)
        (tmp_path / "Vaults" / name / "myelin.yaml").touch()
    result = _run(tmp_path, "start")
    assert result.returncode == 1
    assert "--vault" in result.stderr


def test_stop_never_kills_a_process_it_did_not_start(tmp_path: Path) -> None:
    other = subprocess.Popen(["sleep", "30"], start_new_session=True)
    try:
        (tmp_path / "run").mkdir()
        # reused PID: the recorded kernel start time does not match
        (tmp_path / "run" / "be.pid").write_text(f"{other.pid} 1 8787\n", encoding="utf-8")
        assert _run(tmp_path, "status").returncode == 1
        assert _run(tmp_path, "stop").returncode == 0
        assert other.poll() is None
    finally:
        other.kill()
        other.wait()
