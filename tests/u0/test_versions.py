"""versions.py 단위 테스트: 필수 도구 검사와 매니페스트 버전 비교."""

from pathlib import Path

from aiops_env.versions import check_manifest_versions, load_versions, validate_versions

DATA = Path(__file__).parent / "data"


def test_rejects_missing_tool_and_empty_version():
    missing = validate_versions(load_versions(DATA / "versions-missing-tool.yaml"))
    empty = validate_versions(load_versions(DATA / "versions-empty-version.yaml"))
    assert any("loki" in e for e in missing)
    assert any("prometheus" in e for e in empty)
    assert validate_versions({}) == ["versions.yaml 에 tools 항목이 없습니다."]


def test_accepts_valid_versions_file():
    assert validate_versions(load_versions(DATA / "versions-ok.yaml")) == []


def test_detects_manifest_version_mismatch():
    data = load_versions(DATA / "versions-ok.yaml")
    errors = check_manifest_versions(data, DATA / "manifest-version-mismatch")
    assert len(errors) == 1
    assert "v9.9.9" in errors[0]
