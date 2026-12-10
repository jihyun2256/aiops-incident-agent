"""scripts/ 경계 테스트: 줄바꿈과 secrets-apply 의 경로 거부 (클러스터 없이 인자 검사만)."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
SCRIPTS = ROOT / "scripts"


def _bash_works() -> bool:
    if shutil.which("bash") is None:
        return False
    try:
        result = subprocess.run(["bash", "-c", "true"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def test_scripts_use_lf_and_secrets_apply_rejects_mnt_path():
    files = [p for p in SCRIPTS.iterdir() if p.is_file()]
    assert {p.name for p in files} >= {"up", "down", "secrets-apply", "backup-db", "restore-check"}
    for path in files:
        assert b"\r" not in path.read_bytes(), f"{path.name}: CRLF 가 있습니다"

    if not _bash_works():
        pytest.skip("bash 를 실행할 수 없어 secrets-apply 거부 확인은 건너뜁니다.")
    result = subprocess.run(
        ["bash", "scripts/secrets-apply", "--file", "/mnt/c/example/secrets.env"],
        cwd=ROOT,
        capture_output=True,
        timeout=60,
    )
    # 종료 코드 2 는 스크립트가 인자 검사에서 거부했다는 뜻이며 kubectl 은 실행되지 않았다.
    assert result.returncode == 2
