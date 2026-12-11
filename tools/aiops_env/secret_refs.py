"""서비스 Pod 가 허용된 Secret 만 참조하는지 검사합니다 (NFR7.6).

사용법: python -m aiops_env.secret_refs [--deploy deploy] [--map config/secret-map.yaml]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

from aiops_env.versions import load_manifests, pod_spec_of


def load_secret_map(path: str | Path) -> dict[str, Any]:
    """secret-map.yaml 을 읽습니다."""
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data if isinstance(data, dict) else {}


def referenced_secrets(spec: dict[str, Any]) -> set[str]:
    """Pod 명세가 참조하는 Secret 이름을 모두 모읍니다."""
    names: set[str] = set()
    for container in [*(spec.get("initContainers") or []), *(spec.get("containers") or [])]:
        for env in container.get("env") or []:
            ref = (env.get("valueFrom") or {}).get("secretKeyRef")
            if ref and ref.get("name"):
                names.add(ref["name"])
        for env_from in container.get("envFrom") or []:
            ref = env_from.get("secretRef")
            if ref and ref.get("name"):
                names.add(ref["name"])
    for volume in spec.get("volumes") or []:
        secret = volume.get("secret")
        if secret and secret.get("secretName"):
            names.add(secret["secretName"])
        for source in (volume.get("projected") or {}).get("sources") or []:
            if (source.get("secret") or {}).get("name"):
                names.add(source["secret"]["name"])
    for pull in spec.get("imagePullSecrets") or []:
        if pull.get("name"):
            names.add(pull["name"])
    return names


def check_secret_refs(deploy_dir: str | Path, secret_map: dict[str, Any]) -> list[str]:
    """deploy_dir 의 모든 Pod 명세를 검사하고 오류 목록을 돌려줍니다."""
    allowed: dict[str, list[str]] = secret_map.get("secrets") or {}
    admin: dict[str, list[str]] = secret_map.get("admin_secrets") or {}
    service_accounts = {sa for readers in allowed.values() for sa in readers}
    errors: list[str] = []
    for path, doc in load_manifests(deploy_dir):
        spec = pod_spec_of(doc)
        if spec is None:
            continue
        workload = (doc.get("metadata") or {}).get("name", "?")
        account = spec.get("serviceAccountName")
        for secret in sorted(referenced_secrets(spec)):
            where = f"{path.name}: {doc.get('kind')}/{workload}"
            if secret in admin:
                if workload not in admin[secret] or account in service_accounts:
                    errors.append(f"{where} 는 관리자 Secret '{secret}' 을 참조할 수 없습니다.")
            elif secret in allowed:
                if account not in allowed[secret]:
                    shown = account or "serviceAccountName 없음"
                    errors.append(
                        f"{where} ({shown}) 는 표에 없는 Secret '{secret}' 을 참조합니다."
                    )
            elif account in service_accounts:
                errors.append(f"{where} ({account}) 는 표에 없는 Secret '{secret}' 을 참조합니다.")
    return errors


def main(argv: list[str] | None = None) -> int:
    """명령줄 진입점입니다. 위반이 있으면 1 을 돌려줍니다."""
    parser = argparse.ArgumentParser(description="서비스 Pod 의 Secret 참조 점검")
    parser.add_argument("--deploy", default="deploy")
    parser.add_argument("--map", dest="map_path", default="config/secret-map.yaml")
    args = parser.parse_args(argv)
    errors = check_secret_refs(args.deploy, load_secret_map(args.map_path))
    for error in errors:
        print(f"[check-secret-refs] 위반: {error}", file=sys.stderr)
    if errors:
        return 1
    print("[check-secret-refs] 통과: Secret 참조가 표와 일치합니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
