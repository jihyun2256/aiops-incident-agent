# Functional Specification: u1-thin-slice

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (U1 정의, 포함과 제외 목록)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work-story-map.md` (U1이 구현하는 스토리)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md` (스토리 US, 인수 기준 AC)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (FR, NFR)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md` (구성 요소와 이벤트)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (C1~C8)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/refined-mockups/interaction-spec.md` (상태 전환 표, 화면 M1~M13)
- `entities.md`, `rules.md` (이 단계의 데이터 모양과 규칙. 규칙은 `BRx.y`로 인용)
- `functional-design-questions.md` Q1~Q6 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위와 읽는 법

이 문서는 U1 최소판의 동작을 순서와 상태 전환으로 정합니다. 워크플로와 상태 전환은 이 문서가 기준이고(source of truth), 데이터 모양은 `entities.md`, 판단 규칙은 `rules.md`가 기준입니다. 아래 ER 다이어그램과 규칙 요약은 두 문서에서 끌어낸 보기입니다.

이 Unit이 구현하는 스토리는 US1.1, US1.2, US2.1(주입은 수동 스크립트), US3.1, US3.2, US4.1, US4.3, US5.1, US5.2, US5.3, US5.4, US6.1, US7.1입니다. 뒤 Unit이 완성하는 것은 각 단계에 "U2", "U3", "U4", "U5"로 적었습니다.

U1에 포함하지 않는 것(U1 정의의 제외 목록과 이번 질문의 결정): 유사 사례 검색(U2), 자세히 보기 화면과 후보별 결정(U3), 거절과 값 수정(U3), 승인 타이머 15분과 30분(U3), 실제 조치 기록(U3), 자동 회복과 무응답 만료와 지연 복구(U3, U4), 재시작 뒤 이어서 처리하기(U3, U4), 비용 상한(U2), 재시작과 스케일 조정의 실행(U3).

## 구성 요소의 역할 분담

| 구성 요소 | U1에서 하는 일 | 실행 위치 |
|-----------|----------------|-----------|
| SlackInterface | 장애 메시지, 확인 화면, 본인에게만 보이는 안내 | 에이전트 프로세스 |
| IncidentLifecycleManager | 장애 생성, 상태 전환, 복구 판정, 닫기 | 에이전트 프로세스 |
| SignalCollector | 지표, 로그, 배포 이력 수집, 알림 지표의 현재 값 | 에이전트 프로세스 |
| LlmGateway | 마스킹, 구조 검증, 호출 기록 | 에이전트 프로세스 |
| CauseAnalyzer | 후보 3개와 롤백 추천 | 에이전트 프로세스 |
| PermissionChecker | 허용 목록 단일 출처 | 에이전트 프로세스와 실행 서비스가 같은 코드로 읽음 |
| ActionExecutor | 승인 처리 코드(Decision 저장)와 실행 서비스(검증, 전환, 롤백 실행, 관찰값 기록) | 승인 처리는 에이전트 프로세스, 실행은 별도 Pod |
| RecoveryMonitor | 정상 범위 진입과 이탈 관찰 | 에이전트 프로세스 |
| IncidentRecordStore | 모든 기록 저장, 버전 비교 갱신 | 에이전트와 실행 서비스가 같은 PostgreSQL을 씀 |

## 워크플로

### W1. 알림에서 장애 생성 (US1.1)

