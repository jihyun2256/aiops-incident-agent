## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-10T08:48:53Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | tools/aiops_env/secret_refs.py > check_secret_refs (`elif account in service_accounts and ...` 분기) | Secret 참조 점검은 `serviceAccountName`이 `sa-agent`, `sa-executor`, `sa-evaluator` 중 하나인 Pod만 검사합니다. `serviceAccountName`을 빼먹은 서비스 Pod가 `executor-db`나 `slack` 같은 Secret을 참조해도 `account`가 `None`이라 어떤 위반도 보고되지 않습니다. tests/u0/data의 세 사례는 모두 ServiceAccount가 지정된 경우만 다룹니다. NFR7.6의 주된 통제가 필드 하나를 생략하면 우회됩니다. | `config/secret-map.yaml`의 `secrets`에 있는 Secret을 참조하는 Pod 중 ServiceAccount가 표에 없거나 비어 있는 것은 위반으로 보고하게 고치고, ServiceAccount를 생략한 사례 테스트 데이터를 하나 추가합니다. | New |
| R-02 | Major | .gitignore; `.coverage`, `tools/aiops_env.egg-info/` | `git check-ignore -v .coverage tools/aiops_env.egg-info/PKG-INFO`가 아무 규칙도 찾지 못했습니다(출력 없음). 둘 다 `git status`에서 추적 후보이며 `tools/aiops_env.egg-info/`는 source-manifest.json의 writes에도 들어 있습니다. 저장소가 공개라서 생성물과 로컬 빌드 정보가 그대로 올라갑니다. code-summary.md가 열린 항목으로 인정했지만 해결되지 않았습니다. | `.gitignore`에 `*.egg-info/`, `.coverage`, `.pytest_cache/`를 추가하고, source-manifest.json에서 egg-info 항목을 뺍니다. | New |
| R-03 | Minor | scripts/measure-memory.ps1 | 파일이 BOM 없는 UTF-8이고 비ASCII 바이트가 543개입니다(첫 바이트 `60,35,10`). 이 환경의 셸은 Windows PowerShell 5.1이므로 한글 메시지가 깨지고 인코딩에 따라 파싱 오류가 날 수 있습니다. code-summary.md가 위험으로 적었지만 고치지 않았습니다. 이 스크립트가 메모리 5GB 통과 판정을 냅니다. | UTF-8 BOM으로 저장하거나(`.gitattributes`의 LF 고정은 유지) 메시지를 ASCII로 바꿉니다. | New |
| R-04 | Minor | tests/u0/test_repo_manifests.py | 설계의 핵심 값 일부를 검사하는 테스트가 없습니다. Prometheus `retention.time=3d`, Loki `retention_period: 24h`, PostgreSQL `timezone=UTC`, `CREATE EXTENSION vector`가 대상입니다. 이 값을 바꿔도 9개 테스트가 모두 통과합니다. `automountServiceAccountToken is False` 단언은 `sa-`로 시작하는 ServiceAccount를 쓰는 워크로드에만 걸리는데, 현재 그런 워크로드가 없어서 아무것도 검사하지 않습니다. | 위 네 값과 service-accounts 3개의 `automountServiceAccountToken: false`를 확인하는 단언을 추가하고, 공허한 단언은 ServiceAccount 정의 자체를 검사하도록 바꿉니다. | New |
| R-05 | Minor | scripts/check-secret-refs | 스크립트가 시스템 `python3`를 그대로 실행하지만 `tools/aiops_env`는 PyYAML에 의존합니다(`pyproject.toml`의 `dependencies`). docs/u0-environment.md는 `.venv-wsl`을 따로 만들라고 하지만 스크립트가 그 가상 환경을 찾거나 의존성 누락을 알려 주지는 않습니다. 가상 환경을 켜지 않은 WSL에서는 `ModuleNotFoundError`로 끝납니다. 이 환경에서는 bash를 실행할 수 없어 직접 확인하지 못했습니다. | `.venv-wsl/bin/python3`이 있으면 그것을 쓰고 없으면 설치 방법을 한 줄로 안내하도록 하거나, 문서에 활성화 명령을 명시합니다. | New |
| R-06 | Minor | .github/workflows/ci.yml > build-and-tag | 하는 일이 `echo`뿐인 자리표시 job에 `contents: write`와 `packages: write`가 부여되어 있습니다. U1이 채우기 전까지 불필요한 쓰기 권한입니다. | U1이 실제 단계를 넣을 때까지 `contents: read`만 주거나 job을 주석 처리합니다. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| `.venv\Scripts\python.exe -m pytest tests/u0 -q --cov=tools/aiops_env` | 9 passed, 1 skipped, 커버리지 91.35% (하한 80% 충족) | 보고된 값과 일치합니다. 건너뛴 1개는 bash 부재로 `secrets-apply`의 `/mnt` 거부 확인이며 code-summary.md가 그대로 밝혔습니다. |
| `.venv\Scripts\python.exe -m ruff check tools tests` | All checks passed | 통과 |
| `.venv\Scripts\python.exe -m ruff format --check tools tests` | 9 files already formatted | 통과 |

