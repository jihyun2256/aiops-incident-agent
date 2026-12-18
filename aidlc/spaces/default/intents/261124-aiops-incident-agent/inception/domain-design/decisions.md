# Architecture Decisions

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md` (구성 요소 카탈로그)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (FR, NFR)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md` (US, AC)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/practices-discovery/team-practices.md` (Testing Posture: 승인 확인과 조치 실행 모듈 커버리지 80%)
- `domain-design-questions.md` Q1~Q6 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6]
- `[R-nn]`은 리뷰 단계에서 사람이 정한 결정이고 `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## ADR-001: 조치 실행을 별도 구성 요소(ActionExecutor)로 분리한다

- **Context**: 실행 권한은 분석 권한과 분리해야 하고(FR6.5), 하드 제약 세 가지(무승인 실행 0건, 범위 밖 실행 0건, 승인 내용과 실행 내용 일치율 100%)가 병합 조건이다. 승인자 권한 확인, 상태 재확인, 화이트리스트 검증, 실행에는 라인 커버리지 80% 하한이 걸린다. [Q1]
- **Decision**: ActionExecutor가 승인 처리(ADR-009), 화이트리스트와 허용 범위 검증, 중복 실행 방지, 실행을 모두 소유한다. 승인자 권한은 PermissionChecker(ADR-010)에 묻는다. 실행 전용 최소 권한을 쓴다.
- **Consequences**
  - 좋은 점: 하드 제약 검증이 한 구성 요소로 모인다. 분석 쪽 버그가 실행 권한에 닿지 않는다.
  - 나쁜 점: 상태 전환을 위해 IncidentLifecycleManager를 호출하므로 두 구성 요소의 계약을 정확히 정해야 한다. 승인자 권한 확인은 PermissionChecker(ADR-010)로, 상태 전환 검증은 IncidentLifecycleManager로 나뉘어 있어 승인 확인과 조치 실행 모듈의 라인 커버리지 80% 하한은 한 구성 요소에만 걸리지 않는다.
  - 커버리지 80% 하한 대상 구성 요소: PermissionChecker, ActionExecutor의 승인 처리와 실행, IncidentLifecycleManager의 상태 전환 검증. [R-11]
- **Alternatives Rejected**
  - 분석과 제안 구성 요소가 실행까지 맡는 안: 권한 분리와 커버리지 적용 범위가 흐려져 기각.

## ADR-002: 장애 기록과 감사 기록은 IncidentRecordStore 하나가 소유한다

- **Context**: 기록(알림, AI 추천, 사람의 선택, 실행 결과, 복구 시간)은 평가 집계, 유사 사례 검색, 감사 추적이 함께 읽는다(FR8.1, FR8.2). [Q2]
- **Decision**: IncidentRecordStore가 장애, 추천, 결정, 실행 결과, 실제 조치 기록, 복구 기록, 감사 기록 엔티티를 모두 소유하고 다른 구성 요소는 이를 통해서만 저장하고 읽는다. Timer와 RecoveryWatch처럼 재시작 후 복원할 상태도 이곳에 저장한다. 사람이 승인한 값의 유일한 출처는 Decision이고(ADR-009), ExecutionResult는 쿠버네티스에 실제 적용된 값을 관찰값으로 따로 가진다. [R-03]
- **Consequences**
  - 좋은 점: 한 장애의 기록이 갈라지지 않고 감사 추적이 한곳에서 된다. 평가 도구는 읽기 전용으로 접근할 수 있다. 승인값과 관찰값을 비교해 일치율을 검증할 수 있다.
  - 나쁜 점: 거의 모든 구성 요소가 이 구성 요소에 의존하므로 변경 영향이 크다. 저장소 계약은 안정적으로 유지해야 한다. 관찰값 기록은 승인값과 같은 정보의 의도적인 이중 기록이다.
- **Alternatives Rejected**
  - 구성 요소마다 자기 기록을 소유하는 안: 같은 장애의 기록이 흩어져 집계와 감사가 어려워 기각.
  - ExecutionRequest나 ExecutionResult에 승인값을 복사하는 안: 승인값의 출처가 여럿이 되어 일치율 기준이 모호해져 기각.

## ADR-003: 평가 도구를 에이전트와 분리하고 장애 기록은 읽기 전용으로 읽는다