1. 알림 발생원이 `/webhooks/alerts`로 알림을 보낸다.
2. 알림을 BR1.1에 따라 변환한다. 요청을 받은 시각(receivedAt)을 핸들러에 들어온 순간 UTC로 잡아 두고, 알림마다 AuditEntry의 at으로 쓴다. 필수 값이 없는 알림은 건너뛰고 기록한다.
3. 같은 (serviceName, alertRule)의 열린 장애가 있으면 새 장애와 분석을 만들지 않고 AuditEntry(alert_ignored_open_incident, at은 receivedAt, value에 startsAt)만 남긴다 (BR1.3).
4. 없으면 장애를 만든다: 장애 번호 부여, status "분석 중", alertFiredAt(startsAt) 저장, AuditEntry(alert_received, at은 receivedAt, value에 startsAt), AuditEntry(incident_created), IncidentCreated 이벤트 (BR1.2). 동시에 온 알림도 열린 장애는 하나뿐이다 (BR1.5).
5. 접수했다고 202로 답하고 분석은 이어서 한다. 처리 중 저장 실패는 5xx로 답한다.
6. SlackInterface가 IncidentStatusChanged를 받아 장애 전용 채널에 "[분석 중] INC-nnnn"을 올린다 (BR4.3).

### W2. 수집과 분석 (US1.2, US3.1)

1. CauseAnalyzer가 IncidentCreated를 받는다. 장애가 "분석 중"이고 AnalysisRun이 없을 때만 AnalysisRun(queued)을 저장소에 만든다 (BR3.6). 동시에 실행 중인 분석이 3건 미만이면 queuedAt이 가장 이른 요청부터 running으로 바꿔 시작하고, 3건이면 저장소에서 기다린다. 대기열 상한(10건)을 넘으면 분석 없이 [분석 실패](queue_full)로 전환한다.
2. SignalCollector가 지표, 로그, 최근 배포 이력을 소스별 10초 제한으로 모은다 (BR2.1, BR8.1). 실패한 소스는 누락으로 표시하고 계속한다 (BR2.2). 로그는 한도까지만 담고 잘렸으면 표시한다 (BR2.3). 세 소스가 모두 실패하면 W2-실패로 간다.
3. LlmGateway가 입력을 마스킹하고 데이터 블록으로 감싸 LLM을 호출한다 (BR3.1, BR3.2). 20초 제한이다. 마스킹하지 못하면 보내지 않는다.
4. 응답이 구조를 따르면 받는다. 어긋나면 시간이 남을 때만 한 번 더 호출한다 (BR3.3).
5. 1순위의 조치 종류가 rollback이면 대상(serviceName의 Deployment)과 값(직전 리비전의 파드 템플릿 식별자와 표시용 리비전 번호)을 시스템이 채워 recommendedAction을 만든다 (BR3.4). rollback이 아니거나 none이거나 직전 리비전이 없으면 recommendedAction은 없음이다 (BR3.5).
6. Recommendation(후보 3개, 추천 조치, lowConfidence, similarCaseIds 빈 목록, missingSources)과 SignalSnapshot을 저장한다. AnalysisRun을 succeeded로 한다. AuditEntry(analysis_succeeded)를 남긴다.
7. IncidentLifecycleManager가 같은 트랜잭션에서 장애를 전환한다 (BR4.5). 추천 조치가 있으면 "승인 대기"와 pendingSince, 없으면 "직접 대응 필요"이다.
8. **W2-실패**: 수집 전체 실패, 마스킹 실패, LLM 시간 초과나 오류, 구조 오류가 나면 AnalysisRun을 failed(사유 코드)로 하고 "분석 중"에서 "분석 실패"로 전환한다. 스레드에 "직접 대응 필요"와 사유를 올린다 (BR3.7). 지표가 정상 범위로 3분 유지되면 닫는 감시를 시작한다 (BR6.7).

### W3. 제안 게시 (US3.2, US4.1)

