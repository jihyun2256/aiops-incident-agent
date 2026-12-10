# Security Design: U0 로컬 환경과 위험 확인

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/security-requirements.md` (NFR2.1~NFR2.3, NFR7.1~NFR7.7). 번호는 `NFR<n>.<m>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md` (NFR1.1, NFR1.2, NFR6.1~NFR6.5, NFR8.1, NFR8.2, NFR9.1, NFR11.1, NFR11.2, 기술 선택)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (계약 C2, C3, C5, C6). 번호는 `C<n>`으로 인용합니다.
- `nfr-design-questions.md` Q1~Q4 [Q1] [Q2] [Q3] [Q4]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

이 문서는 U0 환경이 비밀 값, 접근, 권한을 어떻게 다루는지의 설계입니다. 구현 코드는 만들지 않습니다. 마지막 절 "환경 운영 설계"는 보안 요구사항 밖의 U0 요구사항(메모리, 백업, 재생성, CI, 알림 경로)이 어떻게 지켜지는지 한곳에 적습니다. U0은 서비스 코드가 없는 환경 준비 Unit이라 성능, 확장성, 안정성, 관측성 설계와 논리 구성 요소 문서는 만들지 않습니다.

## 1. 비밀 값 설계

### 비밀 값 목록과 읽는 서비스 (NFR7.1, NFR7.6)

| 비밀 값 | Kubernetes Secret 이름 | 읽는 ServiceAccount | 담당 Unit |
|---------|------------------------|---------------------|-----------|
| 에이전트 DB 계정 | `agent-db` | `sa-agent` | 계정은 U1이 만들고 Secret 템플릿은 U0 |
| 실행 서비스 DB 계정 | `executor-db` | `sa-executor` | 위와 같음 |
| 평가 도구 읽기 전용 DB 계정 | `evaluator-db` | `sa-evaluator` | 위와 같음 |
| 실행 서비스 공유 토큰 | `executor-token` | `sa-agent`, `sa-executor` | 토큰 확인은 U1, Secret 템플릿은 U0 |
| Slack 토큰(Socket Mode 앱 토큰, 봇 토큰) | `slack` | `sa-agent` | U0 템플릿 |
| Bedrock 호출용 자격 증명 | `bedrock` | `sa-agent` | U0 |
| PostgreSQL 관리자 비밀번호 | `postgres-admin` | 없음 (PostgreSQL Pod 자신이 기동 때 마운트하고, 사람이 자기 kubeconfig로 읽음) | U0 |
| ArgoCD가 GitHub 저장소를 읽는 접근 정보(저장소가 비공개일 때) | `argocd-repo` (`argocd` 네임스페이스) | ArgoCD 자신 | U0 |

### 값을 만드는 흐름 (NFR7.1, NFR7.4) [Q1]

```
scripts/secrets-apply        (WSL에서 실행하는 bash, 한 벌)
  1. 입력 읽기: 환경 변수가 있으면 우선, 없으면 ~/.aiops/secrets.env
  2. ~/.aiops/secrets.env는 WSL 홈의 리눅스 파일 시스템에 두고 chmod 600
     (/mnt/c 아래는 권한이 적용되지 않을 수 있어 쓰지 않는다. 파일이 /mnt/c 아래면 실행을 거부한다)
  3. 위 표의 이름으로 kubectl create secret ... --dry-run=client -o yaml | kubectl apply -f -
     (값은 인자나 화면에 출력하지 않고 표준 입력으로만 넘긴다)
  4. 끝에 이름과 키 목록만 출력하고 값은 출력하지 않는다
