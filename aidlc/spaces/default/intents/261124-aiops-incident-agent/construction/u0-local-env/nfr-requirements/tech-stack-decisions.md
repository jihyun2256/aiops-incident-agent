# Tech Stack Decisions: U0 로컬 환경과 위험 확인

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR6, NFR8, NFR9, NFR11, 제약). 번호는 `NFR<n>`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (계약 C6 알림 웹훅, C2 저장소)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (U0 정의와 배포 모델)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/practices-discovery/team-practices.md` (Python, Ruff, pytest, GitOps)
- `nfr-requirements-questions.md` Q1~Q6 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 요구사항

| ID | 상위 | 요구사항 | 근거 | 담당 |
|----|------|----------|------|------|
| NFR1.1 | NFR1 | 알림 발생부터 에이전트 웹훅 도착까지 지연은 10초 이내를 목표로 한다. Alertmanager의 알림 묶음 대기 시간(group_wait)은 이 목표에 맞게 짧게 설정한다(기본 30초는 1분 예산을 쓴다). 알림에는 서비스 이름과 알림 규칙 라벨(`serviceName`, `alertRule`)을 반드시 붙인다. U0에서 한 번 측정한다. 10초는 가정이다. [Q4] [assumption] | Q4 | U0 |
| NFR1.2 | NFR1 | Bedrock 호출 확인의 통과 기준은 모델 호출 한 번이 20초 안에 응답하는 것이다(계약의 LLM 제한 시간과 같다). [assumption] | Q1 확인 항목 | U0 |
| NFR6.1 | NFR6 | 로컬 환경은 Windows Docker Desktop(WSL2)의 kind 단일 노드에서 돈다. WSL2 메모리 상한은 8GB로 설정하고, 작업 시 다른 프로그램은 종료한다. U0 환경(에이전트와 실행 서비스를 제외한 kind, PostgreSQL, 관측 도구, ArgoCD, Chaos Mesh, 대상 앱)의 측정 사용량이 5GB 이하이면 통과이다. [Q1] | Q1 | U0 |
| NFR6.2 | NFR6 | 측정은 작업 관리자의 VmmemWSL 값으로 하며, 두 번 한다. (1) 환경이 모두 뜨고 10분 안정된 뒤 유휴 상태, (2) 시나리오 (a)를 한 번 주입한 동안의 최대값이다. 두 값 모두 5GB 이하여야 통과이다. Windows 전체 메모리 여유도 함께 기록하지만 통과 기준은 아니다. 측정 결과는 U0의 확인 기록에 남긴다. [Q1] [assumption] | Q1 | U0 |
| NFR6.3 | NFR6 | 측정 사용량이 5GB를 넘으면 관측 보존 기간과 리소스 한도를 낮추거나 대상 앱을 Online Boutique로 전환한다. [Q1] | Q1 | U0 |
| NFR6.4 | NFR6 | 로컬 환경은 호스트 디스크 여유 약 44.9GB 안에서 동작한다. U0 설치 뒤 WSL2 가상 디스크 사용량과 호스트 남은 여유를 기록하고, 남은 여유가 이후 Unit과 백업에 필요한 약 10GB 이상인지 확인한다. 10GB는 가정이다. [assumption] | 요구사항 NFR6 | U0 |
| NFR6.5 | NFR6 | 에이전트와 실행 서비스를 포함한 전체 사용량은 U1에서 같은 방법으로 다시 측정한다. 이때의 통과 기준은 U1의 NFR Requirements에서 정한다(WSL2 상한 8GB 안). [assumption] | Q1 | U1 |
| NFR8.1 | NFR8 | 장애 기록과 감사 기록은 평가 기간 동안 삭제하지 않는다(FR8.3). 평가 기간에는 클러스터를 지우지 않는 것을 원칙으로 하고, pg_dump 백업을 호스트(WSL)에서 사람의 kubeconfig로 실행해 호스트 폴더에 저장한다. 평가 회차 시작 직전과 종료 직후 실행을 기본으로 하고, 시간 주기(하루 한 번) 백업은 선택 사항이다. WSL에서 cron이 기본으로 동작하지 않고 PC가 꺼져 있으면 예약 실행이 되지 않기 때문이다. 백업에서 복원이 되는지 U0에서 한 번 확인하며, 복원 성공 기준은 복원한 저장소의 테이블 목록과 행 수가 백업 시점과 같은 것이다. 호스트 폴더 마운트는 Windows와 WSL2에서 PostgreSQL 데이터 폴더의 권한과 속도 문제가 생길 수 있어 쓰지 않는다. 주기와 보관 개수는 가정이다. [Q5] [assumption] | Q5 | U0 |
| NFR8.2 | NFR8 | 시각은 하나의 기준 시간대(UTC)로 저장한다. PostgreSQL 서버와 클러스터 도구의 시간대를 UTC로 설정한다. UTC는 가정이다. 장애 번호, 시각, 결정자, 값으로 조회할 수 있어야 한다는 요구는 서비스 스키마의 몫이라 U1 설계에서 다룬다. [assumption] | 요구사항 NFR8 | U0(시간대), U1(조회) |
| NFR9.1 | NFR9 | GitHub Actions CI가 PR에서 Ruff(린트)와 pytest(테스트)를 실행하고, 둘 다 통과해야 병합한다(팀 방식). U0에는 서비스 테스트가 없으므로 환경 설정 파일을 검증하는 최소 pytest 한 개를 두어 pytest가 종료 코드 5(테스트 없음)로 실패하지 않게 한다. 두 검사를 필수 검사로 묶는 브랜치 보호는 U0에서 설정하고, 커버리지 측정은 코드가 생기는 U1부터 한다. U0에서 CI가 PR에서 한 번 통과하는 것을 확인한다. | 팀 방식 | U0 (커버리지는 U1) |
| NFR11.1 | NFR11 | kind에서 동작하는 구성을 EKS로 같은 방식으로 옮길 수 있게 도구 버전을 저장소의 설정 파일에 고정한다(kind, Kubernetes, PostgreSQL과 pgvector, ArgoCD, Chaos Mesh, 관측 도구). 환경을 지우고 다시 만들어도 같은 결과가 나와야 하며, U0에서 클러스터를 한 번 지우고 한 명령으로 다시 만들어 모든 Pod가 정상이 되는지 확인한다. [Q4] | Q4 | U0 |
| NFR11.2 | NFR11 | 인프라 코드(Terraform)는 `terraform fmt`와 `terraform validate`를 통과시키고 리전은 us-east-1이다(Bedrock 접근 때문에 바꾸면 NFR11도 함께 수정). | 요구사항 NFR11 | U6 |

## 기술 선택

| 영역 | 선택 | 이유 | 대안과 버린 이유 |
|------|------|------|------------------|
| 로컬 클러스터 | kind (단일 노드) | 팀 방식과 제약(개인 Windows, 로컬 우선) | minikube 등: 같은 제약이라 바꿀 이유 없음 |
| 장애 기록 저장소 | 클러스터 안의 PostgreSQL(pgvector 확장 포함, 경량 설정), EKS 시연에서는 RDS | 실행 서비스가 별도 Pod라 여러 프로세스가 같은 저장소를 쓰고 유사 사례 검색도 필요함 | SQLite: 여러 프로세스 동시 쓰기에 맞지 않음 |
| 배포 반영 | ArgoCD가 GitHub 저장소 `main`을 감시 (GitOps) | 팀 방식 | 수동 배포: 재현성이 낮음 |
| 지표와 알림 | Prometheus와 Alertmanager. 알림은 Alertmanager 웹훅 형식으로 에이전트에 보낸다. 지표 확인은 Prometheus 자체 웹 화면을 쓴다. [Q4] | 메모리 절약 | Grafana 추가: 눈으로 보기 쉽지만 메모리를 더 씀 |
| 로그 | Loki | 경량 로그 저장 | 대형 로그 스택: 메모리 제약 |
| 장애 주입 | Chaos Mesh | 시나리오 주입과 해제 | 직접 스크립트만: 응답 없음 등 주입이 어려움 |
| 대상 앱 | 기존 이커머스 MSA를 먼저 시도하고, kind에서 하루 안에 정상 구동하지 못하면 Online Boutique로 전환 | 요구사항 제약 | - |
| CI | GitHub Actions (Ruff, pytest) | 팀 방식 | - |
| 서비스 언어 | Python (FastAPI), U1부터 사용 | 팀 방식 | - |
| LLM | Amazon Bedrock Claude, us-east-1. 접근이 막히면 같은 계정의 다른 모델이나 다른 리전(이때 NFR11도 함께 수정) | 요구사항 제약 | - |

## 로컬 환경과 EKS 대응

| 영역 | 로컬 | EKS 시연 |
|------|------|----------|
| 장애 기록 저장소 | 클러스터 안의 PostgreSQL | RDS(PostgreSQL) |
| 비밀 값 | Kubernetes Secret (스크립트로 생성) | AWS Secrets Manager |
| 접근 제한 | ClusterIP와 공유 토큰 (NetworkPolicy 강제 안 됨) | NetworkPolicy 강제 |
| 배포 | ArgoCD가 `main`을 감시 | 시연 때 수동 배포 후 삭제 |

## Assumptions & Open Questions

- 각 도구의 구체 버전은 U0 구현 때 정해 설정 파일에 고정합니다. [Q4] [assumption]
- Loki의 로그 조회는 Grafana 없이 Loki의 HTTP API(또는 logcli)로 하며, U0에서 한 번 조회해 확인합니다. [assumption]
- pg_dump 백업의 구체 보관 개수는 U0 구현에서 정합니다. [Q5] [assumption]
