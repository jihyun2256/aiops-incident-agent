# Infrastructure Specification: U0 로컬 환경과 위험 확인

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-design/security-design.md` (비밀 값, 권한, 환경 운영 설계). 번호는 `NFR<n>.<m>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md` (기술 선택, NFR6.x, NFR8.x, NFR11.x)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md` (구성 요소와 외부 의존)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (계약 C2, C3, C5, C6)
- `infrastructure-design-questions.md` Q1~Q3 [Q1] [Q2] [Q3]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

U0은 서비스 코드가 없는 환경 준비 Unit이라 로컬 kind 환경의 배치와 자원만 정합니다. 이전 단계에서 정한 것은 반복하지 않고 참조합니다. EKS용 Terraform 인프라는 U6의 몫입니다.

## Deployment

| Facet | Choice | Rationale |
|-------|--------|-----------|
| 컴퓨트 모델 | 컨테이너. Windows Docker Desktop(WSL2) 위의 kind 단일 노드 | 팀 방식과 제약(개인 Windows, 로컬 우선) |
| 네트워킹 | 모든 서비스를 ClusterIP로만 노출. Ingress, NodePort, LoadBalancer 없음. 사람이 보는 화면(Prometheus)은 `kubectl port-forward`로 연다 | NFR7.5, 계약 C3 |
| 네트워크 정책 | kind 기본 네트워크 사용. NetworkPolicy는 로컬에서 강제되지 않으며 EKS에서 강제 | NFR7.5, 알려진 한계 |
| 스토리지 | kind 기본 StorageClass의 PVC를 PostgreSQL, Prometheus, Loki에 사용. 호스트 폴더 마운트는 쓰지 않음. 클러스터를 지우면 PVC 데이터도 사라지므로 PostgreSQL은 pg_dump 백업으로 보존 | NFR8.1 |
| 환경 | 로컬 kind 한 곳. EKS 시연은 U6에서 Terraform으로 따로 만들고 시연 후 삭제 | 팀 방식 |
| IaC와 재생성 | 저장소의 매니페스트와 도구 설정 파일, `config/versions.yaml`, `scripts/up`과 `scripts/down`. 도구 버전은 `versions.yaml` 한 곳이 기준 | NFR11.1 |
| 배포 반영 | ArgoCD App-of-Apps. 플랫폼 도구는 자동 동기화에 self-heal과 prune, 감시 대상 앱은 별도 Application으로 자동 동기화 끔 | Q3 |
| 이미지 | 저장소와 GHCR 이미지를 공개로 두어 이미지 가져오기 비밀 값 없이 쓴다. 병합 때 GitHub Actions가 빌드해 GHCR에 올리고 매니페스트의 이미지 태그를 커밋 SHA로 고쳐 커밋하면 ArgoCD가 반영한다. EKS에서 GHCR을 그대로 쓸지 ECR로 바꿀지는 U6에서 정한다 | Q1 |
| 리소스 크기 | 아래 "자원 배분" 표. 모든 Pod에 메모리 요청과 상한을 둔다 | NFR6.1 |
| WSL2 설정 | `.wslconfig`에 메모리 상한 `memory=8GB`, 작업 시 다른 프로그램 종료 | NFR6.1 |

### 자원 배분 (U0 환경 합계 5GB 이하 목표) [assumption]

통과 기준은 Pod 합이 아니라 작업 관리자의 VmmemWSL 값(NFR6.2)이다. 그래서 아래 표에는 WSL2와 Docker 오버헤드 행을 따로 넣었다. 값은 설계 단계의 예상치이며 U0의 메모리 실측으로 확정한다. 합계 약 4.85GB로 5GB 기준에 약 0.15GB 여유가 있다.

