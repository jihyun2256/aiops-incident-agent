"""routing.py 단위 테스트: Alertmanager 라우팅과 플랫폼 규칙 점검."""

from pathlib import Path

import yaml
from aiops_env.routing import check_alertmanager, check_platform_rules

DATA = Path(__file__).parent / "data"


def _load(name: str) -> dict:
    return yaml.safe_load((DATA / name).read_text(encoding="utf-8"))


def test_rejects_bad_routing_and_rules():
    default_errors = check_alertmanager(_load("alertmanager-default-not-null.yaml"))
    route_errors = check_alertmanager(_load("alertmanager-route-without-incident.yaml"))
    rule_errors = check_platform_rules(_load("platform-rules-with-incident.yaml"))
    assert any("null" in e for e in default_errors)
    assert any("incident" in e for e in route_errors)
    assert any("incident" in e for e in rule_errors)


def test_accepts_valid_routing():
    assert check_alertmanager(_load("alertmanager-ok.yaml")) == []
    assert check_platform_rules({"groups": [{"rules": [{"alert": "A", "labels": {}}]}]}) == []
