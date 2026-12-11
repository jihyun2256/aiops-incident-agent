"""실제 deploy/ 와 config/ 파일 전체에 대한 경계 통합 테스트."""

from pathlib import Path

from aiops_env.routing import check_deploy
from aiops_env.secret_refs import check_secret_refs, load_secret_map
from aiops_env.secret_refs import main as secret_refs_main
from aiops_env.versions import (
    check_manifest_versions,
    load_manifests,
    load_versions,
    pod_spec_of,
    validate_versions,
)

ROOT = Path(__file__).parents[2]
DEPLOY = ROOT / "deploy"


def test_real_repository_files_satisfy_all_checks():
    data = load_versions(ROOT / "config" / "versions.yaml")
    assert validate_versions(data) == []
    assert check_manifest_versions(data, DEPLOY) == []
    assert check_secret_refs(DEPLOY, load_secret_map(ROOT / "config" / "secret-map.yaml")) == []
    assert check_deploy(DEPLOY) == []
    assert secret_refs_main(["--deploy", str(DEPLOY)]) == 0

    applications = {}
    for _, doc in load_manifests(DEPLOY):
        kind, name = doc.get("kind"), (doc.get("metadata") or {}).get("name")
        assert name != "argocd-repo"  # 저장소가 공개라 접근 정보 Secret 을 만들지 않는다
        if kind == "Application":
            applications[name] = (doc["spec"].get("syncPolicy") or {}).get("automated")
        if kind == "Service":
            assert doc["spec"].get("type", "ClusterIP") == "ClusterIP"
        spec = pod_spec_of(doc)
        if spec is None:
            continue
        for container in spec["containers"]:
            resources = container.get("resources") or {}
            assert resources.get("requests", {}).get("memory"), f"{name}: 메모리 요청 없음"
            assert resources.get("limits", {}).get("memory"), f"{name}: 메모리 상한 없음"
        if spec.get("serviceAccountName", "").startswith("sa-"):
            assert spec.get("automountServiceAccountToken") is False

    assert applications["platform"] == {"selfHeal": True, "prune": True}
    assert applications["target-app"] is None  # 감시 대상 앱은 자동 동기화 끔