| 구성 | 메모리 예상 | 줄일 수 있는 방법 |
|------|-------------|------------------|
| kind 노드(쿠버네티스 제어 요소 포함) | 0.9GB | - |
| WSL2와 Docker 오버헤드(VmmemWSL에 포함되는 부분) | 0.4GB | 측정으로 확인. 줄이기 어렵다 |
| PostgreSQL (pgvector 포함, 경량 설정) | 0.4GB | 연결 수와 공유 버퍼를 낮춤 |
| Prometheus (3일 보관) | 0.5GB | 수집 간격을 늘리거나 대상을 줄임 |
| Alertmanager | 0.05GB | - |
| kube-state-metrics | 0.05GB | - |
| Loki와 로그 수집기 (1일 보관) | 0.35GB | 로그 수집 대상을 줄임 |
| ArgoCD (알림, 대시보드 등 불필요한 구성 요소 제외) | 0.7GB (상한 합계 720Mi: 컨트롤러 512Mi, repo-server 128Mi, redis 32Mi, applicationset 48Mi) | 구성 요소를 더 줄임. 컨트롤러는 192Mi 상한에서 OOMKilled가 반복되어 512Mi로 올림 |
| Chaos Mesh (컨트롤러와 데몬만, 대시보드 제외) | 0.3GB | 필요한 실험 종류만 설치 |
| 감시 대상 앱 | 1.2GB (기존 MSA 또는 Online Boutique, 시나리오에 필요한 서비스만) | 필요한 서비스만 띄움, Online Boutique로 전환 |
| 합계 | 약 4.85GB | 5GB 초과 시 NFR6.3 절차(관측 보존과 한도 축소 또는 Online Boutique 전환) |

수집기는 Prometheus가 cAdvisor로 Pod 메모리를, kube-state-metrics로 Pod 상태를 읽는다. node-exporter는 설치하지 않는다(메모리 절약, 노드 전체 메모리는 VmmemWSL을 사람이 읽는 것으로 대신).

## Infrastructure Services

| Service | Role | Configuration | Notes |
|---------|------|---------------|-------|
| PostgreSQL + pgvector | database | StatefulSet 한 개, 단일 인스턴스, 경량 설정(연결 수와 공유 버퍼를 낮춤), `timezone`은 UTC, PVC 사용. 관리자 Secret `postgres-admin`은 이 Pod만 마운트 | NFR8.2. 계정과 스키마는 U1이 만든다. EKS에서는 RDS |
| Prometheus | metrics store | 3일 보관, 수집 간격은 NFR1.1 목표(알림 지연 10초)를 지키도록 정함, 평가 규칙으로 알림 생성. cAdvisor(Pod 메모리)와 kube-state-metrics(Pod 상태)를 수집 | Q2. 화면은 port-forward로 연다. 별도 대시보드는 설치하지 않는다 |
| kube-state-metrics | metrics source | Pod와 Deployment 상태 지표 제공. "Pod가 5분 넘게 Ready가 아님" 알림의 전제 | node-exporter는 설치하지 않는다 |
| Alertmanager | alert router | `group_wait` 5초. 라우팅: 기본 수신처는 `null`(어디로도 보내지 않고 Alertmanager 화면에만 남김), 라벨 `incident="true"`가 붙은 알림만 에이전트 웹훅(계약 C6)으로 보냄. 장애 시나리오 알림 규칙은 `incident="true"`, `serviceName`, `alertRule`을 붙이고 플랫폼 알림 규칙은 `incident` 라벨을 붙이지 않음 | NFR1.1. U0에서는 `incident="true"`의 수신처를 수신 Pod로 두고 지연 측정 |
| Loki | log store | 1일 보관, 조회는 Loki HTTP API 또는 logcli | Q2. Grafana 없음 |
| ArgoCD | GitOps controller | 저장소 `main` 감시. 플랫폼 Application은 자동 동기화와 self-heal과 prune. 대상 앱 Application은 자동 동기화 끔 | Q3. 저장소가 공개라 접근 정보가 필요 없다 |
| Chaos Mesh | fault injection | 시나리오 주입과 해제에 필요한 실험 종류만 설치 | 시나리오 (a)의 주입은 U1의 수동 스크립트, 나머지는 U5가 이어받음 |
| 감시 대상 앱 | monitored workload | 기존 이커머스 MSA를 먼저 시도, 하루 안에 정상 구동하지 못하면 Online Boutique | 별도 Application으로 두고 자동 동기화를 끔. 기준 상태 복원은 평가 도구가 직접 하며, ArgoCD가 시나리오 주입과 승인된 조치를 되돌리지 않게 한다 |
| 알림 수신 Pod (임시) | test receiver | 웹훅을 받아 도착 시각을 기록. NFR1.1 지연 측정에만 쓰고 U1에서 에이전트로 대체 | 측정 뒤 지운다 |
| GHCR (외부) | image registry | 공개 이미지. 병합 때 GitHub Actions가 올림 | Q1. 서비스 이미지는 U1부터 생긴다 |
| GitHub (외부) | source of truth | 공개 저장소. secret scanning push protection과 Rulesets 사용 | NFR7.2, NFR9.1 |