- **Context**: 평가는 장애를 주입하고 기준 상태를 복원하며 결과를 집계한다(US2.1, US2.2, US8.1~US8.6). 에이전트가 자기 평가에 영향을 주면 결과를 믿을 수 없다. [Q3]
- **Decision**: ScenarioInjector, RoundRunner, ReportBuilder를 에이전트 쪽 구성 요소와 분리한다. 평가 도구가 소유하는 정답, 회차, 시도, 보고서 엔티티는 따로 두고 IncidentRecordStore와 LlmGateway의 비용 기록(LlmCallLog)은 읽기 전용으로만 읽는다. RoundRunner가 장애를 주입할 때 평가 시도 기록(시나리오, 정답 원인 유형, 정답 조치, 주입 시각)을 Attempt에 저장하고, ReportBuilder는 이 기록을 읽어 정답을 판정하므로 ScenarioInjector에 의존하지 않는다. [R-02] [R-03]
- **Consequences**
  - 좋은 점: 정답과 유효 여부 판정이 에이전트와 독립이다. 에이전트만 따로 배포해도 평가 도구는 그대로다. 정답 값의 출처가 평가 시도 기록 하나다.
  - 나쁜 점: 회차 종료 요약 게시를 위해 ReportBuilder가 SlackInterface를 호출한다. 구성 요소 수가 늘어난다. 읽기 전용 접근은 호출 규약으로 지켜야 한다.
- **Alternatives Rejected**
  - 평가 기능을 에이전트 안에 두는 안: 에이전트가 평가 입력에 영향을 줄 수 있어 기각.
  - ReportBuilder가 ScenarioInjector에서 정답을 직접 읽는 안: 평가 도구 안의 의존이 늘고 정답 출처가 둘이 되어 기각.

## ADR-004: 유사 사례 검색은 SimilarCaseRetriever로 분리한다

- **Context**: 개선은 모델 파인튜닝 없이 사례 축적과 검색 방식으로만 한다(범위). 검색 방식을 바꿔 가며 비교할 수 있어야 한다(FR3.2). [Q4]
- **Decision**: 같은 원인 유형의 해결된 사례를 찾는 일을 SimilarCaseRetriever가 맡고 IncidentRecordStore에서 읽기만 한다.
- **Consequences**
  - 좋은 점: 검색 방식 교체가 CauseAnalyzer와 저장소에 영향을 주지 않는다.
  - 나쁜 점: 작은 구성 요소가 하나 늘고 "해결된 기록"의 정의를 둘이 공유해야 한다.
- **Alternatives Rejected**
  - 저장소의 조회 기능으로 두는 안: 검색 방식 변경이 저장소 변경으로 번져 기각.

## ADR-005: 모든 LLM 호출은 LlmGateway를 통과한다

- **Context**: LLM에 보내는 모든 데이터는 마스킹해야 하고(FR4.1), 건당 0.5달러 비용 상한(FR3.5)과 호출 시간 제한(NFR4), 출력 형식 검증(FR3.4)이 모든 호출에 적용된다. 테스트에서 LLM을 대체할 수 있어야 한다(NFR9). [Q5]
- **Decision**: LlmGateway가 마스킹, 데이터와 지시 구분, 비용 집계와 상한, 시간 제한, 출력 형식 검증을 맡고 LLM으로 가는 유일한 경로가 된다. 평가 도구에는 비용 조회를 읽기 전용으로만 제공한다.
- **Consequences**
  - 좋은 점: "마스킹 없이 보내지 않는다"를 한 곳에서 검증한다. 테스트 대체가 한 곳이다.
  - 나쁜 점: 호출 경로가 하나뿐이라 이 구성 요소 장애가 모든 분석을 멈춘다.
- **Alternatives Rejected**
  - 분석 구성 요소가 직접 처리하는 안: 다른 호출 경로가 생기면 마스킹과 상한이 우회될 수 있어 기각.

## ADR-006: 장애 상태 전환, 타이머, 복구 판정은 IncidentLifecycleManager가 소유한다

