# U0 로컬 환경

U0는 서비스 코드가 없는 환경 준비 Unit입니다. Windows의 WSL2 위에 kind 단일 노드 클러스터를 만들고, 그 안에 PostgreSQL(pgvector), Prometheus, Alertmanager, kube-state-metrics, Loki, ArgoCD, Chaos Mesh, 감시 대상 앱 자리를 올립니다.

## 구성

| 구성 | 위치 | 비고 |
|------|------|------|
| 도구 버전 | `config/versions.yaml` | 버전의 유일한 기준. 온라인 확인 없이 정했으므로 U0 확인에서 검증 |
| kind 설정 | `kind/kind-config.yaml` | 단일 노드, 호스트 폴더 마운트 없음 |
| 플랫폼 매니페스트 | `deploy/platform/` | ArgoCD가 자동 동기화(self-heal, prune) |
| ArgoCD Application | `deploy/argocd/` | 최상위 Application과 플랫폼, Chaos Mesh, 감시 대상 앱. `default-project.yaml`은 default AppProject(core-install에는 자동 생성이 없어 `up`이 최상위 Application 앞에 적용. 허용 저장소는 이 저장소와 Chaos Mesh 차트 저장소, 대상은 이 클러스터) |
| 감시 대상 앱 자리 | `deploy/target-app/` | 자동 동기화 끔. 사람이 처음 한 번 동기화 |
| 비밀 값 표 | `config/secret-map.yaml` | `security-design.md` 표와 같은 내용 |
| 스크립트 | `scripts/` | WSL bash 스크립트와 Windows용 `measure-memory.ps1` |
| 설정 검증 | `tools/aiops_env/`, `tests/u0/` | pytest가 버전, Secret 참조, 알림 라우팅을 검사 |

모든 Service는 ClusterIP입니다. Prometheus 화면은 `kubectl port-forward`로 엽니다.

## 처음 준비

1. Windows 사용자 폴더의 `.wslconfig`에 `memory=8GB`를 넣고 `wsl --shutdown`으로 재시작합니다. `up`이 이 값을 확인합니다.
2. WSL에 `kind`, `kubectl`, `docker`, `aws`(Bedrock 확인용)를 설치합니다.
   `argocd` CLI(v2.13.2, `config/versions.yaml`의 ArgoCD와 같은 버전)는 `argoproj/argo-cd` 공식 릴리스에서 sudo 없이 `~/.local/bin`에 설치합니다. 대상 앱 첫 동기화(`argocd app sync target-app --core`)에 필요합니다. `~/.local/bin`이 PATH에 있어야 합니다.

   ```bash
   mkdir -p ~/.local/bin /tmp/argocd-dl && cd /tmp/argocd-dl
   curl -fsSL -O https://github.com/argoproj/argo-cd/releases/download/v2.13.2/argocd-linux-amd64
   curl -fsSL -O https://github.com/argoproj/argo-cd/releases/download/v2.13.2/cli_checksums.txt
   sha256sum -c --ignore-missing cli_checksums.txt   # argocd-linux-amd64: OK 여야 합니다
   install -m 0755 argocd-linux-amd64 ~/.local/bin/argocd && cd ~ && rm -rf /tmp/argocd-dl
   argocd version --client                            # argocd: v2.13.2+dc43124
   ```

   2026-12-18 확인: sha256 `5a10d1eb...7359ef67` 일치, `argocd: v2.13.2+dc43124`.
3. `secrets.env.example`을 WSL 홈의 `~/.aiops/secrets.env`로 복사하고 `chmod 600` 한 뒤 값을 채웁니다. 이 파일은 저장소에 두지 않습니다(`/mnt/c` 아래이면 거부됩니다).
4. `deploy/argocd/`의 `repoURL`은 `https://github.com/jihyun2256/aiops-incident-agent.git`입니다. ArgoCD는 이 저장소의 `main`을 보므로 변경은 `main`에 병합해야 반영됩니다. 저장소는 공개이므로 접근 정보는 필요 없습니다. `up`은 `deploy/argocd`에 `example-owner`가 남아 있으면 실행을 거부합니다.

## Python 가상 환경(설정 검증 도구와 테스트)

Windows의 `python` 명령이 Microsoft Store 별칭을 가리킬 수 있으므로 `py` 런처로 프로젝트 가상 환경을 만들고, 설치와 실행은 가상 환경의 인터프리터로 합니다. `.venv/`는 `.gitignore`에 포함되어 저장소에 올라가지 않습니다.

