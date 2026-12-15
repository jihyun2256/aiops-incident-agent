"""scripts/ 경계 테스트: 줄바꿈과 secrets-apply 의 경로 거부 (클러스터 없이 인자 검사만)."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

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


def test_powershell_scripts_have_utf8_bom():
    # BOM 이 없으면 Windows PowerShell 5.1 이 CP949 로 읽어 한글이 깨진다.
    ps1_files = list(SCRIPTS.glob("*.ps1"))
    assert ps1_files, "scripts/ 에 ps1 파일이 없습니다"
    for path in ps1_files:
        assert path.read_bytes().startswith(b"\xef\xbb\xbf"), f"{path.name}: UTF-8 BOM 이 없습니다"


def test_measure_memory_lists_distro_disks():
    # Ubuntu 같은 배포판 디스크는 레지스트리 BasePath 로 찾는다.
    text = (SCRIPTS / "measure-memory.ps1").read_text(encoding="utf-8-sig")
    assert "CurrentVersion\\Lxss" in text and "BasePath" in text


def _run_down(docker_exit_code: int) -> subprocess.CompletedProcess:
    # docker 와 kind 를 셸 함수로 바꿔 끼워 실제 Docker 없이 scripts/down 의 분기만 확인한다.
    prelude = (
        f"docker() {{ return {docker_exit_code}; }}; kind() {{ return 0; }}; "
        "export -f docker kind; "
    )
    return subprocess.run(
        ["bash", "-c", prelude + "bash scripts/down"],
        cwd=ROOT,
        capture_output=True,
        timeout=60,
        stdin=subprocess.DEVNULL,
    )


def test_down_fails_when_docker_is_unreachable():
    # Docker 에 연결할 수 없을 때 "클러스터 없음" 으로 정상 종료하면 삭제된 줄로 착각한다.
    if not _bash_works():
        pytest.skip("bash 를 실행할 수 없어 down 확인은 건너뜁니다.")
    result = _run_down(1)
    assert result.returncode == 1
    assert b"Docker" in result.stderr


def test_down_with_docker_up_and_no_cluster_exits_zero():
    if not _bash_works():
        pytest.skip("bash 를 실행할 수 없어 down 확인은 건너뜁니다.")
    assert _run_down(0).returncode == 0


def test_check_bedrock_default_model_matches_versions_yaml():
    versions = yaml.safe_load((ROOT / "config" / "versions.yaml").read_text(encoding="utf-8"))
    expected = versions["tools"]["bedrock-model"]["version"]
    script = (SCRIPTS / "check-bedrock").read_text(encoding="utf-8")
    assert f"AIOPS_BEDROCK_MODEL_ID:-{expected}}}" in script


def test_up_placeholder_check_looks_only_at_repo_url_lines():
    script = (SCRIPTS / "up").read_text(encoding="utf-8")
    assert "grep -rEq '^[[:space:]]*repoURL:.*example-owner' deploy/argocd" in script
    # up 이 쓰는 것과 같은 패턴: repoURL 줄만 보고 주석은 보지 않는다
    pattern = re.compile(r"^\s*repoURL:.*example-owner")
    assert pattern.search("  repoURL: https://github.com/example-owner/x.git")
    assert not pattern.search("# repoURL 의 example-owner 를 바꾸세요")
    for path in (ROOT / "deploy" / "argocd").rglob("*.yaml"):
        for line in path.read_text(encoding="utf-8").splitlines():
            assert not pattern.search(line), (
                f"{path.name}: repoURL 에 example-owner 가 남아 있습니다"
            )


def test_default_app_project_is_narrow_and_applied_before_root_app():
    project = yaml.safe_load(
        (ROOT / "deploy" / "argocd" / "default-project.yaml").read_text(encoding="utf-8")
    )
    assert project["kind"] == "AppProject"
    assert project["metadata"]["name"] == "default"
    spec = project["spec"]
    assert spec["sourceRepos"] == [
        "https://github.com/jihyun2256/aiops-incident-agent.git",
        "https://charts.chaos-mesh.org",
    ]
    assert [d["server"] for d in spec["destinations"]] == ["https://kubernetes.default.svc"]

    script = (SCRIPTS / "up").read_text(encoding="utf-8")
    install = script.index("core-install.yaml")
    project_apply = script.index("kc apply -f deploy/argocd/default-project.yaml")
    root_apply = script.index("kc apply -f deploy/argocd/root-app.yaml")
    assert install < project_apply < root_apply


def test_up_sets_argocd_controller_memory_to_256Mi_512Mi():
    script = (SCRIPTS / "up").read_text(encoding="utf-8")
    line = next(
        ln
        for ln in script.splitlines()
        if "statefulset/argocd-application-controller" in ln and "set resources" in ln
    )
    assert "--requests=memory=256Mi" in line
    assert "--limits=memory=512Mi" in line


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
