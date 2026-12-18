# Logical Components: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/tech-stack-decisions.md` (NFR9.1~NFR9.3, NFR11.1과 기술 선택). 번호는 `NFRx.y`로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/nfr-requirements/performance-requirements.md`, `security-requirements.md`, `scalability-requirements.md`, `reliability-requirements.md`, `observability-requirements.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md` (구성 요소의 역할 분담과 워크플로)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C1~C8)
- 같은 폴더의 `security-design.md`, `performance-design.md`, `scalability-design.md`, `reliability-design.md`, `observability-design.md`
- `nfr-design-questions.md` Q1~Q3
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

Infrastructure Design이 그대로 받아 쓸 수 있도록 NFR 설계가 놓이는 논리 구성 요소, 실패 영역, 영향 범위, 공유 자원을 정리합니다. 쿠버네티스 매니페스트와 이미지 반입, Alertmanager와 Prometheus 설정의 실제 변경은 Infrastructure Design의 몫입니다.

## 1. 논리 구성 요소 목록

| 논리 구성 요소 | 종류 | 안에 담는 것 (기능 설계의 구성 요소) | 위치 |
|----------------|------|-----------------------------------------|------|
| `aiops-agent` | 서비스 Pod(replica 1) | SlackInterface, IncidentLifecycleManager, SignalCollector, LlmGateway, CauseAnalyzer, PermissionChecker, 승인 처리 코드(ActionExecutor의 에이전트 쪽), RecoveryMonitor. 백그라운드 작업자: 분석 대기열(동시 3), 저장소 변경 조회(2초), 복구 감시(15초), 대기 시간 점검(15초). 웹훅(C6)과 `/metrics`, 점검 경로 | 네임스페이스 `aiops`, ServiceAccount `sa-agent` |
| `aiops-executor` | 서비스 Pod(replica 1) | ActionExecutor의 실행 쪽(검사, 상태 전환 트랜잭션, 롤백 실행, 관찰값 기록), PermissionChecker(같은 코드). `/executions`(C3), `/metrics`, 점검 경로 | 네임스페이스 `aiops`, ServiceAccount `sa-executor` |
| `aiops-shared` | 공유 Python 패키지 | 데이터 모양, 상태 전환 표와 검증, 이벤트, 저장소 접근 계층, PermissionChecker, 마스킹 함수. 에이전트와 실행 서비스의 이미지에 같은 버전이 들어간다 (C1) | 이미지 안 (실행 단위 아님) |
| PostgreSQL(`aiops` 스키마) | 기존(U0) | 장애 기록 저장소 (IncidentRecordStore 원본), 대기열(AnalysisRun), 허용 표와 트리거, 스키마 버전 표 | U0 Pod. 계정 넷은 U1이 `db-migrate`로 만든다 |
| `scripts/db-migrate`, `scripts/reset-incidents` | 호스트 도구 | 스키마와 트리거 설치(관리용 계정), 열린 장애 닫기(manual_reset) | 사람의 WSL. 어떤 Pod에도 두지 않는다 |
| Secret과 설정 | 쿠버네티스 객체 | Secret: `agent-db`, `executor-db`, `evaluator-db`, `executor-token`, `alert-webhook-token`, `slack`, `bedrock`, `approvers`. ConfigMap: `agent-config`, `executor-config`(제한 시간, 대기열 한도, 정상 범위, 화이트리스트와 네임스페이스, 모델 이름과 단가) | `aiops` |
| Alertmanager | 기존(U0) | 알림 전송(웹훅 토큰 파일 마운트 변경은 Infrastructure Design) | U0 Pod |
| Prometheus, Loki | 기존(U0) | 지표 조회와 로그 조회의 원본. 두 서비스의 `/metrics`를 수집 대상에 더한다 (Infrastructure Design) | U0 Pod |

## 2. 호출과 의존

```
Alertmanager -> aiops-agent (웹훅, alert-webhook-token) -> PostgreSQL
Slack <-> aiops-agent (Socket Mode)
aiops-agent -> aiops-executor (POST /executions, executor-token) -> PostgreSQL, 쿠버네티스 API(대상 네임스페이스)
aiops-agent -> Prometheus, Loki, 쿠버네티스 API(조회), Bedrock
aiops-agent, aiops-executor -> PostgreSQL (각자의 계정)
평가 도구(U5) -> PostgreSQL (조회 전용 뷰)
```

<!-- Text fallback: Alertmanager가 토큰과 함께 aiops-agent의 웹훅을 부르고, aiops-agent는 Slack과 Socket Mode로 통신하며, 승인 뒤 executor-token으로 aiops-executor에 실행을 요청한다. aiops-executor는 PostgreSQL과 대상 네임스페이스의 쿠버네티스 API를 쓴다. aiops-agent는 Prometheus, Loki, 쿠버네티스 조회, Bedrock을 쓴다. 두 서비스는 각자의 계정으로 같은 PostgreSQL을 쓰고 평가 도구는 조회 전용 뷰만 읽는다. -->

## 3. 실패 영역과 영향 범위