| 할 일 | 명령(프로젝트 루트, Windows PowerShell) |
|-------|------------------------------------------|
| 가상 환경 만들기 (한 번) | `py -m venv .venv` |
| 설치 | `.venv\Scripts\python.exe -m pip install -e ".[dev]"` |
| U0 테스트 | `.venv\Scripts\python.exe -m pytest tests/u0 -q` |
| 커버리지와 함께 | `.venv\Scripts\python.exe -m pytest tests/u0 -q --cov=tools/aiops_env --cov-report=term-missing` |
| 린트 | `.venv\Scripts\python.exe -m ruff check tools tests` |
| 포맷 검사 | `.venv\Scripts\python.exe -m ruff format --check tools tests` |

WSL에서 이 도구를 실행하려면 WSL 안에서 따로 가상 환경(예: `python3 -m venv .venv-wsl`)을 만들어 씁니다. Windows용 `.venv`와 섞지 않습니다. `scripts/check-secret-refs`는 WSL의 `python3`로 `tools/aiops_env`를 실행합니다. GitHub Actions의 CI는 리눅스 러너에서 `python -m ...`로 실행합니다.

## 사용법

| 명령 | 하는 일 |
|------|---------|
| `scripts/up` | 전제 확인, kind 클러스터, 네임스페이스와 ServiceAccount, Secret, ArgoCD, 플랫폼 Application 적용, 모든 Pod가 정상이 될 때까지 대기. 끝에 대상 앱 첫 동기화 안내 출력 |
| `scripts/down` | 클러스터 삭제(클러스터 이름을 입력해 확인). `~/.aiops/secrets.env`와 `~/.aiops/backups/`는 지우지 않음 |
| `scripts/secrets-apply [--file <경로>]` | 환경 변수 또는 `~/.aiops/secrets.env`에서 값을 읽어 Secret 생성. 값은 출력하지 않음 |
| `scripts/backup-db <label>` | PostgreSQL pg_dump를 `~/.aiops/backups/<시각>-<label>.sql`로 저장(최근 20개 보관, `AIOPS_BACKUP_KEEP`로 변경) |
| `scripts/restore-check` | 시드 데이터로 백업과 복원을 한 번 확인하고 임시 데이터베이스를 지움 |
| `scripts/check-bedrock` | Bedrock us-east-1에서 기본 모델(Claude Haiku 4.5 추론 프로필)을 `InvokeModel`로 한 번 호출, 20초 이내 응답 확인(응답 본문은 출력하지 않음) |
| `scripts/check-secret-refs` | 서비스 Pod의 Secret 참조 점검 |
| `scripts/measure-memory.ps1` | Windows PowerShell에서 VmmemWSL 메모리를 5초 간격으로 기록하고 요약 |

### 백업 실행 규칙

평가 회차 시작 직전과 종료 직후에 사람이 WSL에서 `scripts/backup-db <label>`을 실행합니다. 서비스 Pod 안에서는 부르지 않습니다. 평가 기간에는 클러스터를 지우지 않는 것을 원칙으로 하며, `down` 전에는 백업을 먼저 실행합니다.

### 알림 경로 점검

알림 경로 점검용 규칙(`AlertPathTest`)은 `aiops` 네임스페이스에 ConfigMap `alert-path-test-switch`를 만들면 켜지고 지우면 꺼집니다. 도착 시각은 `kubectl -n aiops logs deploy/alert-receiver`에서 읽습니다.

### 로그 조회

Grafana는 없습니다. Loki HTTP API(`/loki/api/v1/query_range`) 또는 logcli로 조회합니다.

## Bedrock 모델과 IAM 정책 범위

기본 모델은 Claude Haiku 4.5이며 ID는 `us.anthropic.claude-haiku-4-5-20251001-v1:0`입니다. 이 값은 `config/versions.yaml`의 `bedrock-model`과 `scripts/check-bedrock`의 기본값이 같으며 pytest가 둘이 같은지 검사합니다. `check-bedrock`은 `aws bedrock-runtime invoke-model`(InvokeModel)로 Anthropic Messages 형식의 본문(`anthropic_version: bedrock-2023-05-31`)을 보냅니다. Converse는 쓰지 않습니다.

이 ID는 `us.` 접두어가 붙은 교차 리전 추론 프로필입니다. 호출은 us-east-1에서 시작하고 Bedrock이 us-east-1, us-east-2, us-west-2 중 한 곳으로 보냅니다. 그래서 IAM 정책은 추론 프로필과 세 리전의 기반 모델을 모두 허용해야 합니다. 하나라도 빠지면 호출이 라우팅된 리전에 따라 간헐적으로 AccessDenied가 됩니다.

