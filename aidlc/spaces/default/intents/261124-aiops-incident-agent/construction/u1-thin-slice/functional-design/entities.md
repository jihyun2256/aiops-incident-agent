# Entities: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md` (엔티티 소유와 속성 이름). 엔티티의 소유 구성 요소와 속성 이름은 이 문서를 따르고, 이 문서는 타입과 제약을 정합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C1 공유 스키마, C2 저장소 스키마)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (U1 최소판의 범위)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (FR, NFR)
- `functional-design-questions.md` Q1~Q6 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

U1이 만들거나 쓰는 엔티티의 모양입니다. 타입은 기술에 묶이지 않은 논리 타입입니다. `timestamp`는 UTC 기준의 시각(instant)이고, `text`는 길이 한도를 지정한 문자열입니다. U1이 쓰지 않는 엔티티(ActualActionRecord, 평가 도구의 엔티티)는 적지 않았고, 공유 스키마(C1)에 이미 정의되어 있으나 U1에서 쓰지 않는 Timer는 끝에 표시했습니다. 공유 데이터 모양은 U1의 별도 Python 패키지(`aiops-shared`)가 소유합니다 (C1).

## 엔티티 모델

```yaml
entities:
  - name: Incident
    owner: IncidentRecordStore
    description: 알림 하나로 시작해 닫힐 때까지 추적하는 장애 한 건. 같은 서비스와 알림 규칙으로 동시에 열린 장애는 하나뿐이다.
    attributes:
      - {name: incidentId, type: "string (INC-{4자리 이상 숫자})", required: true, unique: true, constraints: "저장소의 단조 증가 번호로 만든다. 번호가 건너뛰어도 된다. 한 번 부여한 번호는 바꾸지 않는다"}
      - {name: serviceName, type: "string (1~63자)", required: true, constraints: "알림의 serviceName 라벨 그대로. 대상 앱 Deployment 이름과 같다"}
      - {name: alertRule, type: "string (1~100자)", required: true, constraints: "알림의 alertRule 라벨 그대로"}
      - {name: alertFiredAt, type: timestamp, required: true, constraints: "알림의 startsAt. 복구 시간 계산의 시작점. 장애 생성 시각(openedAt)보다 늦을 수 없다. [assumption]"}
      - {name: status, type: enum, required: true, allowed_values: ["분석 중", "분석 실패", "직접 대응 필요", "승인 대기", "실행 중", "복구 확인", "실행 실패", "복구 실패"], default: "분석 중", constraints: "표에 없는 전환은 거절한다. 닫힘은 상태가 아니라 closedAt 값이다. 닫힌 장애의 status는 닫힐 때의 마지막 값을 유지한다"}
      - {name: version, type: integer, required: true, default: 1, constraints: "전환과 갱신마다 1씩 올리고, 기대 버전이 다르면 쓰지 않는다. 상태가 바뀌지 않는 기록(실행 결과 저장)도 같은 트랜잭션에서 version을 올려 에이전트가 저장소 조회로 발견하게 한다 (BR5.12, BR8.3)"}
      - {name: openedAt, type: timestamp, required: true}
      - {name: pendingSince, type: timestamp, required: false, constraints: "[승인 대기]로 바뀐 시각. [승인 대기]일 때만 값이 있다. U3의 15분 재알림과 30분 만료의 기준"}
      - {name: closedAt, type: timestamp, required: false, constraints: "값이 있으면 닫힌 장애. closedAt가 있으면 closeReason도 있어야 한다. 닫은 뒤에는 바꾸지 않는다"}
      - {name: closeReason, type: enum, required: false, allowed_values: [recovered_after_action, natural_recovery, manual_reset], constraints: "U3 이후에 actual_action_recorded가 더해진다. 값을 더하는 변경은 소비자가 모르는 값을 무시하면 안전하다 (C1 추가 변경 규칙)"}
    constraints:
      - "closedAt가 비어 있는 행 중 (serviceName, alertRule)이 같은 것은 하나뿐이다 (BR1.5)."
      - "closedAt가 있는 장애는 어떤 속성도 바꾸지 않는다. 감사 기록은 AuditEntry에 더한다."
      - "closeReason이 recovered_after_action이면 status는 복구 확인이다."
    relationships:
      - {to: Recommendation, cardinality: "1 : 0..1", direction: "Incident가 Recommendation을 가진다 (U1은 장애당 분석 한 번)"}
      - {to: Decision, cardinality: "1 : 0..*", direction: "승인자별 승인 한 건 (BR5.4). 실행되는 것은 한 건뿐 (BR5.10)"}
      - {to: ExecutionRequest, cardinality: "1 : 0..1", direction: "승인 한 건당 실행 요청 한 건"}
      - {to: ExecutionResult, cardinality: "1 : 0..1"}
      - {to: RecoveryWatch, cardinality: "1 : 0..*", direction: "복구 감시 목적(post_execution, natural_recovery)마다 열린 것은 하나"}
      - {to: RecoveryRecord, cardinality: "1 : 0..1"}
      - {to: AuditEntry, cardinality: "1 : 0..*"}
      - {to: SignalSnapshot, cardinality: "1 : 0..1"}
      - {to: AnalysisRun, cardinality: "1 : 0..1"}
      - {to: LlmCallLog, cardinality: "1 : 0..*"}
      - {to: SlackMessageRef, cardinality: "1 : 0..1"}

  - name: Recommendation
    owner: IncidentRecordStore
    description: 분석이 만든 AI 추천. 후보 3개와 1순위 후보의 추천 조치를 담는다.
    attributes:
      - {name: recommendationId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId, constraints: "장애당 하나 (U1)"}
      - {name: candidates, type: "list of Candidate (정확히 3개)", required: true, constraints: "순위(rank) 1, 2, 3이 한 번씩. 신뢰도가 높은 순서"}
      - {name: recommendedAction, type: "Action 또는 없음", required: true, constraints: "1순위 후보의 조치. 롤백이 아니면 없음 (BR3.5)"}
      - {name: lowConfidence, type: boolean, required: true, constraints: "분석 시점의 기준값(BR4.1)으로 계산해 저장한다. 기준값을 나중에 바꿔도 저장된 값은 바뀌지 않는다. [assumption]"}
      - {name: similarCaseIds, type: "list of string", required: true, default: "[]", constraints: "U1은 유사 사례를 검색하지 않으므로 항상 빈 목록. U2가 채운다"}
      - {name: missingSources, type: "list of enum", required: true, default: "[]", allowed_values: [metrics, logs, deployments]}
    value_objects:
      - name: Candidate
        attributes:
          - {name: rank, type: "integer (1~3)", required: true}
          - {name: causeType, type: enum, required: true, allowed_values: ["잘못된 배포", "응답 없는 프로세스", "트래픽 급증", "외부 의존 서비스 지연", "기타"], constraints: "고정 목록 (FR2.2, FR3.1)"}
          - {name: description, type: "text (최대 500자)", required: true}
          - {name: evidence, type: "list of text (1개 이상, 항목당 최대 300자)", required: true, constraints: "근거는 수집한 소스(지표, 로그, 배포 이력) 중 무엇에서 왔는지 표시한다"}
          - {name: confidence, type: "integer (0~100, 백분율)", required: true}
      - name: Action
        attributes:
          - {name: actionType, type: enum, required: true, allowed_values: [rollback, restart, scale]}
          - {name: target, type: "string (Deployment 이름)", required: true}
          - {name: value, type: "롤백은 {templateId, revision}, scale은 정수, restart는 없음", required: false, constraints: "rollback이면 templateId는 대상 리비전의 파드 템플릿 식별자(승인과 실행 일치를 비교하는 값), revision은 사람에게 보여 주는 리비전 번호(비교에 쓰지 않는다). scale이면 목표 replica 수 1~5, restart면 없음. 쿠버네티스는 롤백하면 새 리비전 번호를 만들기 때문에 번호로 일치를 비교하지 않는다"}
    constraints:
      - "후보 신뢰도는 rank가 작을수록 크거나 같다."
      - "추천 조치의 target과 value는 시스템이 채운 값이다 (BR3.4). LLM 출력의 값은 쓰지 않는다."

  - name: Decision
    owner: IncidentRecordStore
    description: 사람이 승인한 값의 유일한 출처 (ADR-002, ADR-009). U1은 승인만 기록한다.
    attributes:
      - {name: decisionId, type: string, required: true, unique: true, constraints: "실행 서비스의 멱등 키. (incidentId, pendingSince, decidedBy)에서 결정적으로 만든다. 같은 사람이 같은 [승인 대기]에서 다시 눌러도 같은 키가 나오고, 다른 허용 사용자가 누르면 다른 키가 나온다 (BR5.4)"}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId}
      - {name: kind, type: enum, required: true, allowed_values: [approve], constraints: "U3가 reject를 더한다"}
      - {name: candidateRank, type: "integer", required: true, allowed_values: [1], constraints: "승인한 후보의 순위. U1은 1만 허용한다 (Q2). 새 속성이다. U3가 2, 3을 허용한다 [Q2]"}
      - {name: causeType, type: enum, required: true, constraints: "승인한 후보의 원인 유형. Recommendation의 해당 후보 값과 같아야 한다. 새 속성이다 [Q2]"}
      - {name: actionType, type: enum, required: true, allowed_values: [rollback, restart, scale], constraints: "화이트리스트 종류. restart와 scale은 실행 단계에서 U1 미지원으로 거부한다 (BR5.8)"}
      - {name: target, type: string, required: true}
      - {name: decidedBy, type: "string (Slack 사용자 ID)", required: true, constraints: "허용 목록 확인을 통과한 실제 승인자이며 불투명한 문자열로 다룬다 (대소문자와 길이를 바꾸지 않는다). 다른 사람의 Decision을 재사용해 승인자가 바뀌지 않는다 (BR5.4)"}
      - {name: decidedAt, type: timestamp, required: true}
      - {name: aiValue, type: "Action 값", required: true, constraints: "AI 추천값. 추천 시점의 값"}
      - {name: finalValue, type: "Action 값", required: true, constraints: "사람이 승인한 최종 값. U1은 값 수정이 없어 aiValue와 같다"}
      - {name: modified, type: boolean, required: true, default: false, constraints: "U1은 항상 false"}
    constraints:
      - "같은 (incidentId, pendingSince, decidedBy)의 Decision은 하나뿐이다. 같은 사람이 같은 [승인 대기]에서 다시 누르면 새 Decision을 만들지 않고 기존 Decision을 쓴다. 다른 허용 사용자가 누르면 그 사람의 decidedBy로 새 Decision이 만들어진다 (BR5.4). 허용 목록에 없는 사용자의 클릭은 Decision을 만들지 않는다 (BR5.1)."
      - "한 장애에서 같은 [승인 대기]에 Decision이 여러 건 있어도 실행되는 것은 한 건뿐이다. 상태 전환(T5)을 통과한 요청만 실행되고 ExecutionRequest.decisionId가 실행된 Decision을 가리킨다 (BR5.10). 승인-실행 일치는 이 Decision을 기준으로 판정한다 (BR5.12)."
      - "finalValue는 해당 장애 Recommendation의 1순위 recommendedAction과 같아야 한다 (BR5.9)."
      - "저장한 Decision은 바꾸거나 지우지 않는다. 실행 서비스가 거부한 Decision도 기록으로 남는다."

  - name: ExecutionRequest
    owner: ActionExecutor
    description: 승인된 Decision 하나의 실행 한 번. 값을 복사하지 않고 Decision을 참조하며 진행 상태만 가진다.
    attributes:
      - {name: requestId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId}
      - {name: decisionId, type: string, required: true, unique: true, references: Decision.decisionId, constraints: "멱등 키. 같은 Decision의 요청은 하나뿐이다"}
      - {name: requestedAt, type: timestamp, required: true}
      - {name: progress, type: enum, required: true, allowed_values: ["대기", "전송", "완료"], default: "대기", constraints: "대기에서 전송, 전송에서 완료 순서로만 바뀐다"}
    constraints:
      - "ExecutionRequest는 [승인 대기]에서 [실행 중]으로 전환하는 같은 트랜잭션에서 저장한다 (BR5.10)."
      - "실행 결과는 ExecutionResult에만 둔다."

  - name: ExecutionResult
    owner: IncidentRecordStore
    description: 쿠버네티스에 실제 적용된 값을 관찰해 기록한 실행 결과. 승인-실행 일치 검증에 쓴다.
    attributes:
      - {name: resultId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId}
      - {name: decisionId, type: string, required: true, unique: true, references: Decision.decisionId}
      - {name: actionType, type: enum, required: true, allowed_values: [rollback, restart, scale]}
      - {name: target, type: string, required: true}
      - {name: observedValue, type: "Action 값 또는 없음", required: false, constraints: "관찰하지 못했으면 없음. 없음은 0이나 일치가 아니다. rollback이면 롤백 직후 Deployment의 현재 파드 템플릿 식별자(templateId)이며 리비전 번호가 아니다. Decision.finalValue와 같은 타입이다"}
      - {name: outcome, type: enum, required: true, allowed_values: [succeeded, failed]}
      - {name: failureReason, type: "text (최대 300자) 또는 없음", required: false, constraints: "outcome이 failed일 때 필수. 비밀 값과 민감 정보를 넣지 않는다 (BR8.2)"}
      - {name: completedAt, type: timestamp, required: true, constraints: "복구 기한 10분의 시작점 (C8)"}
    constraints:
      - "outcome이 succeeded이면 observedValue가 있고, 이 결과의 decisionId가 가리키는 Decision의 finalValue와 같다 (BR5.12). 이 저장은 Incident.version을 올리는 갱신과 같은 트랜잭션이다 (BR5.12, BR8.3)."

  - name: RecoveryWatch
    owner: IncidentLifecycleManager
    description: 알림 지표가 정상 범위로 돌아와 유지되는지 지켜보는 복구 판정 한 번.
    attributes:
      - {name: watchId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId}
      - {name: purpose, type: enum, required: true, allowed_values: [post_execution, natural_recovery], constraints: "새 속성이다. post_execution은 실행 완료 뒤 10분 기한이 있는 감시, natural_recovery는 기한 없이 지표 자연 정상화로 닫기 위한 감시 [Q6]"}
      - {name: executionCompletedAt, type: timestamp, required: false, constraints: "post_execution이면 필수, natural_recovery이면 없음"}
      - {name: normalEnteredAt, type: timestamp, required: false, constraints: "현재 연속 정상 구간의 시작 시각. 정상 범위를 벗어나면 비운다. post_execution 감시는 시작할 때 지표 저장소의 범위 조회로 실제 진입 시각을 찾아 채운다 (BR6.2)"}
      - {name: normalAtCompletion, type: enum, required: false, allowed_values: [in_range, out_of_range, unknown], constraints: "post_execution이면 필수. 실행 완료 시각에 지표가 정상 범위였는지 감시 시작 때 범위 조회로 판정한 값. 조회하지 못하면 unknown. 닫힘 이유를 가리는 근거다 (BR6.6). 새 속성이다 [R-05]"}
      - {name: holdStartedAt, type: timestamp, required: false, constraints: "3분 유지를 세기 시작한 시각. normalEnteredAt과 같거나 늦다"}
      - {name: outcome, type: enum, required: true, allowed_values: [watching, confirmed, failed, closed_by_other], default: watching, constraints: "watching 이외의 값은 바꾸지 않는다. closed_by_other는 감시 중 다른 경로(스크립트)로 장애가 닫힌 경우"}
    constraints:
      - "한 장애에서 같은 purpose의 watching 감시는 하나뿐이다."

  - name: RecoveryRecord
    owner: IncidentRecordStore
    description: 복구 확정 한 번의 결과.
    attributes:
      - {name: recoveryId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId}
      - {name: normalEnteredAt, type: timestamp, required: true, constraints: "3분 유지를 채운 연속 정상 구간의 시작 시각"}
      - {name: confirmedAt, type: timestamp, required: true, constraints: "normalEnteredAt + 3분 이상"}
      - {name: recoveryTime, type: "duration (초)", required: true, constraints: "normalEnteredAt - Incident.alertFiredAt. 3분의 유지 시간은 포함하지 않는다. 0보다 작으면 0으로 저장하고 AuditEntry에 시각 이상으로 남긴다 [assumption]"}
      - {name: outcome, type: enum, required: true, allowed_values: [recovered, failed], constraints: "U1은 post_execution 감시의 결과(recovered, 10분 기한 초과 failed)만 쓴다. 지연 복구는 U4가 더한다"}
    constraints:
      - "자연 정상화로 닫는 경우(BR6.7)에는 RecoveryRecord를 만들지 않는다. 닫힘 이유는 Incident.closeReason에 둔다."

  - name: AuditEntry
    owner: IncidentRecordStore
    description: 누가 언제 무엇을 했는지의 기록. 권한 없음으로 거부된 시도와 무시한 알림도 남긴다.
    attributes:
      - {name: auditId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: false, references: Incident.incidentId, constraints: "장애에 속하지 않는 알림 거부는 없음"}
      - {name: actor, type: "string", required: true, constraints: "Slack 사용자 ID, system:agent, system:executor, human:host-script 중 하나의 형태"}
      - {name: event, type: enum, required: true, allowed_values: [alert_received, alert_ignored_open_incident, alert_invalid, request_unauthorized, incident_created, proposal_posted, analysis_succeeded, analysis_failed, approval_denied, decision_recorded, execution_requested, execution_rejected, execution_started, execution_completed, execution_failed, recovery_confirmed, recovery_failed, incident_closed, incident_reset, state_transition_refused]}
      - {name: at, type: timestamp, required: true}
      - {name: value, type: "text (JSON, 최대 2000자)", required: false, constraints: "거부 사유 코드(execution_rejected의 reason), 전환 전후 상태 같은 값. 비밀 값과 민감 정보를 넣지 않는다 (BR8.2)"}
    constraints:
      - "알림 지연을 계산할 수 있어야 한다: alert_received와 alert_ignored_open_incident의 at은 웹훅 요청을 받은 시각(receivedAt)이고 value에 startsAt이 들어 있다. 도착 지연은 at에서 startsAt을 뺀 값이다. proposal_posted의 at은 분석 제안을 Slack에 처음 올린 시각이며 value에 startsAt이 들어 있다. 분석이 Slack에 도착하기까지의 시간은 그 at에서 startsAt을 뺀 값이다 (BR1.1, BR4.3). Incident.alertFiredAt에는 장애를 만든 알림의 startsAt이 저장된다."
      - "한 번 쓴 행은 바꾸거나 지우지 않는다 (BR7.4)."
      - "장애 번호, 시각, 결정자(actor), 값으로 조회할 수 있어야 한다 (BR7.2)."

  - name: SignalSnapshot
    owner: SignalCollector
    description: 장애 한 건의 분석 입력으로 모은 데이터의 요약. 본문 전체가 아니라 무엇을 모았는지와 누락, 잘림을 기록한다.
    attributes:
      - {name: snapshotId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId}
      - {name: collectedAt, type: timestamp, required: true}
      - {name: sources, type: "list of {source: enum(metrics, logs, deployments), itemCount: integer, truncated: boolean, window: text}", required: true}
      - {name: missingSources, type: "list of enum", required: true, default: "[]", allowed_values: [metrics, logs, deployments]}

  - name: AnalysisRun
    owner: CauseAnalyzer
    description: 장애 한 건의 분석 한 번.
    attributes:
      - {name: analysisId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId, unique: true, constraints: "U1은 장애당 하나 (BR3.6)"}
      - {name: queuedAt, type: timestamp, required: true, constraints: "분석 요청이 저장소에 만들어진 시각. 대기 순서의 기준이다. 새 속성이다 [Q6 대기열]"}
      - {name: startedAt, type: timestamp, required: false, constraints: "분석을 실제로 시작한 시각. outcome이 queued인 동안은 없다"}
      - {name: finishedAt, type: timestamp, required: false}
      - {name: outcome, type: enum, required: true, allowed_values: [queued, running, succeeded, failed], default: queued, constraints: "queued는 동시 실행 한도에 걸려 저장소에서 기다리는 상태이며 에이전트가 재시작되어도 남는다 (BR3.6)"}
      - {name: failureReason, type: "enum 또는 없음", required: false, allowed_values: [collection_failed, masking_failed, llm_timeout, llm_error, invalid_output, agent_restarted, queue_full, queue_timeout], constraints: "outcome이 failed일 때 필수. 문구는 사유 코드만 쓴다"}

  - name: LlmCallLog
    owner: LlmGateway
    description: LLM 호출 한 번의 기록. U1은 비용 상한을 적용하지 않지만 기록은 남긴다 (U2가 상한을 적용).
    attributes:
      - {name: callId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId}
      - {name: attemptedAt, type: timestamp, required: true}
      - {name: costUsd, type: "decimal (고정 소수점, 달러 6자리) 또는 알 수 없음", required: false, constraints: "단가를 알 수 없으면 알 수 없음으로 둔다. 0으로 채우지 않는다"}
      - {name: masked, type: boolean, required: true, constraints: "마스킹을 거친 입력만 전송하므로 전송된 호출은 항상 true. false인 행은 전송하지 않은 호출이다"}
      - {name: outcome, type: enum, required: true, allowed_values: [succeeded, timeout, error, invalid_output, blocked_unmasked]}

  - name: SlackMessageRef
    owner: SlackInterface
    description: 장애 한 건의 Slack 메시지 위치.
    attributes:
      - {name: incidentId, type: string, required: true, unique: true, references: Incident.incidentId}
      - {name: channelId, type: string, required: true}
      - {name: messageId, type: string, required: true}
      - {name: threadId, type: string, required: true}
    constraints:
      - "채널 ID와 메시지 ID는 불투명한 문자열이다."

  - name: Timer
    owner: IncidentLifecycleManager
    description: 공유 스키마(C1)에 정의된 15분 재알림, 30분 만료 타이머. U1은 쓰지 않는다 (U3).
    attributes:
      - {name: timerId, type: string, required: true, unique: true}
      - {name: incidentId, type: string, required: true, references: Incident.incidentId}
      - {name: kind, type: enum, required: true, allowed_values: [reminder, expiry]}
      - {name: anchorTime, type: timestamp, required: true}
      - {name: dueAt, type: timestamp, required: true}
      - {name: status, type: enum, required: true, allowed_values: [pending, fired, cancelled]}
```