1. SlackInterface가 "승인 대기" 또는 "직접 대응 필요"로의 전환을 받아 같은 메시지를 수정한다 (BR4.3).
2. 신뢰도가 기준값(기본 70) 이상이면 1순위만, 미만이면 후보 3개와 "낮은 신뢰도" 경고를 보여 준다 (BR4.1).
3. 메시지에 "승인 대상: 1순위", 1순위의 원인 유형, 조치(종류, 대상, 값), 누락된 소스, "참조 사례 0건"을 담는다 (BR4.2, BR4.4).
4. "승인 대기"일 때만 [승인] 단추를 둔다. 다른 상태는 단추가 없다. "직접 대응 필요"는 후보와 사유만 보여 준다.
5. Slack 호출이 실패해도 장애 처리는 계속하고 다음 갱신에서 맞춘다 (BR4.6). 제안 메시지를 처음 올리는 데 성공하면 AuditEntry(proposal_posted, value에 startsAt)를 남긴다 (BR4.3).

### W4. 승인 (US4.3, US5.1, US5.3)

1. 사람이 [승인]을 누르면 3초 안에 ack하고 허용 목록을 PermissionChecker에 묻는다 (BR5.1). 목록에 없거나 목록을 읽지 못하면 Decision을 만들지 않고 본인에게만 안내하며 AuditEntry(approval_denied)를 남기고 멈춘다.
2. 확인 화면(M6)을 연다: 조치 종류, 대상, 실행할 내용, AI 추천값(읽기 전용), 허용 범위, 낮은 신뢰도 경고 (BR5.2).
3. 사람이 [실행]을 누르면 허용 목록과 장애 상태(승인 대기, 같은 pendingSince)를 다시 확인한다 (BR5.1, BR5.3). 상태가 바뀌었으면 Decision을 저장하지 않고 "상태가 변경되었습니다"를 안내한다.
4. 승인 처리 코드가 (incidentId, pendingSince, decidedBy)로 만든 decisionId로 Decision(candidateRank 1, causeType, 조치, aiValue=finalValue, modified false, 실제 승인자 decidedBy)을 저장하고 AuditEntry(decision_recorded)를 남긴다 (BR5.4). 같은 사람이 다시 누르면 새 Decision을 만들지 않고 기존 decisionId로 5단계를 다시 하며 "이미 처리 중"을 안내한다. 다른 허용 사용자가 누르면 그 사람의 새 Decision을 만든다.
5. 승인 처리 코드가 실행 서비스에 `POST /executions {decisionId}`를 보낸다. 10초 안에 응답이 없으면 같은 Decision ID로 최대 2번 더 보낸다 (BR5.16).
6. 실행 서비스의 응답에 따라 안내한다: 202와 200은 "실행 중" 갱신을 기다림, 401, 403, 404, 409, 422는 사유를 스레드에 안내한다. 거부된 Decision은 기록으로 남고 다른 허용 사용자의 승인은 새 Decision으로 이어진다. 어느 경우에도 승인 처리 코드는 장애 상태를 직접 바꾸지 않는다 (BR5.15).

### W5. 실행 서비스의 처리 (US5.1, US5.2, US5.3, US5.4)

