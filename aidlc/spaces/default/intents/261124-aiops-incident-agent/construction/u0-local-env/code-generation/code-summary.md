# Code Summary: U0 로컬 환경과 위험 확인

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/code-generation/code-generation-plan.md` (승인된 계획 22단계)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/code-generation/unit-test-instructions.md` (테스트 실행 방법)
- 개발 에이전트의 작업 결과와 이 대화에서 직접 실행한 pytest와 Ruff 결과

## 만든 파일

| 영역 | 경로 | 내용 |
|------|------|------|
| 설정 | `config/versions.yaml`, `config/secret-map.yaml`, `kind/kind-config.yaml`, `pyproject.toml`, `.gitattributes`, `secrets.env.example` | 도구 버전 한 곳, Secret 이름과 읽는 서비스 표, 단일 노드 kind 설정, 파이썬 도구 설정, LF 고정, 값 없는 비밀 값 템플릿 |
| 스크립트 (WSL bash) | `scripts/up`, `down`, `secrets-apply`, `backup-db`, `restore-check`, `check-bedrock`, `check-secret-refs` | 환경 생성과 삭제, 비밀 값 주입, 백업과 복원 확인, Bedrock 호출 확인, Secret 참조 점검 |
| 스크립트 (Windows) | `scripts/measure-memory.ps1` | VmmemWSL 메모리와 디스크 기록 |
| ArgoCD | `deploy/argocd/root-app.yaml`, `apps/platform.yaml`, `apps/chaos-mesh.yaml`, `apps/target-app.yaml` | App-of-Apps. 플랫폼은 자동 동기화, 감시 대상 앱은 자동 동기화 끔 |
| 플랫폼 매니페스트 | `deploy/platform/` 아래 postgres, prometheus, alertmanager, alert-receiver, kube-state-metrics, loki, service-accounts | PostgreSQL(pgvector, UTC), 3일 보관 Prometheus, `null` 기본 수신처와 `incident="true"` 라우팅, 알림 수신 Pod, Loki 1일 보관 |
| 대상 앱 | `deploy/target-app/README.md` | 대상 앱 Application 자리와 설명 |
| 검증 도구 | `tools/aiops_env/versions.py`, `secret_refs.py`, `routing.py` | 버전 일치, Secret 참조, 알림 라우팅 검사 |
| CI | `.github/workflows/ci.yml` | PR에서 Ruff, pytest, 비밀 값 패턴 검사 |
| 테스트 | `tests/u0/test_*.py` 5개와 `tests/u0/data/` | 계획의 테스트 10개 |
| 문서 | `docs/u0-environment.md`, `docs/u0-verification.md` | 사용법, 알려진 한계, 사람이 실행하는 확인 절차 |

`tools/aiops_env.egg-info/`는 `pip install -e`가 만든 생성 폴더이며 소스가 아닙니다.

## 주요 구현 결정

- 설정과 매니페스트는 설계 문서를 옮기며 새 결정을 하지 않았습니다. ArgoCD 자체와 Chaos Mesh의 메모리 값은 ArgoCD core-install과 Helm 값으로 정하는 방식을 썼습니다(아래 계획과 다른 점).
- 서비스 DB 계정 Secret은 템플릿 자리만 만들고 값과 권한은 U1이 채웁니다. 공유 토큰 확인은 U1입니다.
- `scripts/check-bedrock`의 기본 모델 ID는 가정이며 `AIOPS_BEDROCK_MODEL_ID`로 바꿀 수 있습니다.
- `pyproject.toml`에 커버리지 하한 `fail_under = 80`을 넣어 하한을 강제합니다(낮춘 것이 아님).

## 테스트와 커버리지

가상 환경(`py -m venv .venv`)에서 실행했습니다.

| 명령 | 결과 |
|------|------|
| `.venv\Scripts\python.exe -m pytest tests/u0 -q --cov=tools/aiops_env` | 9개 통과, 1개 건너뜀. 커버리지 91.35% (routing 92%, secret_refs 89%, versions 93%) |
| `.venv\Scripts\python.exe -m ruff check tools tests` | 통과 (처음에 import 정렬 한 건이 있어 `tests/u0/test_routing.py`를 고침) |
| `.venv\Scripts\python.exe -m ruff format --check tools tests` | 통과 (포맷터가 `routing.py`, `secret_refs.py`를 정리) |

실행하지 않은 것:

- `tests/u0/test_scripts.py`의 `secrets-apply`의 `/mnt/c` 경로 거부 확인 1개는 Windows PowerShell 환경에서 bash를 실행할 수 없어 건너뛰었습니다. WSL에서 실행해 확인해야 합니다.
- 실제 클러스터를 올려 확인하는 항목(메모리 실측, 환경 재생성, 백업과 복원, Bedrock 호출, 알림 지연 5회, `kubectl auth can-i`, push protection, 브랜치 보호와 첫 PR의 CI 통과)은 자동 테스트가 아니라 사람이 `docs/u0-verification.md`로 실행합니다.
- 하드 제약 시나리오 테스트는 이 Unit에 대상 코드가 없어 없습니다.

## 계획과 다른 점

1. 기존 `.gitignore`는 고치지 않았습니다. `*.env`와 `secrets.env`가 이미 있고 `.venv/`도 있습니다. 다만 `tools/aiops_env.egg-info/`를 제외하는 규칙이 없어 열린 항목으로 둡니다.
2. ArgoCD는 저장소 매니페스트가 아니라 `scripts/up`이 `config/versions.yaml`의 버전으로 core-install을 설치하고, 메모리 요청과 상한은 설치 뒤 `kubectl set resources`로 정합니다. 그래서 `test_repo_manifests.py`는 ArgoCD와 Chaos Mesh Pod의 메모리 값을 검사하지 않습니다.
3. 매니페스트의 `repoURL`은 `https://github.com/example-owner/aiops.git` 자리 표시자이며, 남아 있으면 `scripts/up`이 거부합니다. 바꾸는 일은 확인 절차에 있습니다.
4. 알림 수신 Pod 이미지(`python:3.12-alpine`)를 버전 표에 추가했습니다(메모리 상한 32Mi).
5. Python 실행은 가상 환경 기준으로 정했습니다(사람의 요청). `python` 명령이 Windows Store 별칭을 가리켜 쓰지 않습니다.

## 확인할 위험

- `scripts/measure-memory.ps1`이 BOM 없는 UTF-8이라 Windows PowerShell 5.1에서 한글 메시지가 깨질 수 있습니다. UTF-8 BOM으로 다시 저장하거나 PowerShell 7에서 실행해야 합니다.
- `config/versions.yaml`의 버전은 온라인 확인 없이 정했습니다. `docs/u0-verification.md` 0번에서 확인합니다.
- 공개 저장소이므로 `tools/aiops_env.egg-info/`와 같은 생성물이 올라가지 않게 `.gitignore`에 규칙을 더할지 사람이 정해야 합니다.
