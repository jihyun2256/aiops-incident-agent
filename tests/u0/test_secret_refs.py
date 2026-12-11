"""secret_refs.py 단위 테스트: 서비스 Pod 의 Secret 참조 점검."""

from pathlib import Path

from aiops_env.secret_refs import check_secret_refs, load_secret_map

DATA = Path(__file__).parent / "data"
SECRET_MAP = load_secret_map(Path(__file__).parents[2] / "config" / "secret-map.yaml")


def test_detects_service_pod_referencing_postgres_admin():
    errors = check_secret_refs(DATA / "secret-refs-admin", SECRET_MAP)
    assert len(errors) == 1
    assert "postgres-admin" in errors[0]


def test_detects_secret_not_in_table():
    errors = check_secret_refs(DATA / "secret-refs-unknown", SECRET_MAP)
    assert len(errors) == 1
    assert "slack" in errors[0]


def test_detects_service_pod_without_service_account():
    errors = check_secret_refs(DATA / "secret-refs-no-serviceaccount", SECRET_MAP)
    assert len(errors) == 1
    assert "executor-db" in errors[0]


def test_accepts_manifests_that_follow_the_table():
    assert check_secret_refs(DATA / "secret-refs-ok", SECRET_MAP) == []