1. 공유 토큰을 확인한다. 틀리거나 없으면 401 (BR5.5).
2. 저장소에서 Decision을 읽는다. 없으면 404. 본문의 다른 값은 쓰지 않는다 (BR5.5).
3. 같은 decisionId의 ExecutionRequest가 있으면 200으로 답하고 끝낸다 (BR5.6).
4. Decision.decidedBy를 PermissionChecker에 다시 묻는다(에이전트의 확인과 별개인 이중 확인). 없거나 읽지 못하면 403, NOT_ALLOWED_USER (BR5.6).
5. 화이트리스트 검사. 벗어나면 422, OUT_OF_WHITELIST (BR5.7).
6. U1 지원 검사. restart나 scale이면 422, UNSUPPORTED_IN_U1 ("U1 미지원"). 4~7단계의 거부는 모두 같은 경로로 장애 상태를 바꾸지 않고 AuditEntry(execution_rejected, 사유 코드)를 남기고 스레드에 사유를 안내한다 (BR5.8).
7. 추천 일치 검사. 승인한 후보와 조치가 장애의 1순위 추천과 다르면 422, RECOMMENDATION_MISMATCH (BR5.9).
8. 한 트랜잭션에서 장애를 "승인 대기"에서 "실행 중"으로 전환(버전 비교)하고 ExecutionRequest(대기, 이 요청의 decisionId)를 저장하고 AuditEntry(execution_requested)를 남긴다. 상태나 버전이 다르면(다른 Decision이 이미 전환한 경우 포함) 아무것도 쓰지 않고 409, STATE_CHANGED (BR5.10). 성공하면 202.
9. 전환에 성공한 요청만 실행한다. progress를 "전송"으로 바꾸고 롤백을 대상 파드 템플릿 식별자 지정으로 적용한다. 이미 현재 템플릿 식별자가 같으면 다시 적용하지 않는다 (BR5.11). AuditEntry(execution_started).
10. 롤백 직후 Deployment의 현재 파드 템플릿 식별자를 관찰해 ExecutionResult를 저장한다. 관찰값이 ExecutionRequest.decisionId가 가리키는 Decision의 finalValue와 같으면 succeeded, completedAt 저장, progress "완료", 같은 트랜잭션에서 Incident.version을 올리고(상태는 "실행 중" 그대로), AuditEntry(execution_completed). 같지 않거나 관찰하지 못하면 failed (BR5.12).
11. failed이면 장애를 "실행 중"에서 "실행 실패"로 전환하고 AuditEntry(execution_failed)를 남긴다. 스레드에 "직접 대응 필요"와 사유 코드를 올린다 (BR5.14). 지표가 정상 범위로 3분 유지되면 닫는 감시를 시작한다 (BR6.7).
12. 허용 목록, 저장소, 클러스터 API 중 하나라도 시간 제한 안에 응답하지 않아 확인하지 못하면, 보내기 전에는 실행하지 않고 보낸 뒤에는 관찰한 실제 상태로 판단하며 확인하지 못하면 failed로 처리한다 (BR5.13).

### W6. 복구 확인 (US6.1)

1. 에이전트가 2초 주기로 열린 장애 중 버전이 바뀐 것을 조회한다 (BR8.3). 실행 성공 기록은 상태는 그대로이고 version만 오르므로(W5의 10단계) 이 조회가 발견한다. "실행 중" 장애에 succeeded인 ExecutionResult가 새로 보이면 RecoveryWatch(post_execution, executionCompletedAt)를 만들고 RecoveryWatchStarted를 낸다 (BR6.2). 시작할 때 RecoveryMonitor가 지표 저장소의 범위 조회로 실행 완료 시각의 지표 상태(normalAtCompletion)와 실제 정상 진입 시각을 찾는다.
2. RecoveryMonitor가 15초마다 알림 지표의 현재 값을 읽고 정상 범위(BR6.1) 진입과 이탈, 판단 불가를 RecoveryObserved로 보낸다.
3. IncidentLifecycleManager가 연속 3분 정상이면 복구를 확정한다 (BR6.3). RecoveryRecord를 저장하고, 복구 시간(알림 발생부터 정상 범위 진입까지, 3분 제외)을 계산하며, 장애를 "복구 확인"으로 전환하고 closedAt과 closeReason을 저장한다 (BR6.5, BR6.6).
4. 실행 완료 후 10분이 지나도록 3분 유지가 확정되지 않으면 "복구 실패"로 전환하고 스레드에 "직접 대응 필요"를 올린다. 정상 진입이 한 번도 없었던 경우, 진입했다가 3분 전에 이탈해 다시 세던 중 기한이 지난 경우, 3분 유지를 확정한 관찰 시각이 기한을 넘은 경우가 모두 여기에 든다. 같은 시점에 확정과 기한 초과가 모두 가능하면 관찰 시각이 기한 이하인 쪽(확정)이 먼저다 (BR6.4).
5. 확정, 실패 모두 AuditEntry(recovery_confirmed, recovery_failed)를 남기고 Slack 메시지를 갱신한다.