| 실패 | 영향 | 영향받지 않는 것 |
|------|------|--------------------|
| `aiops-agent` 중단 | 새 알림의 장애 생성, 분석, Slack 표시, 복구 감시가 멈춘다. 알림 발생원이 다시 보낸다 | 이미 저장된 장애 기록, 실행 서비스(이미 요청된 실행은 끝낸다) |
| `aiops-executor` 중단 | 새 실행이 일어나지 않는다(조치 없음이므로 안전한 쪽). 승인은 Decision으로 남고 같은 승인자의 재클릭이 이어 간다 | 분석, 제안 표시, 이미 끝난 실행의 복구 감시 |
| PostgreSQL 중단 | 두 서비스가 준비 상태에서 빠지고 승인과 실행이 일어나지 않는다 (NFR3.1) | 쿠버네티스의 대상 앱 자체 |
| Slack 중단 | 메시지 표시와 승인 입력이 멈춘다. 분석과 저장은 계속된다 (BR4.6) | 장애 기록 |
| LLM(Bedrock) 중단 | 새 분석이 `분석 실패`가 된다 | 승인 대기 중인 이전 제안과 실행 |
| 쿠버네티스 API 중단 | 롤백 실행과 배포 이력 수집이 멈춘다(실행은 확인되지 않아 거부) | 지표와 로그 수집, Slack 표시 |
| Prometheus 또는 Loki 중단 | 해당 소스가 누락으로 표시되고 분석은 계속된다. 복구 감시는 판단 불가로 정상을 세지 않는다 | 승인과 실행 |
| 두 서비스의 DB 계정 유출 | 해당 계정의 권한 안에서만 쓸 수 있다. T5는 실행 서비스 계정만 가능하고 Decision은 에이전트 계정만 쓰므로 한 계정으로는 무승인 실행을 만들 수 없다. 두 계정이 모두 유출되면 보완이 무력해진다(1인 로컬 환경에서 받아들이는 위험) | 관리용 계정(Pod에 없음) |

## 4. 공유 자원과 격리

| 공유 자원 | 쓰는 쪽 | 격리 방법 |
|-----------|---------|-------------|
| PostgreSQL 한 인스턴스와 스키마 | 에이전트, 실행 서비스, 평가 도구, 관리용 | 계정 넷과 열 단위 권한, 트리거 (보안 설계 1절) |
| 네임스페이스 `aiops` | 두 서비스 | 서비스별 ServiceAccount와 Secret 참조 표 (보안 설계 3절) |
| WSL2 메모리 8GB | 모든 Pod | Pod별 요청과 한도, 전체 5GB 이하 측정 (NFR6.1, NFR6.2) |
| 쿠버네티스 API | 에이전트(조회), 실행 서비스(수정) | 서비스별 Role (보안 설계 4절) |

## 5. 테스트 경계 (NFR9.1~NFR9.3)

- 외부 경계는 인터페이스 뒤에 두고 테스트는 같은 인터페이스의 가짜 구현으로 바꾼다: `LlmClient`(LlmGateway의 아래), `SlackClient`, `KubernetesClient`, `MetricsSource`, `LogSource`, `Clock`(시각), `ApproverSource`(허용 목록 파일). 서비스 코드는 이 인터페이스에만 의존한다.
- 저장소 수준 제한과 트리거 시험은 가짜 대신 실제 PostgreSQL 시험 DB에서 한다(NFR9.3). `db-migrate`로 만든 스키마에 각 계정으로 직접 SQL을 보내는 시험 묶음이며 CI에서도 돈다(서비스 컨테이너로 PostgreSQL을 띄움).
- 커버리지 80% 하한 대상 모듈: `aiops-shared`의 상태 전환 검증, PermissionChecker, 승인 처리 코드, 실행 서비스의 검사와 실행. 전체 커버리지는 표시만 한다 (NFR9.2).
- 하드 제약 시나리오(보안 설계 8절, 신뢰성 설계 6절)를 구현 전에 먼저 쓴다 (BDD).

## 6. 이식성 (NFR11.1)

- 서비스는 설정과 비밀 값을 마운트한 파일과 환경 변수로만 받고 호스트 경로에 의존하지 않는다. 설정은 ConfigMap, 비밀 값은 Secret이며 EKS에서는 같은 이름을 Secrets Manager로 채운다(U6). 저장소는 PostgreSQL 표준 접속(RDS로 교체 가능), LLM은 us-east-1의 Bedrock이다. 이미지 태그와 도구 버전은 `config/versions.yaml`에 고정한다.
- kind와 EKS의 차이는 Secret 출처, NetworkPolicy 강제, RDS뿐이며 서비스 코드는 같다.

## Assumptions & Open Questions

- [assumption] 인터페이스 이름과 ConfigMap 이름은 첫 값이며 Code Generation에서 확정합니다.
- 이미지를 어디에 올릴지(로컬 `kind load` 또는 GHCR)와 Alertmanager와 Prometheus 설정 변경의 반영은 Infrastructure Design에서 정합니다.
- 평가 도구의 하드 제약 뷰 두 개(observability-design.md 4절)는 계약 C4에 더하는 변경입니다.