### 비밀 값 관련 설계 변경

저장소를 공개로 두므로 ArgoCD가 저장소를 읽는 접근 정보(`argocd-repo`)가 필요 없다. `security-design.md`의 비밀 값 표의 `argocd-repo` 행과 `up`의 5단계 "ArgoCD와 저장소 접근 설정"에 있는 `argocd-repo` 언급은 비공개 저장소일 때만 해당하며, 이 문서가 우선한다. 공개로 두는 동안 만들지 않는다. 공개 저장소와 공개 이미지에는 비밀 값이 들어가면 안 되므로 이미지 빌드에서 비밀 값을 빌드 인자나 파일로 넘기지 않는다. [assumption]

## Shared Infrastructure

| Shared Resource | Owner Unit | Consumer Units | Access Boundary |
|-----------------|------------|----------------|-----------------|
| PostgreSQL (장애 기록 저장소) | U0 (서버와 관리자 계정), U1 (스키마와 서비스 계정) | U1, U2, U3, U4, U5 | 에이전트는 읽기와 쓰기, 실행 서비스는 필요한 테이블만 쓰기, 평가 도구는 조회 전용 뷰만 읽기 (NFR2.1, 계약 C2, C4) |
| Prometheus와 Alertmanager | U0 | U1(알림 수신, 분석 지표), U2(SignalCollector), U4(복구 감시), U5(시나리오 평가) | 클러스터 안 ClusterIP, 알림은 에이전트 웹훅(C6)으로만 나감 |
| Loki | U0 | U2 (SignalCollector의 로그 수집) | 클러스터 안 ClusterIP |
| ArgoCD | U0 | 모든 Unit (배포 반영) | `argocd` 네임스페이스. 플랫폼 Application만 자동 동기화 |
| 감시 대상 앱 | U0 | U1(시나리오 (a) 주입), U5(시나리오 4개 주입과 기준 상태 복원) | 별도 Application, 자동 동기화 끔 |
| GitHub와 GHCR | U0 | 모든 Unit (코드, CI, 이미지) | 공개. 비밀 값 커밋과 이미지 포함 금지 |

## Assumptions & Open Questions

- 자원 배분 표의 값은 예상치이며 U0 실측으로 확정합니다. 합계 여유가 작아 5GB를 넘을 가능성이 있습니다. [assumption]
- 기존 이커머스 MSA의 실제 메모리는 U0에서 구동해 본 뒤 알 수 있습니다. [assumption]
- EKS에서 GHCR을 그대로 쓸지 ECR로 바꿀지는 U6에서 정합니다. [Q1]
- 대상 앱 Application을 처음 한 번 사람이 동기화하는 절차는 `up` 스크립트의 마지막 단계에 안내로 넣습니다. [assumption]