- **Context**: 상태 라벨, 타이머(15분 재알림, 30분 만료, 실행 완료 후 10분 복구 기한, 3분 유지), 복구 판정이 여러 구성 요소에 흩어지면 규칙이 갈라진다. 재시작 후에도 저장된 시각으로 이어서 세야 한다(AC7.3.3). [Q6] [R-01]
- **Decision**: IncidentLifecycleManager가 상태 전환 규칙(버전 비교 원자 전환 포함), 15분, 30분, 10분 타이머, 3분 유지와 복구 판정(복구 확인, 복구 실패, 지연 복구, 자동 회복), 종료 판정을 한 곳에서 소유한다. 복구 판정은 RecoveryMonitor가 보내는 정상 범위 진입과 이탈 관찰 이벤트와 저장된 시각으로만 한다. 다른 구성 요소는 이벤트나 전환 요청으로만 상태를 바꾸고, 상태 변경은 이벤트로 내보내 호출 방향이 순환하지 않게 한다. 재시작하면 시작 시 장애 저장소에 저장된 Timer와 RecoveryWatch를 복원하고, 열린 RecoveryWatch마다 RecoveryMonitor에 현재 상태 보고를 요청해 이어서 계산한다. 이벤트는 발행자에서 구독자로 가고 종류별 발행자와 구독자는 components.md의 표에 정리했다. [R-09] [R-12]
- **Consequences**
  - 좋은 점: 규칙이 한곳에 있어 상태 표(interaction-spec.md)와 복구 판정을 그대로 테스트할 수 있다. 재시작 복원이 한 구성 요소 일이다. 타이머가 두 곳에서 계산되는 일이 없다.
  - 나쁜 점: 이 구성 요소가 커진다. 이벤트 전달 방식이 필요하고 이벤트 순서와 중복 처리를 설계해야 한다.
- **Alternatives Rejected**
  - 구성 요소마다 상태와 타이머를 관리하는 안: 상태 규칙이 갈라지고 재시작 후 복원이 어려워 기각.
  - RecoveryMonitor가 복구 판정과 타이머를 소유하는 안: 10분 기한과 3분 유지가 두 곳에서 계산되어 재시작 후 이어 계산이 모호해져 기각.

## ADR-007: RecoveryMonitor는 관찰 전용으로 분리를 유지한다

- **Context**: 알림 지표를 계속 읽어 정상 범위 진입과 이탈을 알아내는 일은 상태 규칙과 변경 이유가 다르다. 판정은 ADR-006에 따라 IncidentLifecycleManager에 있다. [R-01] [R-07]
- **Decision**: RecoveryMonitor는 SignalCollector로 알림 지표를 읽어 정상 범위 진입과 이탈을 관찰 이벤트로 IncidentLifecycleManager에 전달하는 일만 한다. 감시를 새로 등록하거나 에이전트가 재시작되면 상태 변화와 관계없이 현재 상태(정상 범위 안인지)를 한 번 보고한다. 재시작 때는 지표 저장소의 범위 조회로 꺼져 있던 구간을 확인해 실제 정상 범위 진입 시각을 찾아 보고하고, 조회가 불가능하면 재시작 후 처음 관찰한 시각을 진입 시각으로 보고해 3분 유지를 보수적으로 다시 세게 한다. 재시작 시 IncidentLifecycleManager가 열린 RecoveryWatch마다 이 보고를 요청한다. 10분 기한, 3분 유지, 복구 확인, 복구 실패, 지연 복구, 자동 회복은 판정하지 않고 상태나 기록도 쓰지 않으며 엔티티도 소유하지 않는다. [R-09]
- **Consequences**
  - 좋은 점: 지표 조회 방식(소스, 주기)을 복구 판정 규칙과 따로 바꾸고 테스트할 수 있다. 판정 규칙이 한 곳에만 있다.
  - 나쁜 점: 작은 구성 요소가 하나 늘고, 관찰 이벤트의 형식과 지연을 IncidentLifecycleManager와 맞춰야 한다. 보수적으로 다시 센 경우 복구 시간이 실제보다 길게 기록될 수 있다. 관찰 이벤트 유실 처리는 설계 단계에서 보완한다.
- **Alternatives Rejected**
  - RecoveryMonitor를 IncidentLifecycleManager와 합치는 안: 상태 규칙 구성 요소가 지표 조회까지 알게 되어 변경 이유가 섞여 기각. 관찰 전용으로는 별도 구성 요소로 유지하는 것이 사람의 결정이다.

## ADR-008: Slack과의 접점은 SlackInterface 하나로 모으고 명령 전달만 한다

- **Context**: 장애 메시지, 스레드, 모달, 버튼, 본인에게만 보이는 안내, 회차 요약 게시가 모두 Slack을 통한다(FR5.1~FR5.4, FR9.6). 질문으로 확인하지 않은 제 결정입니다. [assumption] 리뷰에서 SlackInterface는 Slack 이벤트를 명령으로 변환해 전달만 한다고 정했다. [R-04]
- **Decision**: SlackInterface가 Slack 호출과 메시지 참조(SlackMessageRef)를 소유하고 다른 구성 요소는 Slack을 직접 호출하지 않는다. 승인, 거절, 값 수정, 실제 조치 기록 같은 사람의 결정은 명령으로 바꿔 해당 구성 요소에 넘기기만 하며, 규칙 판단과 Decision 기록은 하지 않는다. 버튼 단계의 권한 검사는 PermissionChecker를 호출하는 이중 방어로만 한다.
- **Consequences**
  - 좋은 점: Slack 변경(API, 문구)이 한 구성 요소에 갇힌다. 규칙과 기록이 한곳(ActionExecutor, IncidentLifecycleManager)에만 있다.
  - 나쁜 점: 이 구성 요소가 여러 구성 요소를 호출해 호출 팬아웃이 크다. 명령 계약을 정확히 정해야 한다.
