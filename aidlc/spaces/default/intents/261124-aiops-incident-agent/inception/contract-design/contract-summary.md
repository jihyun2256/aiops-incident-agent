# Contract Summary

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (Unit 정의, 배포 모델). Unit은 `U0`~`U6`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work-dependency.md` (의존 간선과 통합 지점)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md` (구성 요소와 엔티티 소유). 구성 요소는 이름으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (FR, NFR). `FR<n>.<m>`, `NFR<n>`으로 인용합니다.
- `contract-design-questions.md` Q1~Q8 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6] [Q7] [Q8]
- `ADR-nnn`, `R-nn`은 Domain Design에서 정한 결정입니다. `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

Unit 경계와 시스템 바깥 경계의 계약만 정합니다. Unit 안 구성 요소끼리의 호출은 Functional Design이 정합니다. 계약 번호는 `C1`~`C8`입니다. 장애 기록 저장소는 클러스터 안의 PostgreSQL(pgvector 포함, EKS 시연에서는 RDS)이며, 여러 프로세스가 같은 저장소를 쓰므로 저장소 스키마 자체가 계약입니다. (`unit-of-work.md` 배포 모델)

## Contracts

| # | Provider Unit | Consumer | Mechanism | Owner |
|---|---------------|----------|-----------|-------|
| C1 | U1 (공유 Python 패키지) | U2, U3, U4, U5, 실행 서비스 | 공유 스키마 (데이터 모양, 상태 전환 표, 이벤트) | U1 |
| C2 | U1 (장애 기록 저장소, PostgreSQL) | U2, U3, U4, 실행 서비스 | 공유 DB 스키마와 버전 비교 갱신 | U1 |
| C3 | 실행 서비스 (U1 최소판, U3 완성판) | 에이전트 프로세스 | 동기 HTTP (OpenAPI), 클러스터 내부 | U3 |
| C4 | U1 (읽기 전용 조회 뷰) | U5 | 읽기 전용 DB 계정의 조회 전용 뷰 | U1 |
| C5 | 에이전트 프로세스 (SlackInterface, U3) | U5 | 내부 HTTP API (OpenAPI), 클러스터 내부 | U3 |
| C6 | 에이전트 프로세스 | External: 알림 발생원 | HTTP 웹훅 (OpenAPI), 클러스터 내부 | U1 |
| C7 | 에이전트 프로세스 | External: Slack | Socket Mode (AsyncAPI) | U1 (최소판), U3 (완성판) |
| C8 | 실행 서비스 | 에이전트 프로세스 | 저장소 상태 조회 (공유 스키마, 2초 조회) | U1 |

## Per-contract specs

### C1. 공유 데이터 모양, 상태 전환 표, 이벤트 (U1 → U2, U3, U4, U5, 실행 서비스)

U1이 별도 Python 패키지로 만들고 이후 Unit과 실행 서비스가 같은 코드를 씁니다. [Q1] 엔티티의 소유 구성 요소와 속성 이름은 `components.md`를 따르며, 타입과 제약은 Functional Design이 정합니다. 이벤트는 에이전트 프로세스 안에서만 전달하고 저장소에 먼저 쓰지 않습니다(outbox 없음). [Q4]

```yaml shared-schema
package: aiops-shared            # U1이 소유하는 공유 Python 패키지
contract_version: "1"            # 계약을 바꿀 때 올리는 번호 [Q6]
entities:                        # 소유 구성 요소는 components.md
  - {name: Incident, attributes: [incidentId, serviceName, alertRule, status, version, openedAt, pendingSince, closedAt, closeReason]}
  - {name: Recommendation, attributes: [recommendationId, incidentId, candidates, recommendedAction, similarCaseIds, missingSources]}
  - {name: Decision, attributes: [decisionId, incidentId, kind, actionType, target, decidedBy, decidedAt, aiValue, finalValue, modified]}
  - {name: ExecutionRequest, attributes: [requestId, incidentId, decisionId, requestedAt, progress]}   # progress = 대기, 전송, 완료
  - {name: ExecutionResult, attributes: [resultId, incidentId, decisionId, actionType, target, observedValue, outcome, failureReason, completedAt]}
  - {name: RecoveryRecord, attributes: [recoveryId, incidentId, normalEnteredAt, confirmedAt, recoveryTime, outcome]}
  - {name: Timer, attributes: [timerId, incidentId, kind, anchorTime, dueAt, status]}
  - {name: RecoveryWatch, attributes: [watchId, incidentId, executionCompletedAt, normalEnteredAt, holdStartedAt, outcome]}