```

- 저장소에는 값이 빠진 템플릿(`secrets.env.example`)과 이 스크립트만 둔다. 실제 값 파일은 저장소에 두지 않는다. [Q1]
- 비밀 값 주입 지점을 이 스크립트 한 곳으로 모아, EKS에서는 같은 Secret 이름을 AWS Secrets Manager에서 채우는 방식(NFR7.3, U6)으로 바꿀 수 있게 한다. 서비스는 Secret 이름과 키로만 읽고 출처를 모른다. [assumption]
- 스크립트는 값을 출력하지 않는다(NFR7.4). 오류 메시지에도 값 조각을 넣지 않는다.

### 저장소 커밋 방어 (NFR7.2)

- GitHub 저장소의 secret scanning push protection을 켠다. 켠 것을 U0의 확인 기록에 남긴다(설정 화면 확인).
- `.gitignore`에 `secrets.env`와 `*.env`를 넣어 실수 커밋을 한 번 더 막는다. [assumption]

### Bedrock 자격 증명 (NFR7.7)

- IAM 사용자(또는 역할)에 모델 호출 권한(`bedrock:InvokeModel`, 필요하면 `bedrock:InvokeModelWithResponseStream`)만 허용하는 정책을 붙이고, 호출할 모델로 범위를 좁힐 수 있으면 좁힌다. 다른 AWS 권한은 주지 않는다. [assumption]
- 이 자격 증명만 `bedrock` Secret에 들어간다. 로컬에서는 장기 키를 쓰고, EKS 시연에서는 역할로 바꾼다. [assumption]

## 2. 접근과 권한 설계

### Kubernetes 권한(RBAC) (NFR7.6) [Q2]

- 네임스페이스는 `aiops` 하나로 두고, 서비스마다 전용 ServiceAccount를 만든다: `sa-agent`, `sa-executor`, `sa-evaluator`. 서비스 Pod는 이 ServiceAccount로 돈다.
- **주된 통제는 Pod 명세의 Secret 참조 제한이다.** Secret은 kubelet이 Pod 명세의 `secretKeyRef`나 볼륨으로 주입하므로, 서비스 Pod 명세는 위 표의 자기 Secret만 참조한다. 이 참조는 저장소 매니페스트에 있고 PR 검토와 아래 U0 검증으로 지킨다. ServiceAccount Role은 보조 통제이다. 서비스 Pod는 쿠버네티스 API로 Secret을 읽을 일이 없으므로 Secret 읽기 Role을 주지 않는다(`automountServiceAccountToken: false`). 쿠버네티스 API가 필요한 실행 서비스와 에이전트의 분석 조회는 U1 설계에서 각자 최소 권한을 정한다. [Q2] [assumption]
- `postgres-admin`은 어떤 서비스 ServiceAccount와 서비스 Pod 명세에도 연결하지 않는다. PostgreSQL Pod가 기동할 때만 마운트하고, 백업과 마이그레이션 같은 관리 작업은 사람이 호스트에서 자기 kubeconfig로 한다. [Q2] [Q3]
- **U0 검증(NFR7.6)**: `scripts/check-secret-refs`가 매니페스트를 점검해 (1) 서비스 Pod 명세에 `postgres-admin` 참조가 없고 (2) 각 서비스 Pod가 표에 없는 Secret을 참조하지 않는지 확인한다. 이 점검은 CI의 pytest에 포함한다. 또 `kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-agent`(세 ServiceAccount 모두)의 결과가 `no`인지 확인한다. 확인 결과는 U0의 확인 기록에 남긴다.
- U1 스키마 마이그레이션은 사람이 호스트에서 관리자 계정으로 실행하는 것을 기본으로 한다(`scripts/db-migrate`). 전용 ServiceAccount와 Job으로 바꿀지는 U1 설계에서 정한다. [assumption]

### 알려진 한계: Secret 마운트와 RBAC

쿠버네티스에서 Pod가 Secret을 환경 변수나 볼륨으로 마운트하는 것은 Pod를 만드는 사람의 권한이며 ServiceAccount의 Role과 무관하다. 그래서 Secret 분리를 만드는 것은 각 Pod 명세가 어떤 Secret을 참조하느냐이고, Role은 그것을 대신하지 못한다. 같은 네임스페이스에 Pod를 만들 수 있는 주체가 다른 Secret을 마운트하는 것도 막지 못한다. 이 환경에서 Pod를 만드는 주체는 ArgoCD(저장소 `main`)와 사람이다. ArgoCD는 어떤 Secret이든 마운트하는 Pod를 만들 수 있는 주체이므로 ArgoCD 권한과 저장소 `main`에 병합되는 변경이 이 통제의 신뢰 기반이다. 저장소 변경은 PR 검토와 위 `check-secret-refs` 점검을 거친다. 1인 로컬 환경에서 이 위험을 받아들인다. [assumption]

### PostgreSQL 계정 (NFR2.1, NFR2.3) [Q2]

- U0은 PostgreSQL과 관리자 계정만 만든다.
- 에이전트, 실행 서비스, 평가 도구 계정과 권한은 스키마를 정하는 U1이 만든다. U0은 각 계정의 Secret 템플릿 자리와 위 RBAC 규칙의 자리를 마련한다.
- Decision 행의 출처 보장(NFR2.3)은 U1의 계정 설계로 지킨다: Decision을 만들 수 있는 계정은 에이전트 계정 하나이고 실행 서비스 계정은 읽기만 하며, Decision에는 승인자의 Slack 사용자 ID와 승인 시각이 들어가고 실행 서비스는 실행 직전에 사용자 ID가 허용 목록에 있는지 다시 확인한다. U0은 이 보장이 성립하는 조건(계정별 Secret 분리, 관리자 Secret 비연결)을 마련한다.

### 실행 서비스 접근 (NFR7.5, NFR2.2)

- 실행 서비스는 ClusterIP로만 노출하고 NodePort, LoadBalancer, Ingress는 만들지 않는다.
- 공유 토큰(`executor-token`)의 확인은 U1의 실행 서비스 최소판부터 한다. 토큰이 없거나 틀리면 401로 거부하고 거부된 시도를 감사 기록에 남긴다(NFR2.2). 토큰 전달 방식(헤더 이름)과 길이, 교체 주기는 U1 설계에서 계약 C3에 반영한다. [assumption]
- 로컬에서 NetworkPolicy가 강제되지 않는 한계의 보완은 토큰(NFR2.2), 계정과 Secret 분리(NFR7.6, NFR2.3), 실행 서비스의 Decision 재확인(계약 C3)이다. EKS에서는 NetworkPolicy를 강제한다.

## 3. 환경 운영 설계

### 메모리와 디스크 측정 (NFR6.1~NFR6.5) [Q1]

- 측정 절차: (0) 전제로 `.wslconfig`에 WSL2 메모리 상한 `memory=8GB`를 설정하고 WSL을 재시작하며 `up`이 이 값을 확인한다. 다른 프로그램은 종료한다. (1) `up` 스크립트로 환경을 올린다. (2) 모든 Pod가 정상이 된 뒤 10분 기다린다. (3) 작업 관리자의 VmmemWSL 값을 읽어 유휴 값으로 기록한다. (4) 시나리오 (a)를 주입하는 동안 PowerShell로 VmmemWSL의 작업 집합 크기를 5초 간격으로 파일에 기록하고(`Get-Process vmmemWSL`) 그 최대값을 읽어 기록한다. U0에는 에이전트가 없으므로 "주입 중"은 시나리오 (a) 주입부터 대상 앱의 오류율이 알림 기준을 넘어 알림이 발생하고 5분 지난 때까지이다. 두 값이 5GB 이하이면 통과이다. 작업 관리자 화면을 눈으로 읽는 것은 보조이다. [assumption]
- 같은 때 Windows 전체 메모리 여유와 WSL2 가상 디스크 사용량, 호스트 디스크 남은 여유(10GB 이상인지)를 기록한다. Windows 여유는 기록만 하고 통과 기준은 아니다.
- 기록 위치: `aidlc/` 아래 U0 확인 기록 문서(측정값 표). 5GB를 넘으면 관측 보존 기간과 한도를 낮추고 다시 재거나 대상 앱을 Online Boutique로 전환한다(NFR6.3).
- U1에서 에이전트와 실행 서비스를 포함해 같은 방법으로 다시 재며, 통과 기준은 U1의 NFR Requirements에서 정한다(NFR6.5).

### 백업과 복원 확인 (NFR8.1) [Q3]

- `scripts/backup-db <label>`: 호스트(WSL)에서 사람의 kubeconfig로 PostgreSQL Pod에 접속해 pg_dump를 실행하고, 결과를 WSL 홈의 백업 폴더(예: `~/.aiops/backups/`)에 `<시각>-<label>.sql`로 저장한다. 관리자 Secret은 사람의 kubeconfig로 읽는다. [assumption]
- 실행 시점은 평가 회차 시작 직전과 종료 직후가 기본이다. **이 백업은 사람이 호스트(WSL)에서 실행하는 절차이다.** U0은 스크립트와 실행 규칙(평가 회차 전후에 실행)을 제공하고, 평가 도구(U5)가 서비스 Pod 안에서 부르지 않는다. 평가 도구는 관리자 권한이 없고 서비스 Pod는 관리자 권한을 쓰지 않는다는 위 설계와 모순되지 않는다. U5는 평가 절차 문서에 "회차 시작 전과 종료 후에 사람이 `backup-db`를 실행한다"를 넣는 것으로 인계받는다. 시간 주기 백업은 선택 사항이다. WSL에서 cron이 기본으로 동작하지 않고 PC가 꺼져 있으면 예약 실행이 되지 않기 때문이다. [Q3]
- 복원 확인(U0에서 한 번): U0 시점에는 스키마가 비어 있어 빈 데이터베이스끼리의 비교는 의미가 없으므로 시드 데이터를 쓴다. (1) 임시 데이터베이스에 테이블 하나와 pgvector 벡터 컬럼이 있는 테이블을 만들고 몇 행을 넣는다. (2) 덤프 직전에 같은 트랜잭션 스냅샷에서 테이블 목록과 행 수를 기록한다. (3) `backup-db`로 덤프한다. (4) 덤프를 새 임시 데이터베이스에 복원한다. (5) 복원본의 테이블 목록과 행 수가 (2)에 기록한 값과 같고, pgvector 확장이 있으며 벡터 거리 질의가 한 번 동작하면 성공이다. 확인 뒤 두 임시 데이터베이스를 지운다.
- 평가 기간에는 클러스터를 지우지 않는 것을 원칙으로 한다.
- 보관 개수는 U0 구현에서 정한다. [assumption]

### 환경 재생성 (NFR11.1) [Q4]

- `scripts/up`과 `scripts/down`(WSL의 bash)이 클러스터를 만들고 지운다. `up`의 단계 순서는 다음과 같다. (1) 전제 확인(`.wslconfig` 메모리 상한, 도구 설치, `~/.aiops/secrets.env` 존재와 권한). (2) kind 클러스터 생성. (3) 네임스페이스(`aiops`, `argocd`)와 ServiceAccount 생성. (4) `scripts/secrets-apply` 실행으로 Secret 생성(값은 WSL 홈의 `~/.aiops/secrets.env`에서 오며 `down`은 이 파일을 지우지 않으므로 재생성 때도 같은 값이 쓰인다). (5) ArgoCD 설치와 저장소 접근 설정(`argocd-repo` Secret 사용). (6) ArgoCD가 `main`의 매니페스트로 나머지 도구(PostgreSQL, 관측 도구, Chaos Mesh, 대상 앱)를 반영. (7) 모든 Pod가 정상이 될 때까지 기다리고 결과를 보고한다.
- 도구 버전은 저장소의 `config/versions.yaml` 한 곳이 기준이고, 매니페스트와 설치 스크립트의 차트와 이미지 버전은 이 파일의 값과 일치해야 한다. 일치 여부는 CI의 pytest가 검사한다(`versions.yaml`과 매니페스트의 버전을 비교). 그래서 ArgoCD가 반영하는 `main`의 버전과 스크립트가 쓰는 버전이 어긋나지 않는다. 대상은 kind, Kubernetes, PostgreSQL과 pgvector, ArgoCD, Chaos Mesh, Prometheus, Alertmanager, Loki이다. [assumption]
- 저장소가 Windows 드라이브(`C:\aiops`)에 있으므로 `.gitattributes`에 `*.sh text eol=lf`와 확장자 없는 스크립트의 줄바꿈 LF 고정 규칙을 넣어 CRLF 변환으로 WSL 실행이 실패하는 것을 막는다. [Q4]
- 확인: 클러스터를 한 번 `down`하고 `up` 한 명령으로 다시 만들어 모든 Pod가 정상이 되는 것을 확인한다(U0에서 한 번).

### 알림 경로 (NFR1.1) [assumption]

- Alertmanager의 알림 묶음 대기 시간(group_wait)을 5초로 짧게 설정하고, 알림 규칙마다 `serviceName`과 `alertRule` 라벨을 붙인다(필수). 에이전트 웹훅(C6) 주소는 에이전트 Service의 클러스터 내부 DNS 이름을 가리킨다.
- U0에는 에이전트가 없으므로 웹훅을 받아 도착 시각을 기록하는 간단한 수신 Pod로 지연을 잰다. 시작 시점은 Alertmanager가 알림을 받은 시각(알림의 `startsAt`)이고 종료 시점은 수신 Pod가 웹훅을 받은 시각이다. 알림 규칙의 `for:`와 평가 간격은 "알림 발생" 이전의 감지 지연이라 이 10초 예산에 넣지 않으며, 감지 지연은 NFR1 전체 1분 예산에서 U1이 따로 확인한다. 5회 측정해 모두 10초 이내이면 통과이다. group_wait 5초와 측정 횟수는 가정이다.

### Bedrock 호출 확인 (NFR1.2) [assumption]

- `scripts/check-bedrock`: Bedrock us-east-1의 Claude 모델을 한 번 호출하고 20초 안에 응답하면 통과이다. 응답 내용, 소요 시간, 호출한 모델 ID를 U0 확인 기록에 남긴다. 막히면 같은 계정의 다른 Claude 모델이나 다른 리전을 쓰고, 다른 리전을 쓰면 NFR11도 함께 고친다.

### CI와 브랜치 보호 (NFR9.1)

- GitHub Actions 워크플로가 PR에서 Ruff(린트)와 pytest(테스트)를 실행한다. U0에는 서비스 테스트가 없으므로 설정 파일 검증용 pytest를 둔다(종료 코드 5 방지): `config/versions.yaml`이 읽히는지, 매니페스트의 버전이 `versions.yaml`과 같은지, 서비스 Pod 명세의 Secret 참조가 위 점검(`check-secret-refs`)을 통과하는지 확인한다.
- 설정 순서: 첫 PR로 워크플로를 한 번 실행해 통과시킨 뒤, 그 검사 이름을 `main` 브랜치 보호의 필수 검사로 지정한다(워크플로가 한 번 실행되어야 검사 이름을 고를 수 있다). 커버리지 측정은 코드가 생기는 U1부터 한다.
- 저장소 가시성과 요금제 가정: 이 설계는 secret scanning push protection과 브랜치 보호를 쓸 수 있다고 가정한다. 비공개 저장소의 무료 요금제에서는 이 기능이 제한될 수 있다. 쓸 수 없으면 push protection 대신 로컬 pre-commit 비밀 값 검사(예: gitleaks)를 쓰고, 브랜치 보호 대신 CI 통과를 사람이 병합 전에 확인한다. 어느 쪽을 썼는지는 U0 확인 기록에 남긴다. [assumption]

### 시간대 (NFR8.2) [assumption]

- PostgreSQL 서버(`timezone`)와 클러스터 도구의 시간대를 UTC로 설정한다. 장애 번호, 시각, 결정자, 값으로 조회할 수 있는 스키마는 U1이 정한다.

### Loki 로그 조회 [assumption]

- Grafana 없이 Loki의 HTTP API(또는 logcli)로 조회하며, U0에서 로그를 한 번 조회해 확인한다.

## Assumptions & Open Questions

- 토큰 전달 방식, 길이, 교체 주기와 알림 웹훅(C6), 한 줄 요약 게시 API(C5)의 호출자 인증 여부는 U1과 U3 설계에서 정한다. [assumption]
- 쿠버네티스 Secret 마운트가 RBAC와 별개라는 한계는 위 "알려진 한계"에 적었고 1인 로컬 환경에서 받아들인다. [assumption]
- 백업 폴더 위치와 보관 개수, group_wait 5초는 U0 구현에서 확인합니다. [assumption]
