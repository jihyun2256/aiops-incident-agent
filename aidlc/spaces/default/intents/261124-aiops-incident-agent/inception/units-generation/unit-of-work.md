# Units of Work

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md` (구성 요소 13개와 엔티티 소유). 구성 요소는 이름으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/decisions.md` (ADR-001~ADR-010). `ADR-nnn`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (FR, NFR)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md` (스토리 US). `US<n>.<m>`으로 인용합니다.
- `units-generation-questions.md` Q1~Q8 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6] [Q7] [Q8]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

이 문서는 Unit의 경계, 책임, 배포 형태, 크기, 종류만 정합니다. 구현 순서의 경제성(무엇을 먼저 낼지)은 Delivery Planning에서 정합니다. 의존 방향은 `unit-of-work-dependency.md`, 스토리 배정은 `unit-of-work-story-map.md`에 있습니다.

## 분해 방식

- 첫 조각(시나리오 (a)의 알림부터 기록까지)을 세로로 얇게 먼저 만들고, 나머지는 기능 묶음으로 나눕니다. [Q1]
- Unit은 7개(U0~U6)로 굵게 나눕니다. [Q3]
- 첫 조각 Unit(U1)이 흐름에 필요한 구성 요소를 최소 기능으로 모두 포함하고, 이후 Unit이 각 구성 요소를 완성합니다. [Q2]
- 한 Unit씩 만들지, 동시에 만들지는 이 문서가 정하지 않습니다. 사람이 Q5에서 한 Unit씩 만들겠다고 정했고, 이 결정은 Delivery Planning이 순서로 다룹니다. [Q5]
- 공유 데이터 모양과 이벤트는 별도 Unit 없이 U1에서 별도 Python 패키지로 만들고 이후 Unit과 실행 서비스가 참조합니다. [Q7]

## Unit 목록

| Unit ID | Directory | 이름 | 종류 | 크기 | 배포 형태 |
|---------|-----------|------|------|------|-----------|
| U0 | u0-local-env | 로컬 환경과 위험 확인 | packaging | M | 배포 대상 없음 (개발과 검증 환경) |
| U1 | u1-thin-slice | 얇은 전체 흐름 | service | XL | 에이전트 FastAPI 프로세스와 실행 서비스 Pod (최소판) |
| U2 | u2-analysis | 분석 완성 | service | L | 에이전트 FastAPI 프로세스에 포함 |
| U3 | u3-approval-execution | 승인과 실행 완성 | service | L | 에이전트 FastAPI 프로세스와 별도 실행 서비스 Pod |
| U4 | u4-recovery-closure | 복구 감시와 장애 종료 경로 | service | M | 에이전트 FastAPI 프로세스에 포함 |
| U5 | u5-evaluation | 평가 도구와 보고서 | service | L | 에이전트와 별도 프로세스 |
| U6 | u6-eks-demo-infra | EKS 시연 인프라 | packaging | M | Terraform으로 시연 때만 생성하고 삭제 |

종류의 뜻은 다음과 같습니다. `service`는 배포되는 실행 단위, `packaging`은 빌드와 배포 산출물입니다. 이 계획에서 `spec`, `ui`, `library` 종류는 쓰지 않습니다. 공유 Python 패키지는 U1에 속하므로 Unit 종류를 따로 두지 않았습니다. [Q7]

## 배포 모델

- 조치 실행은 별도 서비스(별도 Pod)이며 실행 전용 최소 권한 ServiceAccount를 씁니다. 실행 서비스는 요청을 받으면 Decision을 저장소에서 직접 다시 확인한 뒤 실행합니다. (ADR-001, ADR-009) [Q4]
- 나머지 에이전트 구성 요소는 FastAPI 프로세스 하나에서 조회 전용 ServiceAccount로 실행합니다. [Q4]
- 평가 도구(ScenarioInjector, RoundRunner, ReportBuilder)는 에이전트와 분리된 별도 프로세스이며 장애 기록 저장소와 LlmGateway의 비용 기록은 읽기 전용으로만 읽습니다. (ADR-003) [Q4]
- 장애 기록 저장소는 클러스터 안의 PostgreSQL(pgvector 확장으로 유사 사례 검색 포함)입니다. 실행 서비스가 별도 Pod로 분리되어 여러 프로세스가 같은 저장소를 쓰기 때문에 SQLite를 쓰지 않습니다. 로컬은 경량 설정으로 두고, EKS 시연에서는 RDS로 옮깁니다.
- 배포는 kind 안의 ArgoCD가 `main`을 감시해 반영하고, EKS는 시연 때 수동으로 배포한 뒤 삭제합니다. 이는 팀이 확정한 방식을 따릅니다.

## Unit 정의

### U0 u0-local-env — 로컬 환경과 위험 확인

- **설명**: 개발과 검증에 쓰는 로컬 환경을 마련하고, 미뤄 둔 위험을 확인합니다.
- **경계**: kind 클러스터, 경량 관측 구성, 클러스터 안의 PostgreSQL(pgvector 확장 포함, 경량 설정), ArgoCD, 장애를 주입할 대상 앱, Chaos Mesh, GitHub Actions CI(테스트와 린트). 서비스 코드는 없습니다. [Q6]
- **책임**: PostgreSQL을 포함한 메모리 실측, us-east-1 Bedrock Claude 호출 확인, 대상 앱 전환 판단. 이 결과가 U1 기능 설계에 영향을 줄 수 있어 U1 설계 전에 확인을 끝냅니다. [Q8]
- **구성 요소**: 없음 (외부 의존을 마련하는 Unit)
- **구현 메모**: 서비스 코드가 없으므로 해당하지 않는 Construction 단계(예: 기능 설계)는 생략하거나 간단히 처리합니다. 의존 순서상 첫 Unit이지만, 얇은 전체 흐름의 확인과 첫 조각 승인은 U1에서 받습니다. 예외로 두는 이유는 위험 확인 결과가 U1 설계에 영향을 줄 수 있고, U0에는 서비스 코드가 없어 부품 연결을 일찍 확인한다는 규칙의 취지가 U1에서 지켜지기 때문입니다. [Q8]

### U1 u1-thin-slice — 얇은 전체 흐름

- **설명**: 장애 주입 1개(시나리오 (a), 잘못된 배포 후 오류율 급증)에서 알림, 분석, Slack 제안, 사람 승인, 실행, 복구 확인, 기록까지 실제로 돌아가는 가장 작은 흐름입니다.
- **경계**: 아래 구성 요소를 최소 기능으로 모두 포함합니다. 공유 데이터 모양과 이벤트를 담은 Python 패키지도 여기서 만듭니다. [Q2] [Q7]
- **구성 요소(최소판)**: IncidentRecordStore, IncidentLifecycleManager, SignalCollector, LlmGateway, CauseAnalyzer, SlackInterface, PermissionChecker, ActionExecutor(별도 Pod), RecoveryMonitor
- **책임**: 알림에서 장애 생성, 데이터 수집, 원인 분석과 Slack 제안, 사람 승인, 롤백 실행과 관찰값 기록, 복구 확인과 기록. 하드 제약을 지키는 장치(승인자 권한 확인, 실행 직전 상태 재확인, 화이트리스트 검증, 원자적 상태 전환)와 LLM 전송 전 마스킹은 최소판에서도 반드시 포함합니다.
- **U1에서 제외하고 뒤 Unit에서 완성하는 것**: 유사 사례 검색(U2), 낮은 신뢰도 화면(U2와 U3), 거절과 값 수정(U3), 승인 타이머(U3)와 복구 타이머(U4), 비용 상한(U2).
- **U1 크기에 대한 결정**: 사람이 U1의 XL 크기를 받아들였습니다. 크기를 줄이는 방안은 Functional Design에서 위 "반드시 포함"과 "제외" 목록을 기준으로 최소 기능의 범위를 좁히는 것입니다.
- **구현 메모**: 팀 방식에 따라 이 Unit이 흐름을 실제로 돌려 보고 사람이 첫 조각을 승인합니다. 시나리오 (a)의 주입은 에이전트와 분리된 수동 스크립트(예: 잘못된 이미지 태그 배포)로 실행하며, U0의 Chaos Mesh와 대상 앱 위에서 돕니다. 이 스크립트는 에이전트 프로세스에 속하지 않으므로 평가 도구를 에이전트와 분리하는 원칙(ADR-003)을 U1에서도 지킵니다. ScenarioInjector 구성 요소와 평가 시도 기록은 U5에서 이 역할을 이어받아 만듭니다. 장애 종료 조건은 포함하지 않습니다(US7.2는 U4).

### U2 u2-analysis — 분석 완성

- **설명**: U1의 최소 분석을 완성합니다.
- **구성 요소**: SignalCollector, LlmGateway, SimilarCaseRetriever, CauseAnalyzer, IncidentLifecycleManager(장애 생성 규칙)
- **책임**: 지표, 로그, 배포 이력 수집과 누락 소스 표시. 원인 후보 상위 3개와 신뢰도 기준값 적용, 해결할 수 없는 장애는 조치 없음 표시. 민감 정보 마스킹 완성, 비용 상한, 시간 제한, 출력 형식 검증. 유사 사례 검색. IncidentLifecycleManager의 장애 생성 규칙(같은 서비스의 연관 알림 붙이기, 10분 중복 분석 방지)을 완성합니다. 런북 참조(Should)는 시간이 남으면 포함합니다.
- **구현 메모**: LLM 호출은 테스트에서 대체할 수 있어야 합니다. 검색 방식은 바꿔도 분석 구성 요소에 영향이 없어야 합니다. (ADR-004, ADR-005)

### U3 u3-approval-execution — 승인과 실행 완성

- **설명**: 사람이 결정하고 승인된 조치만 실행하는 경로를 완성합니다.
- **구성 요소**: SlackInterface, PermissionChecker, ActionExecutor, IncidentLifecycleManager(상태 전환, 실제 조치 기록, 승인 타이머)
- **책임**: 상태 라벨이 있는 장애 메시지, 자세히 보기, 후보별 결정, 승인 확인 화면과 값 수정 범위 검사, 낮은 신뢰도 화면, 거절과 값 수정. IncidentLifecycleManager의 상태 전환 표 전체와 전환 검증, 실제 조치 기록 처리, 승인 타이머(15분 재알림, 30분 무응답 만료)와 재시작 후 복원을 완성합니다. 승인 처리와 Decision 저장, 상태 원자 전환과 한 트랜잭션, 멱등한 쿠버네티스 조치 실행, 관찰값 기록, 거부된 시도의 감사 기록. 재시작 후 완료되지 않은 ExecutionRequest를 실제 상태와 비교해 확정.
- **구현 메모**: 승인 확인과 조치 실행 모듈(PermissionChecker, ActionExecutor의 승인 처리와 실행, IncidentLifecycleManager의 상태 전환 검증)에 라인 커버리지 80% 하한이 병합 조건으로 걸립니다. 무승인 실행, 범위 밖 실행, 승인과 실행 일치율 시나리오는 구현 전에 먼저 작성합니다. (ADR-001, ADR-009, ADR-010)

### U4 u4-recovery-closure — 복구 감시와 장애 종료 경로

- **설명**: 복구 판정과 장애 종료, 재시작 후 이어서 처리하는 경로를 완성합니다.
- **구성 요소**: RecoveryMonitor, IncidentLifecycleManager(복구 판정, 복구 타이머, 종료 조건)
- **책임**: 정상 범위 진입과 이탈 관찰, 3분 유지 확인과 10분 기한, 복구 실패와 지연 복구와 자동 회복 처리, 복구 타이머의 재시작 후 복원, 장애 종료와 기록 보관. (ADR-006, ADR-007)
- **구현 메모**: IncidentLifecycleManager는 U1에서 시작해 U2(장애 생성 규칙), U3(상태 전환과 승인 타이머), 이 Unit(복구와 종료)이 차례로 완성합니다. 복구 시간과 상태 표는 interaction-spec.md를 기준으로 테스트합니다.

### U5 u5-evaluation — 평가 도구와 보고서

- **설명**: 평가 회차를 운영하고 결과를 집계해 보고서를 만듭니다.
- **구성 요소**: ScenarioInjector, RoundRunner, ReportBuilder
- **책임**: 시나리오 4개의 주입과 정답 기록, 회차와 시도 운영, 기준 상태 복원, 무효 처리와 재주입, 표본 부족 판정. 정확도, 복구 시간, 통제 지표, 채택 비율, 비용 집계와 통과, 미달, 보류 판정. 보고서 Markdown과 그래프, 한 줄 요약 게시.
- **구현 메모**: 에이전트와 분리된 프로세스이며 장애 기록 저장소와 LlmGateway의 비용 기록은 읽기 전용입니다. 정답 판정은 평가 시도 기록으로 합니다. (ADR-003) U1의 수동 주입 스크립트(잘못된 이미지 태그 배포)가 하던 시나리오 (a) 주입을 ScenarioInjector가 이어받아 시나리오 4개로 넓힙니다.

### U6 u6-eks-demo-infra — EKS 시연 인프라

- **설명**: 시연 때 EKS에 배포하고 시연 후 삭제하는 인프라입니다.
- **경계**: Terraform 코드(terraform fmt와 validate 실행), 장애 기록 저장소용 RDS(PostgreSQL), 예산 알림(월 50달러 안), 시연 후 destroy. [Q6]
- **구성 요소**: 없음
- **구현 메모**: 서비스 코드가 없는 Unit이므로 해당하지 않는 Construction 단계는 생략하거나 간단히 처리합니다. EKS는 시연 때 수동으로 배포합니다.

## Assumptions & Open Questions

- U1의 크기는 XL입니다. 사람이 이 크기를 받아들였고, 줄이는 방안은 Functional Design에서 U1의 최소 범위를 좁히는 것입니다. U1에 반드시 포함하는 것과 제외하는 것은 U1 정의에 적었습니다.
- U0의 위험 확인에서 대상 앱 전환이나 Bedrock 호출 문제가 나오면 U1의 범위와 일정이 바뀔 수 있습니다. [Q8]
- 구현 순서는 이 문서가 정하지 않습니다. 한 Unit씩 만든다는 결정(Q5)은 Delivery Planning이 순서로 다룹니다. [Q5]
- [assumption] IncidentLifecycleManager를 U1, U2, U3, U4가 차례로 확장하므로 같은 구성 요소의 코드를 여러 Unit이 고칩니다. 한 Unit씩 만들면 충돌하지 않지만, 병렬로 만들면 같은 파일을 고칠 수 있어 Delivery Planning에서 확인해야 합니다.
- [assumption] U4의 복구 판정은 실행 완료 이벤트가 있어야 시험할 수 있는데, 이 이벤트의 최소판은 U1에 있습니다. U4가 U3의 실행 완성판 없이도 시험 가능한지는 Contract Design에서 확인합니다.
- [assumption] U6이 U0과 U1에 의존하는 것은 환경 구성과 컨테이너 이미지가 필요해서입니다. 시연에 평가 도구(U5)까지 배포할지는 Delivery Planning에서 정합니다.
- [assumption] 의존 문서의 통합 지점 표는 U3(SlackInterface의 요약 게시)를 U5가 쓰고 U3의 실행 완성판을 U4가 쓰는 것처럼 보이지만, U4와 U5에서 U3로 가는 간선은 없습니다. U1의 최소판으로 시험하고 U3의 완성판을 쓸지는 Contract Design에서 확인합니다.
- [assumption] 스토리 US7.3은 U4가 완성하고 U3이 승인 타이머의 재시작 후 복원 부분을 맡습니다. US1.1은 U1이 완성하고 U2가 10분 중복 분석 방지를 맡으며, 추적 파일의 대상은 완성하는 Unit(U1)입니다. 부분을 맡는 Unit의 몫은 각 Unit의 Functional Design에서 확인합니다.