state_transitions:
  table: 상태 전환 표와 전환 검증 코드는 이 패키지에 한 벌만 둔다. 전환 표의 내용은 interaction-spec.md를 따른다.
  writers: [에이전트 프로세스, 실행 서비스]     # 둘 다 같은 코드로 쓴다 [Q1]
  guard: Incident.version 비교 (기대 버전이 다르면 전환을 거절한다)
events:                          # 에이전트 프로세스 안에서만 전달 [Q4]
  - {name: IncidentCreated, from: IncidentLifecycleManager, to: CauseAnalyzer}
  - {name: IncidentStatusChanged, from: IncidentLifecycleManager, to: SlackInterface}
  - {name: ReminderDue, from: IncidentLifecycleManager, to: SlackInterface}
  - {name: RecoveryWatchStarted, from: IncidentLifecycleManager, to: RecoveryMonitor}
  - {name: RecoveryStateRequested, from: IncidentLifecycleManager, to: RecoveryMonitor}
  - {name: RecoveryObserved, from: RecoveryMonitor, to: IncidentLifecycleManager}
event_rules:
  - 구독자는 같은 이벤트를 다시 받아도 안전하게 처리한다 (같은 결과를 한 번만 만든다).
  - 이벤트가 사라져도 저장소의 장애 상태에서 처리를 다시 만들 수 있어야 한다 (아래 재시작 처리 표).
```

**재시작 처리 표.** 에이전트가 재시작하면 저장소의 열린 장애를 읽어 상태별로 다음 처리를 다시 만듭니다. [Q4]

| 장애 상태 | 재시작 때 다시 만드는 처리 |
|-----------|----------------------------|
| `[분석 중]` | 재분석하거나, 분석 실패로 전환한다 (둘 중 어느 쪽인지는 Functional Design이 정한다) |
| `[분석 실패]` | 새 처리 없음. 실제 조치 기록 입력을 받을 수 있는 상태로 둔다 (FR5.4) |
| `[승인 대기]` | 저장된 전환 시각 기준으로 15분 재알림과 30분 무응답 만료 타이머를 복원한다. 꺼져 있는 동안 만료 시각이 지났으면 재시작 직후 만료 처리한다 (FR5.7, FR5.8) |
| `[실행 중]` | 쿠버네티스의 실제 상태를 조회해 승인값과 비교한다(R-08 방식). 이미 적용되어 있으면 "실행됨(관찰 확인)"으로 ExecutionResult를 기록하고, 적용되지 않았으면 `[실행 실패]`로 전환한다. 실행을 자동으로 다시 시도하지 않는다 |
| `[복구 확인]` (복구 감시 중) | 열린 RecoveryWatch를 복원하고 RecoveryStateRequested로 RecoveryMonitor에 현재 상태 보고를 요청한다(R-09 방식). 실행 완료 시각부터 10분 기한을 이어서 계산한다 |
| `[실행 실패]`, `[거절됨]`, `[복구 실패]`, `[무응답 만료]` | 새 처리 없음. 실제 조치 기록 저장이나 지표 정상 범위 3분 유지로 닫히는 조건을 다시 판정한다 (FR5.8, FR7.3, FR8.4) |
| `[자동 회복]` | 종료 조건을 다시 판정한다 |

### C2. 장애 기록 저장소 스키마와 버전 비교 (U1 → U2, U3, U4, 실행 서비스)

```yaml shared-schema
store: PostgreSQL (pgvector 포함)   # 로컬은 경량 설정, EKS 시연은 RDS
access:
  - {principal: 에이전트 프로세스, mode: read-write}
  - {principal: 실행 서비스, mode: read-write}   # 실행 전용 최소 권한 ServiceAccount와 별개의 DB 접근 권한
  - {principal: 평가 도구, mode: read-only, via: C4}
