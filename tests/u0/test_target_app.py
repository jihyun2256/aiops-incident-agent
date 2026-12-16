"""대상 앱(deploy/target-app)과 그 지표, 알림 규칙에 대한 경계 테스트 (파일만 검사)."""

from pathlib import Path

import yaml
from aiops_env.versions import load_manifests, pod_spec_of

ROOT = Path(__file__).parents[2]
TARGET = ROOT / "deploy" / "target-app"
SERVICES = ("product-api", "order-api", "payment-api")
SECRET_ENV_NAMES = {
    "DB_PASSWORD",
    "DB_USER",
    "DB_NAME",
    "JWT_SECRET",
    "ENCRYPTION_KEY",
    "ENCRYPTION_IV",
}


def _docs():
    return list(load_manifests(TARGET))


def _workloads():
    return {
        doc["metadata"]["name"]: doc
        for _, doc in _docs()
        if doc.get("kind") in {"Deployment", "StatefulSet"}
    }


def test_target_app_has_no_hpa_and_pins_no_namespace():
    for path, doc in _docs():
        assert doc.get("kind") != "HorizontalPodAutoscaler", f"{path.name}: HPA 는 쓰지 않습니다"
        # namespace 는 ArgoCD Application(destination)이 정하므로 매니페스트에 적지 않는다.
        assert "namespace" not in (doc.get("metadata") or {}), (
            f"{path.name}: namespace 를 고정했습니다"
        )


def test_every_target_workload_runs_one_replica_with_resources():
    workloads = _workloads()
    assert {"product-api", "order-api", "payment-api", "target-mysql", "redis", "loadgen"} <= set(
        workloads
    )
    for name, doc in workloads.items():
        assert doc["spec"]["replicas"] == 1, f"{name}: replicas 가 1 이 아닙니다"
        for container in pod_spec_of(doc)["containers"]:
            resources = container["resources"]
            assert resources["requests"]["memory"] and resources["limits"]["memory"], name


def test_services_have_ready_and_health_probes_without_db_in_liveness():
    for name in SERVICES:
        spec = pod_spec_of(_workloads()[name])
        container = spec["containers"][0]
        assert container["imagePullPolicy"] == "IfNotPresent"
        assert container["readinessProbe"]["httpGet"]["path"] == "/readiness"
        # DB 장애로 Pod 가 다시 시작되지 않도록 liveness 는 /health 만 본다.
        assert container["livenessProbe"]["httpGet"]["path"] == "/health"
        assert container["image"].endswith(":v1"), f"{name}: 기준 이미지는 v1 입니다"


def test_secret_values_come_from_secrets_and_order_url_is_explicit():
    for name in SERVICES:
        container = pod_spec_of(_workloads()[name])["containers"][0]
        env = {e["name"]: e for e in container["env"]}
        for key in SECRET_ENV_NAMES & set(env):
            assert "value" not in env[key], f"{name}: {key} 를 값으로 적었습니다"
            assert "secretKeyRef" in env[key]["valueFrom"], f"{name}: {key}"
    payment_env = {
        e["name"]: e for e in pod_spec_of(_workloads()["payment-api"])["containers"][0]["env"]
    }
    assert payment_env["ORDER_API_URL"]["value"] == "http://order-api.target-app.svc.cluster.local"
    assert payment_env["REDIS_HOST"]["value"] == "redis"


def test_mysql_seed_marks_assumptions_and_uses_fake_data_only():
    config = next(d for _, d in _docs() if d.get("kind") == "ConfigMap")
    schema, seed = config["data"]["01-schema.sql"], config["data"]["02-seed.sql"]
    assert "[추정]" in schema
    assert "user_id INT PRIMARY KEY" in schema  # orders.user_id, payments.user_id 와 같은 INT
    assert seed.count("INSERT INTO users") == 1  # 테스트 사용자는 1명
    assert "example.com" in seed


def _prometheus_configmap(name):
    path = ROOT / "deploy" / "platform" / "prometheus" / "prometheus-config.yaml"
    with open(path, encoding="utf-8") as f:
        for doc in yaml.safe_load_all(f):
            if doc and doc["metadata"]["name"] == name:
                return doc["data"]
    raise AssertionError(name)


def test_prometheus_scrapes_target_services_and_has_incident_rules():
    config = yaml.safe_load(_prometheus_configmap("prometheus-config")["prometheus.yml"])
    job = next(j for j in config["scrape_configs"] if j["job_name"] == "target-app")
    targets = {t["targets"][0].split(".")[0]: t["labels"]["service"] for t in job["static_configs"]}
    assert targets == {s: s for s in SERVICES}

    rules = yaml.safe_load(_prometheus_configmap("prometheus-rules")["target-app-rules.yml"])
    alerts = {r["alert"]: r for g in rules["groups"] for r in g["rules"]}
    assert set(alerts) == {"TargetAppHighErrorRate", "TargetAppReplicasNotReady"}
    for alert in alerts.values():
        assert alert["labels"]["incident"] == "true"
        assert {"serviceName", "alertRule"} <= set(alert["labels"])
    # DB 장애로 readiness 가 빠져 5xx 가 사라져도 잡히는 Ready replica 부족 규칙
    assert "kube_deployment_status_replicas_ready" in alerts["TargetAppReplicasNotReady"]["expr"]


def test_metrics_overlay_registers_before_routes_and_excludes_probes():
    metrics = (ROOT / "target-app" / "image" / "metrics.js").read_text(encoding="utf-8")
    for token in ("includeMethod: true", "includePath: true", "includeStatusCode: true"):
        assert token in metrics
    for route in ("/health", "/readiness", "/metrics"):
        assert route in metrics
    dockerfile = (ROOT / "target-app" / "image" / "Dockerfile.overlay").read_text(encoding="utf-8")
    # app.js 의 'const app = express();' 바로 뒤에 넣으므로 모든 라우트보다 먼저 등록된다.
    assert "/^const app = express();/a app.use(metricsMiddleware);" in dockerfile
    # v2-bad 는 GET /products 쿼리만 바꾼다
    assert "FROM products_removed ORDER BY id DESC" in dockerfile