| 항목 | 값 |
|------|-----|
| 허용 동작 | `bedrock:InvokeModel` (스트리밍을 쓰면 `bedrock:InvokeModelWithResponseStream` 추가). 그 밖의 Bedrock 동작은 허용하지 않음 |
| 추론 프로필 ARN | `arn:aws:bedrock:us-east-1:<계정 ID>:inference-profile/us.anthropic.claude-haiku-4-5-20251001-v1:0` |
| 기반 모델 ARN (us-east-1) | `arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0` |
| 기반 모델 ARN (us-east-2) | `arn:aws:bedrock:us-east-2::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0` |
| 기반 모델 ARN (us-west-2) | `arn:aws:bedrock:us-west-2::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0` |

`<계정 ID>`는 자리 표시입니다. 저장소는 공개이므로 실제 계정 번호를 이 문서나 정책 파일에 적지 않고, 정책은 계정에서 따로 만듭니다.

## 알려진 한계

### PC 재시작 후에는 Docker Desktop을 먼저 실행

PC를 재시작한 뒤에는 Docker Desktop을 먼저 실행하고 Engine running 표시를 확인한 다음 `scripts/up`을 실행합니다. Docker Desktop이 꺼진 상태에서는 `scripts/down`이 "클러스터 없음"으로 끝나고 `scripts/up`이 실패합니다.

### 로컬에서는 NetworkPolicy가 강제되지 않음

kind의 기본 네트워크는 NetworkPolicy를 강제하지 않습니다. EKS에서는 강제합니다. 로컬에서는 다음으로 보완합니다. 실행 서비스의 공유 토큰(NFR2.2), 서비스별 계정과 Secret 분리(NFR7.6, NFR2.3), 실행 서비스의 Decision 재확인(계약 C3). 실행 서비스는 ClusterIP로만 노출하며 NodePort, LoadBalancer, Ingress를 만들지 않습니다.

### Secret 마운트는 Pod 명세가 정하며 ServiceAccount의 RBAC가 아님

쿠버네티스에서 Pod가 Secret을 환경 변수나 볼륨으로 마운트하는 것은 Pod를 만드는 사람의 권한이며 ServiceAccount의 Role과 무관합니다. 그래서 Secret 분리를 만드는 것은 각 Pod 명세의 Secret 참조이고, Role은 이를 대신하지 못합니다. 같은 네임스페이스에 Pod를 만들 수 있는 주체는 다른 Secret도 마운트할 수 있습니다. 이 환경에서 Pod를 만드는 주체는 ArgoCD(저장소 `main`)와 사람입니다. ArgoCD 권한과 `main`에 병합되는 변경이 이 통제의 신뢰 기반이며, 저장소 변경은 PR 검토와 `check-secret-refs` 점검을 거칩니다. 1인 로컬 환경에서 이 위험을 받아들입니다. 서비스 Pod는 `automountServiceAccountToken: false`를 쓰고, `postgres-admin`은 PostgreSQL Pod만 참조합니다.

### 알림 웹훅은 인증이 없음

Alertmanager가 수신 Pod(U1 이후에는 에이전트)로 보내는 웹훅(계약 C6)에는 호출자 인증이 없습니다. 클러스터 안 ClusterIP로만 열려 있고, 인증 여부는 U1과 U3 설계에서 정합니다.

## 비밀 값 규칙

저장소에는 값이 빠진 `secrets.env.example`과 스크립트만 둡니다. 저장소와 이미지는 공개이므로 비밀 값, 토큰, 계정 번호를 어떤 파일에도 넣지 않습니다. `.gitignore`는 `secrets.env`와 `*.env`를 제외합니다(`secrets.env.example`은 이 규칙에 걸리지 않아 추적됩니다).

## 메모리 예산

자원 배분 표(`infrastructure-specification.md`)의 합계 약 4.85GB를 기준으로 모든 Pod에 메모리 요청과 상한을 둡니다. ArgoCD는 `up`이 설치 뒤 `kubectl set resources`로 요청과 상한(컨트롤러 256Mi/512Mi, repo-server 64Mi/128Mi, redis 16Mi/32Mi, applicationset 24Mi/48Mi, 상한 합계 720Mi)을 설정하고, Chaos Mesh는 Application의 Helm 값으로 설정합니다. 컨트롤러는 192Mi 상한에서 시작 직후 OOMKilled로 재시작을 반복해 512Mi로 올렸으며, 이에 따라 ArgoCD 행이 0.4GB에서 0.7GB가 되어 합계는 약 4.85GB입니다. 통과 기준은 VmmemWSL 5GB 이하이며 실측으로 확정합니다.