concurrency:
  incident_update: Incident.version 비교 갱신 (기대 버전이 맞을 때만 쓴다)
  idempotency_key: Decision.decisionId   # 같은 승인의 중복 실행을 막는다
time: 모든 시각은 하나의 기준 시간대로 저장한다 (NFR8)
retention: 평가 기간 동안 장애 기록과 감사 기록을 삭제하지 않는다 (FR8.3)
```

### C3. 에이전트 → 실행 서비스 요청 (U3 소유, U1 최소판)

본문은 Decision ID뿐입니다. 실행 서비스는 Decision과 승인자 권한(PermissionChecker)을 저장소에서 직접 다시 확인하고, 자기 트랜잭션 안에서 장애 버전 비교로 `[승인 대기]`에서 `[실행 중]`으로 전환하며 ExecutionRequest("대기")를 함께 저장합니다. 전환에 성공한 요청만 실행합니다. [Q1] [Q2] 엔드포인트는 클러스터 내부에서만 접근할 수 있습니다. [Q2]

```yaml openapi
openapi: 3.0.3
info: {title: Execution Service Internal API, version: "1"}
paths:
  /executions:
    post:
      summary: 승인된 Decision의 실행을 요청한다 (멱등 키는 decisionId)
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [decisionId]
              properties:
                decisionId: {type: string}
              additionalProperties: false   # 승인값을 본문에 싣지 않는다
      responses:
        "202": {description: 접수됨. 실행 결과는 ExecutionResult로 확인한다}
        "200": {description: 같은 decisionId가 이미 접수됨 (중복 요청, 다시 실행하지 않는다)}
        "403": {description: 승인자가 허용 목록에 없음. 거부된 시도를 AuditEntry로 기록한다}
        "404": {description: 저장소에 해당 Decision이 없음}
        "409": {description: 장애 상태가 이미 바뀜 또는 버전 불일치. 실행하지 않는다}
        "5XX": {description: 확인할 수 없음. 호출자는 아래 재시도 규칙을 따른다}
```

### C4. 읽기 전용 조회 뷰 (U1 소유, U5가 사용)

```yaml shared-schema
access: 읽기 전용 DB 계정   # 쓰기 권한 없음 (ADR-003) [Q5]
views:
  - {name: incident_view, from: Incident}
  - {name: recommendation_view, from: Recommendation}
  - {name: decision_view, from: Decision}
  - {name: execution_result_view, from: ExecutionResult}
  - {name: recovery_record_view, from: RecoveryRecord}
  - {name: audit_entry_view, from: AuditEntry}
  - {name: llm_call_log_view, from: LlmCallLog}   # 회차 비용 집계용 [assumption]
rules:
  - 뷰의 컬럼 이름은 C1의 속성 이름과 같다. 컬럼 삭제나 뜻 변경은 C1과 같은 규칙으로 바꾼다.
  - 평가 시도 기록(Attempt 등)은 U5가 소유하며 이 뷰에 포함하지 않는다.
```

### C5. 한 줄 요약 게시 API (U3 소유, U5가 호출)

```yaml openapi
openapi: 3.0.3
info: {title: Agent Internal Posting API, version: "1"}
paths:
  /internal/round-summaries:
    post:
      summary: 회차 종료 한 줄 요약을 장애 채널에 게시한다
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [roundId, summaryLine]
              properties:
                roundId: {type: string}
                summaryLine: {type: string}
      responses:
        "202": {description: 게시 요청을 접수함}
        "200": {description: 같은 roundId가 이미 게시됨 (중복 게시하지 않는다)}
        "5XX": {description: 게시 실패. 호출자는 실패로 기록하고 보고서 생성은 계속한다}
```

### C6. 알림 수신 웹훅 (External: 알림 발생원 → 에이전트, U1 소유)

```yaml openapi
openapi: 3.0.3
info: {title: Agent Alert Webhook, version: "1"}
paths:
  /webhooks/alerts:
    post:
      summary: 지표 알림을 받아 장애 생성 흐름을 시작한다
      description: 클러스터 내부에서만 접근할 수 있고 공개 엔드포인트를 두지 않는다. [Q3]
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [serviceName, alertRule, firedAt]
              properties:
                serviceName: {type: string}
                alertRule: {type: string}
                firedAt: {type: string, format: date-time}
              additionalProperties: true   # 모르는 필드는 무시한다
      responses:
        "202": {description: 접수함. 분석은 비동기로 이어 간다}
        "400": {description: 필수 필드 누락}