### W7. 장애 닫기 (US7.1)

1. 복구 확정으로 닫힌다 (W6, closeReason recovered_after_action 또는 natural_recovery).
2. "분석 실패", "직접 대응 필요", "실행 실패"는 지표가 정상 범위로 3분 유지되면 상태를 바꾸지 않고 닫는다 (closeReason natural_recovery, BR6.7). U1 임시 규칙이다.
3. 사람이 호스트에서 `scripts/reset-incidents`를 실행하면 열린 장애를 manual_reset으로 닫는다 (BR7.6). "승인 대기"와 "복구 실패"는 이 방법으로만 닫힌다.
4. 닫힌 장애와 같은 알림이 다시 오면 새 장애를 만든다 (BR1.4).

### W8. 에이전트 시작

1. 시작할 때 분석이 running인 채 끊긴 장애는 "분석 실패"(agent_restarted)로 전환하고, 저장소에서 기다리던(queued) 분석은 그대로 queuedAt 순서로 이어서 시작한다 (BR7.7, BR3.6).
2. 첫 저장소 조회는 모든 열린 장애를 대상으로 한다 (BR8.3).
3. 열린 감시와 완료되지 않은 ExecutionRequest를 이어서 처리하는 일은 U3와 U4가 만든다.

## 상태 전환 표 (U1)

닫힘은 상태가 아니라 closedAt이 채워지는 것입니다 (entities.md).

| # | 현재 상태 | 이벤트 | 조건 | 다음 상태 | 쓰는 쪽 | 규칙 |
|---|-----------|--------|------|-----------|---------|------|
| T1 | (없음) | 알림 수신 | 같은 서비스와 알림 규칙의 열린 장애가 없음 | 분석 중 | 에이전트 | BR1.2 |
| T2 | 분석 중 | 분석 완료 | 롤백 추천 있음 | 승인 대기 (pendingSince 저장) | 에이전트 | BR4.5 |
| T3 | 분석 중 | 분석 완료 | 추천 조치 없음 | 직접 대응 필요 | 에이전트 | BR3.5, BR4.5 |
| T4 | 분석 중 | 분석 실패 | 수집 전체 실패, 마스킹 실패, 시간 초과, 구조 오류, 재시작 중 끊김, 대기열 초과(queue_full), 대기 5분 초과(queue_timeout) | 분석 실패 | 에이전트 | BR3.6, BR3.7, BR7.7 |
| T5 | 승인 대기 | 승인 처리 통과 | 기대 버전과 상태 일치, 모든 검사 통과 | 실행 중 | 실행 서비스 | BR5.10 |
| T6 | 실행 중 | 실행 실패 | 적용 실패, 관찰값 불일치, 관찰 불가 | 실행 실패 | 실행 서비스 | BR5.14 |
| T6a | 실행 중 | 실행 성공 기록 | ExecutionResult succeeded 저장 (같은 트랜잭션에서 version만 올림) | 실행 중 (상태 유지) | 실행 서비스 | BR5.12, BR8.3 |
| T7 | 실행 중 | 복구 확정 | 3분 유지를 확정한 관찰 시각이 실행 완료 후 10분 이하 | 복구 확인 (닫힘) | 에이전트 | BR6.5 |
| T8 | 실행 중 | 기한 초과 | 실행 완료 후 10분이 지나도록 3분 유지가 확정되지 않음(정상 진입이 없었거나, 3분 전에 이탈했거나, 확정 관찰 시각이 기한을 넘음). 같은 시점이면 T7 먼저 | 복구 실패 | 에이전트 | BR6.4 |
| T9 | 분석 실패, 직접 대응 필요, 실행 실패 | 지표 정상 3분 유지 | U1 임시 규칙 | (닫힘, 상태 유지) | 에이전트 | BR6.7 |
| T10 | 열린 모든 상태 | 스크립트로 종료 | 사람이 호스트에서 실행 | (닫힘, 상태 유지) | 관리 스크립트 | BR7.6 |
| - | 승인 대기 | 권한 없는 사용자가 승인 | 허용 목록 밖 | 변경 없음, 본인에게만 안내 | - | BR5.1 |
| - | 승인 대기 | 승인 요청이 거부됨 | OUT_OF_WHITELIST, UNSUPPORTED_IN_U1, RECOMMENDATION_MISMATCH, NOT_ALLOWED_USER | 변경 없음, 사유 안내와 감사 기록 | - | BR5.6~BR5.9 |