- **Alternatives Rejected**
  - 구성 요소마다 Slack을 직접 호출하는 안: 메시지 수정과 라벨 표시 규칙이 흩어져 기각.
  - SlackInterface가 Decision이나 실제 조치 기록을 직접 저장하는 안: 감사 기록 경로가 갈라져 기각.

## ADR-009: 승인 처리는 ActionExecutor의 도메인 서비스 한 곳에서 하고 Decision을 유일하게 쓴다

- **Context**: 승인, 거절, 값 수정의 Decision 기록 경로가 정해지지 않으면 감사 기록이 비는 경로가 생기고, 같은 승인이 동시에 두 번 오면 둘 다 실행될 수 있다(AC5.4.2). 승인-실행 일치율은 승인값의 단일 출처가 있어야 검증된다. [R-03] [R-04] [R-05]
- **Decision**: 승인 처리를 담당하는 도메인 서비스를 ActionExecutor 안에 한 곳으로 두고, 승인, 거절, 값 수정의 Decision(AI 추천값, 최종 승인값, 수정 여부)의 생성과 저장을 모두 이곳에서만 한다. 상태 전환은 IncidentLifecycleManager를 호출해 하되 Decision 저장과 같은 트랜잭션 안에서 처리한다(IncidentLifecycleManager는 Decision을 저장하지 않는다). 승인이면 Decision 저장, ExecutionRequest를 "대기" 상태로 저장(Decision ID가 멱등 키), [승인 대기]에서 [실행 중]으로의 버전 비교 원자 전환을 한 트랜잭션으로 처리하고 전환에 성공한 요청만 실행한다. 쿠버네티스 조치는 멱등하게 구현한다: 스케일 조정은 목표 replica 수 지정, 롤백은 대상 리비전 지정, 재시작은 Deployment의 재시작 주석 값에 Decision ID를 넣어 같은 값이 다시 적용돼도 재시작이 한 번만 일어나게 한다. 재시작 후에는 실행을 자동으로 다시 시도하지 않고, 완료되지 않은 ExecutionRequest가 있으면 쿠버네티스의 실제 상태를 조회해 Decision의 승인값과 비교한다. 이미 적용되어 있으면 "실행됨(관찰 확인)"으로 ExecutionResult를 기록하고 적용되지 않았으면 [실행 실패]로 전환해 "직접 대응 필요"를 안내한다. ExecutionRequest는 값을 복사하지 않고 Decision ID만 참조하며 진행 상태(대기, 전송, 완료)만 갖는다. 실행 결과(outcome)는 ExecutionResult에만 두며 쿠버네티스에 실제 적용된 값을 관찰값으로 기록해 승인-실행 일치율 검증에 쓴다. 권한 없음으로 거부된 시도도 감사 기록에 남긴다. [R-08] [R-10] [R-13]
- **Consequences**
  - 좋은 점: 승인, 거절, 값 수정의 감사 기록이 한 경로에서만 쓰여 비지 않는다. 동시에 두 번 오는 승인도 한 번만 실행된다. 일치율의 기준이 Decision(승인값)과 ExecutionResult(관찰값)로 분명하다.
  - 나쁜 점: 거절 기록이 "조치 실행기"에 있어 이름과 책임이 어긋나 보인다. 승인 처리를 별도 구성 요소로 나눌지는 이후 정할 수 있다. 상태 전환 트랜잭션은 IncidentLifecycleManager와 IncidentRecordStore의 계약에 걸린다.
- **Alternatives Rejected**
  - SlackInterface가 거절을 IncidentLifecycleManager에 전환 요청으로만 보내는 안: Decision이 기록되지 않는 경로가 생겨 기각.
  - 승인 처리를 별도 구성 요소로 두는 안: 이번에는 구성 요소 수를 늘리지 않기로 해 보류했고 [assumption] 이후 분리할 수 있다.

## ADR-010: 승인 허용 목록은 PermissionChecker가 단일 출처로 읽는다