```

### C7. Slack 이벤트 (External: Slack → 에이전트, U1 최소판, U3 완성판)

```yaml asyncapi
asyncapi: 2.6.0
info: {title: Slack Socket Mode Events, version: "1"}
channels:
  slack/interactions:
    subscribe:
      summary: 버튼, 모달, 메시지 이벤트를 에이전트가 먼저 연결한 Socket Mode로 받는다 [Q3]
      message:
        name: SlackInteraction
        payload:
          type: object
          properties:
            type: {type: string}      # 버튼, 모달 제출, 메시지 이벤트
            userId: {type: string}    # 허용 목록 검사 대상
            incidentId: {type: string}
x-rules:
  ack: 상호작용 이벤트는 3초 안에 즉시 응답(ack)하고 실제 처리는 비동기로 이어 간다 [Q3]
  retry: Slack 호출은 5초 제한 시간, 1회 재시도 [Q7]
```

### C8. 저장소 변경 감지 (실행 서비스 → 에이전트)

실행 서비스가 쓴 전환(승인 전환, 실행 완료, 실행 실패)은 이벤트로 오지 않고, 에이전트가 저장소를 조회해 알게 됩니다. [Q8]

```yaml shared-schema
mechanism: 에이전트가 저장소를 2초 주기로 조회한다 [Q8]
scope: 열려 있는 장애 중, 마지막으로 확인한 Incident.version보다 바뀐 건만 대상으로 한다 [Q8]
on_change: 바뀐 전환을 보고 에이전트 프로세스 안에서 IncidentStatusChanged, RecoveryWatchStarted 같은 이벤트를 만든다
rules:
  - 같은 전환을 두 번 보아도 안전하게 처리한다 (마지막으로 확인한 버전으로 거른다).
  - 복구 기한 10분은 에이전트가 조회로 발견한 시각이 아니라, 실행 서비스가 저장소에 기록한 실행 완료 시각(ExecutionResult.completedAt)부터 계산한다. [Q8]
  - 재시작 처리 표(C1)와 같은 "저장소 상태 기준" 방식이므로 에이전트 시작 직후의 첫 조회는 모든 열린 장애를 대상으로 한다 [assumption]