U1에 없는 전환(거절됨, 자동 회복, 무응답 만료, 지연 복구)은 이 표에 없으므로 코드가 거절합니다 (BR7.5).

```mermaid
stateDiagram-v2
  state "분석 중" as Analyzing
  state "승인 대기" as Awaiting
  state "직접 대응 필요" as Manual
  state "분석 실패" as AnalysisFailed
  state "실행 중" as Executing
  state "실행 실패" as ExecFailed
  state "복구 확인" as Recovered
  state "복구 실패" as RecoveryFailed
  state "닫힘" as Closed
  [*] --> Analyzing: T1 알림
  Analyzing --> Awaiting: T2 롤백 추천
  Analyzing --> Manual: T3 조치 없음
  Analyzing --> AnalysisFailed: T4 분석 실패
  Awaiting --> Executing: T5 승인과 검사 통과
  Executing --> ExecFailed: T6 실행 실패
  Executing --> Recovered: T7 3분 유지
  Executing --> RecoveryFailed: T8 10분 초과
  Recovered --> Closed: 같은 트랜잭션
  AnalysisFailed --> Closed: T9 자연 정상화
  Manual --> Closed: T9 자연 정상화
  ExecFailed --> Closed: T9 자연 정상화
  Awaiting --> Closed: T10 스크립트
  RecoveryFailed --> Closed: T10 스크립트
```

<!-- Text fallback: 장애는 알림으로 "분석 중"에서 시작한다. 분석이 끝나면 롤백 추천이 있을 때 "승인 대기", 없으면 "직접 대응 필요", 실패하면 "분석 실패"가 된다. "승인 대기"에서 승인과 검사를 통과하면 "실행 중"이 되고, 실행 중에는 실행 실패, 복구 확인(3분 유지), 복구 실패(10분 초과) 중 하나로 간다. 복구 확인은 같은 트랜잭션에서 닫힌다. 분석 실패, 직접 대응 필요, 실행 실패는 지표가 3분 정상이면 닫힌다. 어느 열린 상태든 사람이 스크립트로 닫을 수 있다(그림에는 승인 대기와 복구 실패만 표시). -->

## 엔티티 관계 (entities.md에서 끌어낸 보기)

```mermaid
erDiagram
  Incident ||--o| Recommendation : has
  Incident ||--o{ Decision : has
  Decision ||--o| ExecutionRequest : requests
  Decision ||--o| ExecutionResult : results
  Incident ||--o{ RecoveryWatch : watches
  Incident ||--o| RecoveryRecord : records
  Incident ||--o{ AuditEntry : audits
  Incident ||--o| SignalSnapshot : collects
  Incident ||--o| AnalysisRun : analyzes
  Incident ||--o{ LlmCallLog : calls
  Incident ||--o| SlackMessageRef : shows
```

<!-- Text fallback: Incident는 Recommendation, RecoveryRecord, SignalSnapshot, AnalysisRun, SlackMessageRef를 각각 최대 한 건 가지고, Decision(승인자별), RecoveryWatch, AuditEntry, LlmCallLog를 여러 건 가진다. Decision은 ExecutionRequest와 ExecutionResult를 각각 최대 한 건 가진다(실행되는 Decision은 한 건뿐). -->

## 규칙 요약 (rules.md에서 끌어낸 보기)