## 요약

| 엔티티 | 소유 | U1에서의 쓰임 |
|--------|------|----------------|
| Incident | IncidentRecordStore | 알림 하나로 시작하는 장애, 상태, 버전, 닫힘 이유 |
| Recommendation | IncidentRecordStore | 후보 3개와 1순위 조치 (롤백만) |
| Decision | IncidentRecordStore | 사람의 승인 (승인자별 한 건, 1순위 후보만, 실행되는 것은 한 건) |
| ExecutionRequest | ActionExecutor | 승인 한 건의 실행 요청과 진행 상태 |
| ExecutionResult | IncidentRecordStore | 관찰값으로 기록한 실행 결과 |
| RecoveryWatch | IncidentLifecycleManager | 복구 감시 (실행 후, 자연 정상화) |
| RecoveryRecord | IncidentRecordStore | 복구 확정 결과와 복구 시간 |
| AuditEntry | IncidentRecordStore | 결정, 전환, 거부된 시도 기록 |
| SignalSnapshot, AnalysisRun, LlmCallLog | SignalCollector, CauseAnalyzer, LlmGateway | 수집, 분석, LLM 호출 기록 |
| SlackMessageRef | SlackInterface | 장애 메시지 위치 |
| Timer | IncidentLifecycleManager | 정의만 하고 U1은 쓰지 않음 |

