"""config/versions.yaml 읽기와 검증, 그리고 deploy/ 매니페스트와의 버전 비교."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml

REQUIRED_TOOLS = (
    "kind",
    "kubernetes",
    "postgres",
    "argocd",
    "chaos-mesh",
    "prometheus",
    "alertmanager",
    "kube-state-metrics",
    "loki",
    "promtail",
)

_POD_KINDS = {"Pod", "Deployment", "StatefulSet", "DaemonSet", "Job", "CronJob", "ReplicaSet"}


def load_versions(path: str | Path) -> dict[str, Any]:
    """versions.yaml 을 읽어 딕셔너리로 돌려줍니다."""
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data if isinstance(data, dict) else {}


def validate_versions(data: dict[str, Any]) -> list[str]:
    """필수 도구가 모두 있고 버전이 비어 있지 않은지 검사합니다. 오류 목록을 돌려줍니다."""
    tools = data.get("tools")
    if not isinstance(tools, dict):
        return ["versions.yaml 에 tools 항목이 없습니다."]
    errors: list[str] = []
    for name in REQUIRED_TOOLS:
        entry = tools.get(name)
        if not isinstance(entry, dict):
            errors.append(f"필수 도구가 없습니다: {name}")
            continue
        version = entry.get("version")
        if not isinstance(version, str) or not version.strip():
            errors.append(f"버전이 비어 있습니다: {name}")
    return errors


def load_manifests(directory: str | Path) -> Iterator[tuple[Path, dict[str, Any]]]:
    """디렉터리 아래 모든 YAML 문서를 (파일 경로, 문서) 쌍으로 돌려줍니다."""
    root = Path(directory)
    files = sorted([*root.rglob("*.yaml"), *root.rglob("*.yml")])
    for path in files:
        with open(path, encoding="utf-8") as f:
            for doc in yaml.safe_load_all(f):
                if isinstance(doc, dict):
                    yield path, doc


def pod_spec_of(doc: dict[str, Any]) -> dict[str, Any] | None:
    """워크로드 문서에서 Pod 명세를 꺼냅니다. 워크로드가 아니면 None 입니다."""
    kind = doc.get("kind")
    if kind not in _POD_KINDS:
        return None
    spec = doc.get("spec") or {}
    if kind == "Pod":
        return spec
    if kind == "CronJob":
        spec = (spec.get("jobTemplate") or {}).get("spec") or {}
    return (spec.get("template") or {}).get("spec")


def split_image(image: str) -> tuple[str, str]:
    """'저장소:태그' 를 (저장소, 태그) 로 나눕니다. 태그가 없으면 빈 문자열입니다."""
    name = image.rsplit("/", 1)[-1]
    if ":" not in name:
        return image, ""
    repo, tag = image.rsplit(":", 1)
    return repo, tag


def _containers(spec: dict[str, Any]) -> list[dict[str, Any]]:
    return [*(spec.get("initContainers") or []), *(spec.get("containers") or [])]


def _application_sources(doc: dict[str, Any]) -> list[dict[str, Any]]:
    spec = doc.get("spec") or {}
    sources = list(spec.get("sources") or [])
    if spec.get("source"):
        sources.append(spec["source"])
    return sources


def check_manifest_versions(data: dict[str, Any], deploy_dir: str | Path) -> list[str]:
    """매니페스트의 이미지 태그와 차트 버전이 versions.yaml 과 같은지 비교합니다."""
    tools = data.get("tools") or {}
    by_image = {t["image"]: t["version"] for t in tools.values() if t.get("image")}
    by_chart = {t["chart"]: t["version"] for t in tools.values() if t.get("chart")}
    errors: list[str] = []
    for path, doc in load_manifests(deploy_dir):
        spec = pod_spec_of(doc)
        for container in _containers(spec or {}):
            repo, tag = split_image(str(container.get("image", "")))
            if repo not in by_image:
                errors.append(f"{path.name}: versions.yaml 에 없는 이미지입니다: {repo}")
            elif tag != by_image[repo]:
                errors.append(
                    f"{path.name}: {repo} 태그 '{tag}' 가 versions.yaml 의 "
                    f"'{by_image[repo]}' 와 다릅니다."
                )
        if doc.get("kind") == "Application":
            for source in _application_sources(doc):
                chart = source.get("chart")
                if not chart:
                    continue
                expected = by_chart.get(chart)
                if expected is None:
                    errors.append(f"{path.name}: versions.yaml 에 없는 차트입니다: {chart}")
                elif source.get("targetRevision") != expected:
                    errors.append(
                        f"{path.name}: 차트 {chart} 버전 '{source.get('targetRevision')}' 가 "
                        f"versions.yaml 의 '{expected}' 와 다릅니다."
                    )
    return errors