| 하드 제약 | 지키는 규칙 |
|-----------|-------------|
| 무승인 실행 0건 | BR5.1, BR5.3, BR5.4, BR5.5, BR5.6, BR5.10, BR5.15 |
| 범위 밖 조치 실행 0건 | BR5.6, BR5.7, BR5.8, BR5.15 |
| 승인 내용과 실행 내용 일치율 100% | BR4.2, BR5.4, BR5.9, BR5.11, BR5.12 |
| LLM 전송 전 마스킹 | BR3.1, BR3.2, BR3.3 |

## 먼저 쓰는 시나리오 (BDD)

하드 제약 세 가지와 이번 검토에서 나온 경로를 구현 전에 시나리오로 먼저 쓰고, 통과를 병합 조건으로 합니다 (`team.md`의 Testing Posture).

| 시나리오 | 확인하는 것 | 규칙 |
|----------|-------------|------|
| 허용 목록에 없는 사용자가 [승인]이나 [실행]을 누른다 | Decision이 만들어지지 않고 AuditEntry(approval_denied)만 남는다. 실행되지 않는다 | BR5.1, BR5.4 |
| 허용 목록의 사용자가 승인하지만 Decision이 실행 서비스에 직접 위조되어 허용 목록 밖 사용자로 적혀 있다 | 실행 서비스가 403으로 거부하고 실행하지 않는다 (이중 확인) | BR5.6 |
| 화이트리스트 밖 조치, 값 범위 밖, restart, scale이 승인된다 | 같은 거부 경로로 실행되지 않고 사유 코드가 다르게 기록된다 | BR5.7, BR5.8 |
| 승인한 Decision과 실행된 조치 | 실행 결과의 관찰값이 ExecutionRequest.decisionId가 가리키는 Decision의 finalValue와 같다 | BR5.9, BR5.12 |
| 롤백이 성공한다 | 롤백 직후 현재 파드 템플릿 식별자가 대상과 같아 succeeded이고, 리비전 번호가 새로 매겨져도 일치로 판정한다 | BR5.12 |
| 실행 성공이 저장된다 | 장애 상태는 그대로이고 Incident.version이 오르며, 에이전트의 다음 조회가 이를 발견해 RecoveryWatch를 한 번만 만든다 | BR5.12, BR8.3, BR6.2 |
| 같은 사람이 [실행]을 두 번 누른다 | Decision은 한 건이고 조치는 한 번만 실행된다 | BR5.4, BR5.6 |
| 앞사람의 Decision이 거부된 뒤 다른 허용 사용자가 승인한다 | 새 Decision이 그 사람의 decidedBy로 저장되고, 실행은 한 건만 일어나며 ExecutionRequest.decisionId가 그 Decision을 가리킨다 | BR5.4, BR5.10 |
| 두 허용 사용자가 동시에 승인한다 | 한 건만 상태 전환을 통과하고 다른 쪽은 409로 거부된다 | BR5.10 |
| 실행 완료 시각에 지표가 이미 정상이었다가 복구가 확정된다 | 닫힘 이유가 natural_recovery이다 (조회하지 못하면 unknown도 natural_recovery) | BR6.2, BR6.6 |
| 3분 유지 확정이 실행 완료 후 10분을 넘긴다 | 복구 실패이고, 확정 관찰 시각이 기한과 같거나 이르면 복구 확인이다 | BR6.4 |
| 요청량이 0.5건/초 이상 1건/초 미만이고 오류율이 낮다 | 정상으로 판정한다 | BR6.1 |

## 구현하는 스토리

US1.1(BR1.1~BR1.5), US1.2(BR2.1~BR2.3), US2.1(주입은 U0이 만든 수동 스크립트 `scripts/inject-scenario-a`, 정답 기록은 U5), US3.1(BR3.1~BR3.7), US3.2(BR4.1), US4.1(BR4.3~BR4.6), US4.3(BR5.2), US5.1(BR5.1~BR5.6), US5.2(BR5.7, BR5.8, BR5.15), US5.3(BR5.9, BR5.12), US5.4(BR5.10~BR5.16), US6.1(BR6.1~BR6.7), US7.1(BR7.1~BR7.7).