## 앞 단계의 속성에 더한 것

`components.md`와 계약 C1의 속성 목록에 없는 속성을 아래와 같이 더했습니다. 모두 필드 추가라서 계약의 "추가 변경" 규칙(소비자가 모르는 필드를 무시하면 안전하다)으로 허용되지만, `contract_version`을 올릴지는 U1 코드 생성 때 정합니다.

| 속성 | 이유 |
|------|------|
| Incident.alertFiredAt | 복구 시간이 "알림 발생부터"라서 시작점이 필요하다 (AC6.1.2). 장애 생성 시각과 다르다 |
| Decision.candidateRank, Decision.causeType | 승인한 후보와 실행한 조치의 일치를 확인하기 위해 [Q2] |
| Recommendation.lowConfidence | 분석 시점의 기준값으로 낮은 신뢰도를 판정한 결과를 보존 [assumption] |
| RecoveryWatch.purpose | 지표 자연 정상화로 닫는 감시와 실행 후 감시를 구분 [Q6] |
| RecoveryWatch.normalAtCompletion | 실행 완료 시각의 지표 상태를 근거로 닫힘 이유(recovered_after_action, natural_recovery)를 가리기 위해 [R-05] |
| Action.value (롤백) | 번호가 아니라 파드 템플릿 식별자로 승인과 실행의 일치를 비교하기 위해 [R-03] |
| Incident.closeReason의 값 recovered_after_action, natural_recovery, manual_reset | 에이전트 성과와 자연 정상화를 구분 [Q6] |

## Assumptions & Open Questions

- [assumption] 닫힘을 status 값으로 두지 않고 closedAt 값으로 표현했습니다. 상태 전환 표의 "닫힘"은 closedAt가 채워지는 것을 뜻합니다. 이렇게 하면 닫힌 장애도 마지막 상태 라벨을 그대로 보여 줄 수 있습니다.
- [assumption] 장애 번호는 저장소의 단조 증가 번호이며 번호가 건너뛰는 것을 허용합니다. 번호가 연속임을 요구한 문서는 없습니다.
- [assumption] 복구 시간이 0보다 작게 계산되면(시계 어긋남) 0으로 저장하고 감사 기록에 남깁니다.
- [assumption] LlmCallLog의 비용은 단가를 알 수 없으면 "알 수 없음"으로 저장합니다. U2가 비용 상한을 적용할 때 단가 출처를 정합니다.
- 장애 기록 저장소의 실제 타입(PostgreSQL의 컬럼 타입, 인덱스)은 NFR Design과 Code Generation에서 정합니다.
