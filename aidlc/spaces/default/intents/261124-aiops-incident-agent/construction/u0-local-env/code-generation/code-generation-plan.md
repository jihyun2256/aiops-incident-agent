# Code Generation Plan: U0 로컬 환경과 위험 확인

## Summary

- Builds: kind 로컬 환경(PostgreSQL, 관측 도구, ArgoCD, Chaos Mesh, 대상 앱 자리)을 만들고 지우는 스크립트, 도구 버전 설정, 배포 매니페스트, CI 워크플로, 설정 검증용 파이썬 도구와 테스트
- Touches: `scripts/`, `config/`, `deploy/`, `kind/`, `tools/aiops_env/`, `tests/u0/`, `.github/workflows/`, `pyproject.toml`, `.gitattributes`, `secrets.env.example`, `docs/`, 그리고 기존 `.gitignore`(비밀 값 파일 제외 규칙 한 줄 추가)
- Tests: 설정과 매니페스트 검증 pytest 약 10개(단위 8, 매니페스트와 스크립트 경계 통합 2). 실제 클러스터 확인(메모리 실측, 재생성, 백업 복원, Bedrock 호출, 알림 지연)은 사람이 실행하는 확인 절차로 `docs/u0-verification.md`에 기록

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-design/security-design.md` (비밀 값, 권한, 환경 운영 설계). 번호는 `NFR<n>.<m>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/infrastructure-specification.md` (배치, 자원 배분, ArgoCD, 서비스)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/cicd-pipeline.md` (CI, 태그 갱신)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/monitoring-design.md` (알림 라우팅, 지표)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (U0 정의)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (계약 C6 웹훅, C3 실행 서비스 접근)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR)
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위와 원칙

- 이 Unit은 서비스 코드가 없는 환경 준비 Unit입니다. 만드는 것은 환경을 올리고 확인하는 스크립트와 설정, 그리고 그 설정이 약속을 지키는지 검사하는 작은 파이썬 도구입니다. 구현은 설계 문서(NFR Design, Infrastructure Design)를 그대로 옮기며 새 결정을 하지 않습니다.
- 이 단계는 클러스터를 만들거나 배포하지 않고 AWS에 아무것도 만들지 않습니다. 실제 클러스터 확인은 사람이 실행하는 절차입니다(아래 Step 17).
- 테스트 순서(Testing Contract, 팀 방식): 하드 제약 세 가지(무승인 실행, 범위 밖 실행, 승인과 실행 불일치)의 시나리오는 구현 전에 먼저 쓰는 대상이지만, U0에는 이를 구현하는 코드가 없어 해당 시나리오가 없습니다(U1과 U3의 몫). 나머지 계층은 구현 뒤에 테스트를 씁니다(test-after). 그래서 이 계획은 구현을 만든 뒤 그 계층의 테스트를 씁니다.
- 기존 `.gitignore`와 `AGENTS.md`는 사람의 파일입니다. `AGENTS.md`는 건드리지 않습니다. `.gitignore`는 비밀 값 파일(NFR7.1)을 막으려면 규칙 한 줄이 필요해 Step 2에서 추가하며, 이 변경을 여기 적습니다.
- 데이터 모델 요소: 이 계획은 테이블, 컬럼을 만들지 않습니다. 만드는 데이터베이스 요소는 PostgreSQL 확장 `vector`(pgvector) 활성화 하나이며 NFR의 유사 사례 검색 요구(unit-of-work.md U0 경계의 pgvector)가 요구합니다(Step 8).

## 구현 단계

### 프로젝트 구조와 설정 뼈대

- [x] **Step 1** 디렉터리 뼈대: `scripts/`, `config/`, `deploy/`(하위 `platform/`, `target-app/`, `argocd/`), `kind/`, `tools/aiops_env/`, `tests/u0/`, `docs/`, `.github/workflows/`. (NFR11.1)
- [x] **Step 2** `.gitattributes`: `*.sh text eol=lf`와 확장자 없는 스크립트(`scripts/*`)의 줄바꿈을 LF로 고정. 기존 `.gitignore`에 `secrets.env`와 `*.env` 제외 규칙 추가(필요한 변경, `secrets.env.example`은 제외하지 않음). (NFR7.1, NFR7.2, Q4)
- [x] **Step 3** `config/versions.yaml`: kind, Kubernetes, PostgreSQL(pgvector 이미지), ArgoCD, Chaos Mesh, Prometheus, Alertmanager, kube-state-metrics, Loki, 로그 수집기의 버전을 한 곳에 고정. 실제 버전 값은 구현 때 각 도구의 현재 안정 버전으로 정하고 이 파일이 기준이다. (NFR11.1) [assumption]
- [x] **Step 4** `pyproject.toml`: Python 도구 설정. Ruff(린트와 포맷), pytest, pytest-cov, PyYAML 개발 의존. 패키지 이름 `aiops_env`. (NFR9.1)

### 테스트 실행 준비

- [x] **Step 5** 테스트 실행기 준비: `pytest` 설정(`tests/u0` 경로, 커버리지 대상 `tools/aiops_env`)과 이 Unit만 실행하는 명령을 확정해 `unit-test-instructions.md`에 기록. 명령: `python -m pytest tests/u0 -q`. (Testing Contract: 실행기 준비가 첫 테스트보다 앞)

### 설정 검증 도구 (파이썬)

- [x] **Step 6** `tools/aiops_env/versions.py`: `config/versions.yaml`을 읽고 검증(필수 도구가 모두 있고 버전이 비어 있지 않음)하며, `deploy/` 매니페스트의 이미지와 차트 버전이 `versions.yaml`과 같은지 비교하는 함수. (NFR11.1, NFR9.1)
- [x] **Step 7** `tools/aiops_env/secret_refs.py`: `deploy/`의 서비스 Pod 명세(Deployment, StatefulSet, Pod, CronJob, Job)를 읽어 (1) 서비스 Pod(에이전트, 실행 서비스, 평가 도구)가 `postgres-admin` Secret을 참조하지 않고 (2) 각 서비스가 `security-design.md` 비밀 값 표에 없는 Secret을 참조하지 않는지 검사하는 함수와 명령줄 진입점(`scripts/check-secret-refs`가 호출). 이 목록은 `config/secret-map.yaml`에서 읽는다. (NFR7.6)
- [x] **Step 8** `tools/aiops_env/routing.py`: `deploy/platform/alertmanager`의 라우팅 설정을 읽어 (1) 기본 수신처가 `null`이고 (2) `incident="true"` 라벨 알림만 에이전트 웹훅(수신 Pod)으로 가며 (3) 플랫폼 알림 규칙에 `incident` 라벨이 없는지 검사하는 함수. (NFR1.1, 알림 라우팅 설계)

### 환경 스크립트 (WSL bash)

- [x] **Step 9** `kind/kind-config.yaml`: 단일 노드 kind 클러스터 설정(Kubernetes 버전은 `versions.yaml`에서 주입). 호스트 폴더 마운트는 넣지 않는다. (NFR8.1, NFR11.1)
- [x] **Step 10** `scripts/up`: 전제 확인(`.wslconfig` 메모리 상한, 도구 설치, `~/.aiops/secrets.env` 존재와 권한), kind 클러스터 생성, 네임스페이스(`aiops`, `argocd`)와 ServiceAccount 생성, `secrets-apply` 실행, ArgoCD 설치, 플랫폼 Application(app-of-apps) 적용, 모든 Pod가 정상이 될 때까지 대기, 마지막에 감시 대상 앱 첫 동기화 안내 출력. (NFR11.1, NFR6.1, 재생성 설계)
- [x] **Step 11** `scripts/down`: 클러스터 삭제. `~/.aiops/secrets.env`와 백업 폴더는 지우지 않는다. 평가 기간 삭제 방지를 위해 실행 전에 확인을 요구한다. (NFR8.1, NFR11.1)
- [x] **Step 12** `scripts/secrets-apply`: `~/.aiops/secrets.env`(또는 환경 변수)에서 값을 읽어 `security-design.md` 표의 이름으로 Kubernetes Secret을 만든다. 값은 표준 입력으로만 넘기고 출력하지 않으며, 파일이 `/mnt/c` 아래이거나 권한이 `600`이 아니면 거부한다. 서비스 DB 계정 Secret은 템플릿 자리만 만든다(값은 U1). (NFR7.1, NFR7.4, NFR7.6)
- [x] **Step 13** `scripts/backup-db`: 호스트에서 사람의 kubeconfig로 PostgreSQL Pod에 접속해 pg_dump를 실행하고 `~/.aiops/backups/<시각>-<label>.sql`로 저장. `scripts/restore-check`: 시드 데이터(테이블 하나와 벡터 컬럼이 있는 임시 테이블)를 만들고 덤프, 복원, 목록과 행 수와 pgvector 거리 질의를 비교한 뒤 임시 데이터베이스를 지운다. (NFR8.1)
- [x] **Step 14** `scripts/check-bedrock`: Bedrock us-east-1의 Claude 모델을 한 번 호출해 20초 안에 응답하는지 확인하고 모델 ID, 소요 시간, 성공 여부를 출력(응답 본문은 출력하지 않음). 자격 증명은 `bedrock` Secret이나 환경 변수에서 읽는다. (NFR1.2, NFR7.7)
- [x] **Step 15** `scripts/measure-memory.ps1`(Windows PowerShell): `Get-Process vmmemWSL`의 작업 집합 크기를 5초 간격으로 파일에 기록하고 최대값과 Windows 전체 메모리 여유, WSL2 디스크 사용량, 호스트 남은 디스크를 요약. (NFR6.1, NFR6.2, NFR6.4)

### 배포 매니페스트

- [x] **Step 16** `deploy/` 매니페스트 묶음. 각 항목은 `versions.yaml`의 버전을 쓴다.
  - `deploy/argocd/`: App-of-Apps 최상위 Application, 플랫폼 Application(자동 동기화, self-heal, prune), 감시 대상 앱 Application(자동 동기화 끔). 저장소가 공개라 접근 정보는 만들지 않는다. (Q3)
  - `deploy/platform/postgres/`: StatefulSet 한 개, PVC, `postgres-admin` Secret 참조(이 Pod만), `timezone=UTC`, 경량 설정, 메모리 요청과 상한, `CREATE EXTENSION vector` 초기화. (NFR2.1, NFR8.2, 자원 배분)
  - `deploy/platform/prometheus/`: 3일 보관, cAdvisor와 kube-state-metrics 수집, 플랫폼 알림 규칙(Pod 5분 Ready 아님, Pod 메모리 합계 4.5GB 초과), 테스트용 알림 규칙. 플랫폼 규칙에는 `incident` 라벨을 붙이지 않는다. (NFR6.x, NFR1.1)
  - `deploy/platform/alertmanager/`: `group_wait` 5초, 기본 수신처 `null`, `incident="true"` 라벨만 수신 Pod 웹훅으로. (NFR1.1)
  - `deploy/platform/kube-state-metrics/`, `deploy/platform/loki/`(1일 보관, 로그 수집기 포함), `deploy/platform/chaos-mesh/`(컨트롤러와 데몬만).
  - `deploy/platform/alert-receiver/`: 웹훅을 받아 도착 시각을 기록하는 임시 수신 Pod. (NFR1.1 측정용)
  - `deploy/target-app/`: 감시 대상 앱 Application 자리와 설명(실제 앱 매니페스트는 대상 앱 선택 결과에 따라 U0 확인 때 채움). (대상 앱 전환 판단) [assumption]
  - 모든 Pod에 메모리 요청과 상한. 서비스 Pod 자리는 `automountServiceAccountToken: false`. (NFR7.6, NFR6.1)

### CI와 테스트

- [x] **Step 17** `.github/workflows/ci.yml`: PR에서 Ruff와 pytest를 실행(권한 `contents: read`), 비밀 값 패턴 검사 한 단계, `deploy/**` 변경은 이미지 빌드 워크플로를 다시 실행하지 않도록 경로 제외 규칙. 병합 후 이미지 빌드와 태그 갱신 작업의 틀(서비스가 생기는 U1이 채움)은 비어 있는 작업으로 두고 `concurrency: deploy-tags`와 최소 권한을 미리 정의. 브랜치 보호와 태그 갱신 방식 확인은 사람이 하는 절차(`docs/u0-verification.md`). (NFR9.1, NFR7.2, 설계 CI)
- [x] **Step 18** 테스트 파일 (아래 "테스트" 표). 구현(Step 6~8) 뒤에 각 계층의 테스트를 쓴다.

### 문서와 확인 절차

- [x] **Step 19** `secrets.env.example`: 값이 빠진 템플릿(이름과 설명만). (NFR7.1)
- [x] **Step 20** `docs/u0-environment.md`: 환경 설명, 사용법(`up`, `down`, `secrets-apply`, `backup-db`, 평가 회차 전후 백업 실행 규칙), 알려진 한계(로컬 NetworkPolicy 미강제와 보완, Secret 마운트와 RBAC, 알림 웹훅 무인증)를 `security-design.md`와 같은 내용으로 적는다. (NFR7.5)
- [x] **Step 21** `docs/u0-verification.md`: 사람이 실행하는 확인 절차와 결과 기록표. 항목: 메모리 측정(유휴와 시나리오 (a) 주입 중, 5GB 이하), 디스크, 환경 재생성, 백업과 복원 확인, Bedrock 호출 확인, 알림 지연 5회, `kubectl auth can-i`, push protection 활성, 브랜치 보호와 태그 갱신 방식 결정, GHCR 공개 전환(U1 첫 게시 때), 첫 PR에서 CI 통과. (NFR6.x, NFR8.1, NFR11.1, NFR1.x, NFR7.2, NFR7.6, NFR9.1)
- [x] **Step 22** 이 단계의 기록: `code-summary.md`(만든 파일과 사용법), `traceability.json`, `source-manifest.json`(이 Unit이 만들거나 고친 모든 경로).

## 테스트

| 테스트 파일 | 계층 | 대상 | 개수 |
|-------------|------|------|------|
| `tests/u0/test_versions.py` | 단위 | `versions.py`: 필수 도구 누락과 빈 버전을 잡음, 정상 파일은 통과, 매니페스트 버전 불일치를 잡음 | 3 |
| `tests/u0/test_secret_refs.py` | 단위 | `secret_refs.py`: 서비스 Pod의 `postgres-admin` 참조를 잡음, 표에 없는 Secret 참조를 잡음, 정상 매니페스트는 통과 | 3 |
| `tests/u0/test_routing.py` | 단위 | `routing.py`: 기본 수신처가 `null`이 아니면 실패, `incident` 라벨 없는 알림이 웹훅으로 가면 실패, 정상 설정은 통과 | 2 |
| `tests/u0/test_repo_manifests.py` | 통합(경계) | 실제 `deploy/`와 `config/` 파일 전체에 위 세 검사를 실행, 이미지와 차트 버전이 `versions.yaml`과 같음 | 1 |
| `tests/u0/test_scripts.py` | 통합(경계) | `scripts/*`의 줄바꿈이 LF이고 `secrets-apply`가 `/mnt/c` 경로의 비밀 값 파일을 거부함(실제 클러스터 없이 인자 검사만) | 1 |

- 합계 약 10개(Standard 전략은 구성 요소 5~8개를 기준으로 하나 U0은 구성 요소가 없는 환경 Unit이라 검증 도구 세 모듈에 맞춰 줄였다). [assumption]
- 하드 제약 시나리오 테스트는 이 Unit에 대상 코드가 없어 없다.
- 커버리지: `tools/aiops_env`의 라인 커버리지 80% 이상을 목표로 하며, 하한 확인은 Build and Test가 전체 스위트에서 한다. 팀 규칙은 승인 확인과 조치 실행 모듈에만 하한을 두므로(전체 하한 없음) 이 값은 표시 목표이다. [assumption]

## 요구사항과 단계 추적

| 요구사항 | 단계 |
|----------|------|
| NFR1.1 알림 지연과 라벨 | Step 8, 16(Alertmanager, Prometheus 규칙, 수신 Pod), 21 |
| NFR1.2 Bedrock 호출 확인 | Step 14, 21 |
| NFR2.1, NFR2.3 계정과 접근 경계 | Step 12(템플릿 자리), 16(postgres), 20 |
| NFR2.2 공유 토큰 | Step 12(Secret 템플릿 자리). 토큰 확인은 U1 |
| NFR6.1~NFR6.5 메모리와 디스크 | Step 10, 15, 16(자원 요청과 상한), 21 |
| NFR7.1, NFR7.4 비밀 값 | Step 2, 12, 19 |
| NFR7.2 push protection | Step 17, 21 |
| NFR7.3 EKS 비밀 값 | 주입 지점을 `secrets-apply` 한 곳으로 모음(Step 12). 구현은 U6 |
| NFR7.5 ClusterIP와 한계 문서화 | Step 16, 20 |
| NFR7.6 Secret 참조 | Step 7, 16, 21 |
| NFR7.7 Bedrock 최소 권한 | Step 14, 20 |
| NFR8.1 백업과 복원 | Step 13, 16(저장소 전략), 21 |
| NFR8.2 UTC | Step 16(postgres) |
| NFR9.1 CI | Step 4, 17, 18 |
| NFR11.1 재생성과 버전 고정 | Step 3, 6, 9, 10, 11 |

## Assumptions & Open Questions

- 각 도구의 구체 버전은 Step 3에서 현재 안정 버전으로 정합니다. 이 때 호환 문제(Kubernetes 버전과 kind 이미지, Chaos Mesh 지원 버전)는 구현 중 확인합니다. [assumption]
- 대상 앱의 실제 매니페스트는 대상 앱 선택(기존 이커머스 MSA 또는 Online Boutique) 판단 뒤에 채우며, 이 계획은 Application 자리까지만 만듭니다. [assumption]
- CI의 비밀 값 패턴 검사 도구는 구현에서 정합니다. [assumption]
- 태그 갱신 방식(우회 또는 자동 병합 PR)은 구현 때 저장소에서 확인하며 그 결과로 "CI는 `GITHUB_TOKEN`만 쓴다"는 원칙이 바뀔 수 있습니다. [assumption]
- 실제 클러스터를 올려 측정하는 확인 절차(Step 21)는 사람의 PC에서 실행해야 하며 이 계획을 만드는 쪽이 실행하지 않습니다. [assumption]

## Testing Contract

```json
{
  "version": 1,
  "methodology": "custom",
  "source": "team",
  "ordering": "하드 제약 세 가지는 구현 전에 시나리오를 먼저 작성하고 그 통과를 병합 조건으로 하며, 나머지 계층은 구현한 뒤 테스트를 작성합니다.",
  "scope": "mvp",
  "test_strategy": "standard",
  "project_type": "greenfield",
  "applicable_notes": [
    {
      "layer": "org",
      "text": "We treat tests as a first-class deliverable in every Bolt. The specific\nmethodology (TDD, BDD, ATDD, or classic test-after) is affirmed at\npractices-discovery and recorded in `team.md` under this heading with explicit\n`Methodology` and `Ordering` fields; Code Generation resolves those fields\nindependently from coverage, tooling, and scope notes.\n\nWhen no posture has been affirmed, our default per scope is:\n- **Methodology**: test-after\n- **Ordering**: implement each applicable testable layer, then write and run\n  that layer's tests.\n- `mvp`, `enterprise`, `feature`, `infra` add an 80% line-coverage\n  floor and CI execution before merge.\n- `bugfix`, `security-patch` add a targeted regression for the specific\n  bug/vulnerability and require the existing suite to remain green.\n- `express` uses the Minimal strategy: requirement-driven unit tests (one per\n  requirement, with a happy-path floor per component); existing tests remain\n  green.\n- `poc`, `refactor`, `workshop`, `classic` add no extra new-test floor and require the\n  existing suite to remain green.\n\nThe active `Test Strategy` still applies in every scope and determines test\nvolume/types. Scope floors are additive; they never reduce or replace the\nselected strategy.\n\nBuild and Test verifies defined coverage floors and affirmed quality targets;\nthey may not be weakened to make a step pass.\n\nAffirm a stricter posture in `team.md` if the team commits to one."
    },
    {
      "layer": "team",
      "text": "- **Methodology**: custom\n- **Methodology evidence**: 하드 제약(무승인 실행 0건, 범위 밖 실행 0건, 승인 내용과 실행 내용 일치율 100%)은 시나리오를 먼저 작성하는 BDD로 검증하고, 나머지는 구현 후 테스트를 작성하는 test-after로 진행한다고 본인이 확정했습니다. 두 방식을 섞으므로 custom입니다. [Q3]\n- **Ordering**: 하드 제약 세 가지는 구현 전에 시나리오를 먼저 작성하고 그 통과를 병합 조건으로 하며, 나머지 계층은 구현한 뒤 테스트를 작성합니다.\n- 전체 코드에는 커버리지 하한을 두지 않습니다. [Q3, Q7]\n- 승인 확인과 조치 실행 모듈(승인자 권한 확인, 실행 직전 상태 재확인, 화이트리스트 검증, 실행)에만 라인 커버리지 80% 하한을 병합 조건으로 적용합니다. [Q7]\n- 전체 커버리지는 PR마다 측정해 표시하되 병합 조건은 아닙니다. [Q7]\n- LLM 호출은 테스트에서 대체(mock)할 수 있어야 하며, 구체 방식은 설계 단계에서 정합니다."
    }
  ],
  "obligations": {
    "strategy": "standard",
    "strategy_volume": [
      "Five to eight tests per component.",
      "Unit tests plus integration tests for key boundaries.",
      "Add E2E, performance, or security tests when requirements demand them."
    ],
    "scope_floor": [
      "Meet an 80% line-coverage floor.",
      "Run the selected tests in CI before merge."
    ],
    "combination_rule": "Apply every selected-strategy obligation and every scope-floor obligation; neither replaces the other, and a targeted scope regression may add the narrowest necessary test type beyond the strategy default."
  },
  "plan_profile": {
    "methodology": "custom",
    "runner_step": "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
    "runner_ready_before_first_test": true,
    "testable_layers": [
      "Data model / database behavior",
      "Repository / data access",
      "Business logic",
      "API / endpoint",
      "Frontend behavior"
    ],
    "steps": [
      "Project structure and production configuration skeleton.",
      "Bootstrap the minimal test runner/configuration and record the exact unit-scoped command.",
      "Custom ordering - 하드 제약 세 가지는 구현 전에 시나리오를 먼저 작성하고 그 통과를 병합 조건으로 하며, 나머지 계층은 구현한 뒤 테스트를 작성합니다.",
      "Implementation and tests - preserve that exact ordering; do not convert it to layer-local TDD.",
      "Environment/build configuration.",
      "Documentation and traceability."
    ]
  },
  "input_sha256": "sha256:750734844b8ebcab59d2e1a68c03c9a10d215bd2133b2dbfb0d4792b460378b2",
  "contract_sha256": "sha256:2a49d8049bbb989d8e27cc88d76263082a25fa8f5a3bab349df540413ca39bdd"
}
```