```

## 경계에서의 실패, 제한 시간, 재시도

| 호출 | 제한 시간 | 재시도 | 확인되지 않을 때 |
|------|-----------|--------|------------------|
| LLM 호출 | 20초 | 알림 후 1분 이내 도착 목표 안에 남은 시간이 있을 때만 1회 | 해당 분석만 `[분석 실패]` 처리 |
| Slack 호출 | 5초 | 1회 | 해당 표시만 실패로 처리하고 다른 장애 처리는 계속 |
| 쿠버네티스 API 호출 | 10초 | Functional Design에서 정한다 | 실행하지 않는다 (NFR3) |
| 에이전트 → 실행 서비스 요청 (C3) | 10초 | 같은 요청을 최대 2번 더 보낸다 (Decision ID가 멱등 키) | 저장소의 ExecutionRequest 상태와 쿠버네티스 실제 상태를 확인(R-08 방식)하고, 그래도 알 수 없을 때만 "직접 대응 필요"로 안내한다. 응답을 못 받았다고 실행되지 않은 것은 아니기 때문이다 |

값은 Functional Design에서 조정할 수 있습니다. [Q7] 승인, 권한, 상태, 외부 서비스 응답 중 하나라도 확인되지 않으면 실행하지 않습니다. (NFR3, NFR4)

## Contract ownership rules

- **소유**: 공유 데이터 모양, 이벤트, 상태 전환 표(C1), 저장소 스키마(C2), 조회 뷰(C4), 알림 웹훅(C6), Slack 이벤트(C7), 저장소 변경 감지(C8)는 U1이 소유합니다. 에이전트와 실행 서비스 요청(C3), 한 줄 요약 게시 API(C5)는 U3이 소유합니다. [Q6]
- **변경 절차**: 한 저장소 안에서 PR로 바꿉니다. 소유 Unit이 바꾸고, 소비 Unit도 같은 PR에서 맞춥니다. [Q6]
- **추가 변경**: 필드를 더하는 변경은 소비자가 모르는 필드를 무시하면 안전하므로 바로 허용합니다. [Q6]
- **breaking 변경**: 필드 삭제나 뜻 변경은 소유 Unit과 소비 Unit을 모두 고치는 같은 PR에서만 허용합니다. [Q6]
- **버전**: 공유 패키지(C1)에 버전 번호를 붙이고, 계약을 바꿀 때 `contract_version`을 올립니다. 이전 버전을 따로 유지하지 않습니다. [Q6]
- **테스트**: 무승인 실행 0건, 범위 밖 실행 0건, 승인과 실행 일치율 100% 시나리오는 C3과 C1의 상태 전환 규칙을 대상으로 구현 전에 먼저 작성합니다. (NFR2, NFR9)

## Open questions

| Contract | Question | Blocks |
|----------|----------|--------|
| C3, C1 | 실행 서비스는 요청의 공유 토큰(Kubernetes Secret에 저장)을 확인합니다. 이 조건은 NFR Requirements(U0)에서 정했고 계약 C3 본문에는 아직 없습니다. 실행 서비스 최소판이 U1에서 먼저 만들어지므로 U1 설계에서 C3에 반영하고 U1의 최소판부터 토큰을 확인합니다. | U1 |
| C3, C1 | ADR-009는 승인 처리 한 트랜잭션에 Decision 저장, ExecutionRequest 저장, 상태 전환을 함께 묶었습니다. 이번 결정에서는 Decision을 저장소에서 다시 확인한 뒤(Q2) 실행 서비스가 자기 트랜잭션에서 상태 전환과 ExecutionRequest 저장을 합니다(Q1). 그러면 Decision 저장과 전환 사이에 별도 트랜잭션이 생기고, Decision이 저장되었는데 전환이 일어나지 않은 상태(요청 실패)는 같은 Decision ID의 재요청이나 30분 무응답 만료로 처리합니다. ADR-009를 이 구조로 고쳐 적어야 하는지 확인이 필요합니다. [assumption] | U1, U3 |
| C5 | U5의 한 줄 요약 게시 API(C5)는 U3 소유이지만 U5는 U3에 의존하지 않습니다. U5는 계약에 맞는 대체 서버로 시험하고 U1의 최소 SlackInterface가 같은 계약을 제공하는지는 U1 Functional Design에서 확인해야 합니다. [assumption] | U5 |
| C8 | U4의 복구 판정은 실행 완료 전환이 있어야 시험할 수 있습니다. 이 전환의 모양은 C1에 있고 변경 감지는 C8이라 U3의 완성판 없이 U1의 최소 실행 서비스로 시험할 수 있다고 봅니다. [assumption] | U4 |
| C6 | 알림 발생원의 실제 알림 형식(필드 이름과 라벨)은 U0이 고르는 관측 구성에 달려 있어 아직 정하지 않았습니다. 이 계약의 필드는 장애 생성에 필요한 최소 모양이고, 알림 형식 변환 방법은 U1 Functional Design에서 정합니다. [assumption] | U1 |
| C4 | LlmCallLog(비용 기록)를 장애 기록 저장소와 같은 PostgreSQL에 둔다고 가정했습니다. 별도 저장소를 쓰면 C4의 `llm_call_log_view`를 다시 정해야 합니다. [assumption] | U5 |

## Assumptions & Open Questions

- 위 Open questions 표의 항목은 모두 사람이 아직 확정하지 않은 가정입니다.
- 쿠버네티스 API 호출의 재시도 횟수는 Functional Design에서 정합니다. [Q7]
- 에이전트 시작 직후 첫 조회가 모든 열린 장애를 대상으로 한다는 점(C8)은 이 단계에서 가정했으며, 재시작 처리 표와 함께 Functional Design에서 확인합니다. [assumption]