- **Context**: 허용 목록 검사가 SlackInterface(버튼 단계)와 ActionExecutor(실행 직전)에 모두 있어 두 곳이 다른 목록을 읽으면 버튼은 열리는데 실행은 거절된다. [R-06]
- **Decision**: 승인 허용 목록은 설정 파일 하나를 단일 출처로 두고 PermissionChecker 한 구성 요소가 읽는다. SlackInterface와 ActionExecutor는 이중 방어로 모두 PermissionChecker를 호출한다. 실행 가능 여부의 최종 판단은 ActionExecutor에만 있다. 목록을 읽지 못하면 권한 없음으로 답한다.
- **Consequences**
  - 좋은 점: 두 검사가 같은 목록을 쓰고, 목록 변경이 한 곳이다. 목록을 읽지 못하면 실행하지 않는 쪽으로 실패한다.
  - 나쁜 점: 구성 요소가 하나 늘고 두 구성 요소가 호출한다. 목록 변경이 즉시 반영되는지는 설계 단계에서 정해야 한다.
- **Alternatives Rejected**
  - 각 구성 요소가 목록을 따로 읽는 안: 목록이 어긋날 수 있어 기각.

## Amendments from U1 Functional Design (2026-12-18)

U1 기능 설계에서 사람이 정한 내용으로 위 결정을 다음과 같이 고칩니다. 원문은 그대로 두고 이 절에 고친 내용만 적습니다. `[Q3]`, `[Q4]`, `[R-02]`는 `construction/u1-thin-slice/functional-design/`의 질문과 검토 번호입니다.

### ADR-009 수정: Decision 저장과 상태 전환의 트랜잭션 경계 [Q3] [R-02]

- **바뀐 문장**: "승인이면 Decision 저장, ExecutionRequest를 "대기" 상태로 저장, [승인 대기]에서 [실행 중]으로의 버전 비교 원자 전환을 한 트랜잭션으로 처리한다"를 다음으로 바꾼다. Decision은 에이전트 쪽 승인 처리 코드가 승인자가 허용 목록에 있는지 먼저 확인한 뒤에 승인자별로 저장한다. ExecutionRequest 저장과 상태 전환은 실행 서비스 쪽의 한 트랜잭션이다. 실행 서비스는 요청 본문이 아니라 저장소의 Decision과 승인자 권한을 다시 확인한다(이중 확인).
- **이유**: 계약 C3은 에이전트가 Decision을 먼저 저장하고 실행 서비스에는 Decision ID만 보내며, 실행 서비스가 자기 트랜잭션에서 전환과 ExecutionRequest 저장을 하도록 정했다. ADR-009의 한 트랜잭션과 어긋나서 U1 설계에서 C3 구조를 따르기로 했다.
- **결과**: Decision이 저장되었으나 전환이 없는 건이 생길 수 있다. 같은 승인자가 같은 Decision ID로 다시 요청하면 이어지고, 거부된 Decision은 기록으로 남으며 다른 허용 사용자의 승인은 새 Decision이 된다. 실행되는 것은 상태 전환을 통과한 한 건뿐이고 승인-실행 일치는 ExecutionRequest.decisionId가 가리키는 Decision을 기준으로 판정한다. Decision ID는 (장애, 승인 대기 전환 시각, 승인자)에서 결정적으로 만든다.
- **되돌리는 법**: 요청 본문에 승인값을 싣고 실행 서비스가 Decision 저장까지 한 트랜잭션으로 하는 안(기각한 대안)으로 돌아가려면 C3의 요청 본문과 `additionalProperties: false` 규칙을 함께 고쳐야 한다.

### 정상 범위의 요청량 기준 변경 (U1 Functional Design Q4) [Q4]

- **바뀐 값**: TargetAppHighErrorRate의 복구 판정에서 "정상" 조건의 요청량 기준을 초당 1건 이상에서 초당 0.5건 이상으로 바꾼다. 5xx 비율 0.01 이하 조건은 그대로다.
- **이유**: 알림 조건은 요청량 초당 0.5건 초과에서 발생한다. 정상 기준이 1건이면 0.5~1건 구간에서는 지표가 정상이어도 "판단 불가"가 되어 복구 확인이 되지 않는다. 사람이 U1 설계 검토 뒤에 기준을 0.5건으로 낮추도록 정했다.
- **영향**: 값은 설정 파일에 두므로 코드 변경 없이 되돌릴 수 있다. 첫 평가 회차(U5) 결과를 보고 조정한다.