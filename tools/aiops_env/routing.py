"""Alertmanager 라우팅과 Prometheus 알림 규칙을 검사합니다 (NFR1.1).

검사 항목: (1) 기본 수신처가 null, (2) incident="true" 알림만 수신 Pod 웹훅으로 감,
(3) 플랫폼 알림 규칙에는 incident 라벨이 없음.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from aiops_env.versions import load_manifests

RECEIVER_HOST = "alert-receiver"
ALERTMANAGER_CONFIGMAP = "alertmanager-config"
RULES_CONFIGMAP = "prometheus-rules"
PLATFORM_RULES_PREFIX = "platform-"


def _has_incident_matcher(route: dict[str, Any]) -> bool:
    matchers = [str(m).replace(" ", "") for m in route.get("matchers") or []]
    if 'incident="true"' in matchers:
        return True
    return str((route.get("match") or {}).get("incident")) == "true"


def check_alertmanager(config: dict[str, Any]) -> list[str]:
    """Alertmanager 설정 딕셔너리를 검사하고 오류 목록을 돌려줍니다."""
    errors: list[str] = []
    route = config.get("route") or {}
    receivers = {r.get("name"): r for r in config.get("receivers") or []}
    if route.get("receiver") != "null":
        errors.append(f"기본 수신처가 null 이 아닙니다: {route.get('receiver')!r}")
    null_receiver = receivers.get("null")
    if null_receiver is None or len(null_receiver) > 1:
        errors.append("null 수신처가 없거나 전송 설정을 가지고 있습니다.")
    if route.get("group_wait") != "5s":
        errors.append(f"group_wait 가 5s 가 아닙니다: {route.get('group_wait')!r}")
    for sub in route.get("routes") or []:
        target = receivers.get(sub.get("receiver"), {})
        urls = [w.get("url", "") for w in target.get("webhook_configs") or []]
        if not _has_incident_matcher(sub):
            errors.append(
                f'incident="true" 조건이 없는 하위 경로가 {sub.get("receiver")!r} 로 갑니다.'
            )
        if not urls or any(RECEIVER_HOST not in url for url in urls):
            errors.append(f"하위 경로의 수신처가 수신 Pod 웹훅이 아닙니다: {sub.get('receiver')!r}")
    return errors


def check_platform_rules(rule_file: dict[str, Any], name: str = "rules") -> list[str]:
    """플랫폼 알림 규칙에 incident 라벨이 없는지 검사합니다."""
    errors: list[str] = []
    for group in rule_file.get("groups") or []:
        for rule in group.get("rules") or []:
            if "incident" in (rule.get("labels") or {}):
                errors.append(
                    f"{name}: 플랫폼 규칙 {rule.get('alert')!r} 에 incident 라벨이 있습니다."
                )
    return errors


def check_deploy(deploy_dir: str | Path) -> list[str]:
    """deploy/ 의 ConfigMap 에서 설정을 꺼내 위 검사를 모두 실행합니다."""
    errors: list[str] = []
    found_am = found_rules = False
    for path, doc in load_manifests(deploy_dir):
        if doc.get("kind") != "ConfigMap":
            continue
        meta_name = (doc.get("metadata") or {}).get("name")
        data = doc.get("data") or {}
        if meta_name == ALERTMANAGER_CONFIGMAP:
            found_am = True
            errors += check_alertmanager(yaml.safe_load(data.get("alertmanager.yml", "")) or {})
        elif meta_name == RULES_CONFIGMAP:
            found_rules = True
            for key, text in data.items():
                if key.startswith(PLATFORM_RULES_PREFIX):
                    errors += check_platform_rules(yaml.safe_load(text) or {}, f"{path.name}:{key}")
    if not found_am:
        errors.append(f"ConfigMap {ALERTMANAGER_CONFIGMAP} 를 찾지 못했습니다.")
    if not found_rules:
        errors.append(f"ConfigMap {RULES_CONFIGMAP} 를 찾지 못했습니다.")
    return errors