### Verified without findings

- 알림 라우팅: 기본 수신처 `"null"`, `incident="true"` 하위 경로만 `alert-receiver` 웹훅으로 가고 `group_wait: 5s`입니다. 플랫폼 규칙(`PlatformPodNotReady`, `PodMemoryTotalHigh`)에는 `incident` 라벨이 없고, 시험 규칙 `AlertPathTest`만 `incident: "true"`입니다. 라우팅 테스트는 어긴 입력 3종을 실제로 거부합니다(항상 통과하는 테스트가 아님).
- 보관과 설정: Prometheus 3일, Loki 24시간, PostgreSQL `timezone=UTC`와 `vector` 확장입니다. ArgoCD `platform`은 `selfHeal`과 `prune`이 켜져 있고 `target-app`은 `automated`가 없습니다. 모든 Service가 ClusterIP입니다.
- 메모리: 상한이 자원 배분 표(PostgreSQL 400Mi, Prometheus 500Mi, Alertmanager와 kube-state-metrics 64Mi, Loki와 promtail 352Mi, ArgoCD 400Mi)와 맞습니다. 전체 Pod에 requests와 limits가 있습니다.
- Secret 처리: `postgres-admin`은 `postgres` StatefulSet만 참조합니다. 저장소 파일에서 `AKIA`, `xox*`, `ghp_`, 12자리 계정 번호, ARN, `win11`, `C:\Users` 패턴은 CI 정규식 자체 외에 나오지 않았습니다. `secrets.env.example`의 값은 모두 비어 있습니다.
- 스크립트: 모두 `set -euo pipefail`이고 CR이 없습니다. `up`과 `secrets-apply`는 `/mnt/*` 경로를 거부하고 권한이 600이 아니면 거부합니다. `secrets-apply`는 값을 stdin의 base64로만 넘기고 키 이름만 출력합니다.
- traceability.json: OK 대상 7개가 모두 실제 파일이며 N/A 2개는 사유가 있습니다. code-summary.md는 실행하지 않은 항목(bash 테스트, 클러스터 확인 전부)과 계획과 다른 점을 숨기지 않았습니다. `fail_under = 80`은 낮춘 것이 아니라 추가한 것입니다.
- 클러스터와 WSL이 필요한 `up`, `restore-check`, `check-bedrock`의 실제 동작은 이 환경에서 실행하지 못했습니다. 정적 읽기로는 오류를 찾지 못했습니다.

### Summary

Critical은 없고 Major 2건(ServiceAccount를 생략하면 Secret 참조 점검이 우회됨, 생성물이 `.gitignore`에 없음)이며, 설계값(알림 라우팅, 보관 기간, ArgoCD 동기화 정책, 메모리, ClusterIP, 관리자 Secret 분리)은 구현과 일치합니다. READY 조건(Critical 0건, Major 2건 이하)을 충족하지만 두 Major는 병합 전에 고치기를 권합니다.