## 계약에 반영할 변경

- C3: 응답에 401(공유 토큰), 422(화이트리스트 밖과 U1 미지원, 사유 코드 포함)를 더한다. 요청에 공유 토큰 헤더를 더한다. 계약 문서의 열린 질문(토큰)을 해소한다.
- C1: Decision에 candidateRank, causeType, Incident에 alertFiredAt, RecoveryWatch에 purpose, Recommendation에 lowConfidence를 더한다. Incident.closeReason의 값을 정한다. 모두 필드 추가이므로 바로 허용되지만 `contract_version`을 올릴지는 코드 생성에서 정한다.
- C6: 알림 형식 변환을 BR1.1로 정했다 (계약의 열린 질문 해소).
- C5: U1의 최소 SlackInterface는 회차 요약 게시 API를 제공하지 않는다. U5는 대체 서버로 시험한다 (계약의 열린 질문에 대한 확인: U1은 C5를 제공하지 않음) [assumption].
- ADR-009: "Decision 저장, ExecutionRequest 저장, 상태 전환을 한 트랜잭션"을 "Decision은 에이전트 쪽 승인 처리 코드가 허용 목록 확인 뒤에 승인자별로 저장하고, ExecutionRequest 저장과 상태 전환은 실행 서비스 쪽의 한 트랜잭션"으로 고친다. Decision만 저장되고 전환이 없는 건은 같은 Decision ID로 다시 요청하면 이어진다. 이 수정과 Q4의 요청량 기준 변경(1건에서 0.5건)은 `decisions.md`에 기록한다 [Q3] [Q4].
- C3와 C1의 값 타입: 롤백의 승인값과 관찰값은 리비전 번호가 아니라 파드 템플릿 식별자다 (R-03). C1에 Decision.candidateRank의 허용 값을 U3가 2, 3으로 넓히는 것도 필드 값 추가로 적어 둔다 (검토 제안).
- C1: RecoveryWatch에 normalAtCompletion을 더한다 (R-05).

## Assumptions & Open Questions

- [assumption] 이 문서가 정한 U1의 닫기 조건에서 [복구 실패]와 [승인 대기]는 스크립트로만 닫힙니다. 재시작 뒤 이어서 처리하기가 없으므로 U1 시험 중 에이전트를 재시작하면 [실행 중]이나 [승인 대기] 장애가 멈추며 스크립트로 닫아야 합니다.
- [assumption] 실행 서비스가 재시작되면 progress가 "대기"나 "전송"에 남은 ExecutionRequest는 U1에서 확정하지 않습니다. 이 확정은 U3입니다. 이 경우 장애는 [실행 중]으로 남고 스크립트로 닫습니다.
- [assumption] 롤백의 대상은 직전 리비전의 파드 템플릿 식별자입니다. 직전 리비전이 대상 앱의 최근 정상 버전이라는 가정입니다. 시나리오 (a)는 주입 직전 버전이 정상이므로 성립합니다.
- [assumption] 알림 발생원이 보내는 serviceName 라벨은 대상 앱 Deployment 이름과 같습니다. U0의 알림 규칙이 이 라벨을 쓰고 있어 성립합니다.
- 알림 도착 10초 기준을 대상 앱 알림에 적용할지는 열린 질문이며 NFR Requirements에서 정합니다. 알림 기준값(5xx 5% 초과, 0.5건/초 이상, 30초)은 U0의 임시 값이며 첫 평가 회차(U5) 결과를 보고 조정하는 것을 제안했습니다.
- 장애 번호 형식, 설정 파일의 위치, 공유 토큰의 저장 방법은 NFR Design과 Code Generation에서 정합니다.
