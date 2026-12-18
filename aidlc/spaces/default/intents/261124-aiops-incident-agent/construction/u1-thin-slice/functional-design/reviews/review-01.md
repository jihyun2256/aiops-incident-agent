## Review

**Verdict:** NOT-READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-18T06:00:23Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Critical | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR5.12, BR6.2, BR8.3; functional-spec.md > W6 단계 1, 상태 전환 표 | 실행이 성공하면 실행 서비스는 ExecutionResult(succeeded)만 저장하고 장애 상태는 [실행 중]으로 그대로 둡니다. 상태 전환 표에도 "실행 완료" 전환이 없고, BR5.12는 Incident.version을 올리라고 적지 않았습니다. 그런데 에이전트는 BR8.3에 따라 "마지막으로 확인한 Incident.version보다 바뀐 장애"만 조회합니다. 그대로 만들면 에이전트가 성공한 실행을 발견하지 못하고, RecoveryWatch가 시작되지 않으며(BR6.2), 복구 확인과 10분 기한(BR6.3, BR6.4)이 모두 동작하지 않아 장애가 [실행 중]에 멈춥니다. 첫 조각의 정상 경로가 끊깁니다. | 실행 성공을 저장할 때 Incident.version을 올리는 갱신(상태는 유지)을 BR5.12의 같은 트랜잭션에 넣고, 이를 전환 표나 규칙에 명시하세요. 또는 BR8.3의 변경 감지 대상에 ExecutionResult 신규 행을 명시적으로 더하세요. 이 경로를 검증하는 시나리오도 적어 두세요. | New |
| R-02 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR5.4, BR5.6, BR5.16; functional-spec.md > W4 단계 3~6; entities.md > Decision 제약 | Decision은 장애당 하나이고 한 번 저장하면 바꾸지 않습니다. Q3의 조건은 "전환이 없는 건은 같은 Decision ID로 다시 요청하면 이어진다"인데, 규칙은 두 번째 승인에서 "그 Decision을 쓰며 이미 처리 중 안내"만 하고, 실행 서비스를 다시 호출하는지 적지 않았습니다. 또 실행 서비스가 403(NOT_ALLOWED_USER, 허용 목록이 그 사이 바뀐 경우), 422(UNSUPPORTED_IN_U1 등), 5xx 소진으로 거부하면 Decision은 남고 장애는 [승인 대기]에 머뭅니다. 이후 허용 목록에 있는 다른 사람이 승인해도 기존 Decision(decidedBy가 앞사람)이 재사용되어 같은 거부가 반복되고, 승인 이력의 주체도 실제 승인자와 달라집니다. 장애는 스크립트로만 닫힙니다. | 기존 Decision이 있을 때 (a) 실행 서비스를 같은 decisionId로 다시 호출하는지, (b) 거부된 Decision을 어떻게 다루는지(예: 거부된 Decision에 상태를 두거나 새 승인자의 Decision으로 대체하는 허용 규칙), (c) 새 승인자가 눌렀을 때 decidedBy가 누구인지를 BR5.4에 명시하세요. 승인-실행 일치와 감사 이력을 해치지 않는 방식이어야 합니다. | New |
| R-03 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR5.12, BR5.7, BR3.4; entities.md > Action.value, ExecutionResult.observedValue | 롤백의 승인값을 "대상 리비전 번호"로 두고 실행 뒤 "실제 리비전"을 조회해 finalValue와 같을 때만 성공으로 봅니다. 쿠버네티스에서 특정 리비전으로 롤백하면 그 템플릿이 새 리비전 번호로 만들어지고 이전 번호는 이력에서 사라지므로, 관찰한 리비전 번호는 대상 번호와 같을 수 없습니다. BR5.11은 "현재 템플릿이 대상 리비전과 같으면"이라고 템플릿 비교를 쓰고 BR5.12는 번호 비교를 써서 두 규칙이 서로 맞지 않습니다. 이대로면 정상 롤백도 failed가 되어 일치율 100% 검증이 의미를 잃습니다. | 승인-실행 일치를 무엇으로 비교하는지(예: 롤백 대상 리비전의 이미지와 템플릿 해시, 또는 롤백 직후 현재 템플릿과 대상 리비전의 템플릿 비교)를 BR5.12와 entities의 observedValue에 정하고, BR5.11과 맞추세요. 값의 타입(번호 대 템플릿 식별자)을 Decision, ExecutionResult에서 통일하세요. | New |
| R-04 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-design-questions.md > Q4 답변 조건; rules.md > BR6.1; functional-spec.md > Assumptions | Q4에서 사람이 "평소 부하를 누가 만드는지와 메모리 영향, 알림 기준값과 도착 10초 기준을 어느 단계에서 확정하는지 알려 달라"는 조건을 달았습니다. 산출물에는 도착 10초 기준(NFR Requirements)과 알림 기준값(U5 결과를 보고 조정)만 있고, 정상 판정에 필요한 요청량 초당 1건 이상을 누가 만드는지와 메모리 영향은 어디에도 없습니다. 또 알림은 0.5건/초부터 발생하는데 정상은 1건/초 이상이라, 0.5~1건/초 구간에서는 지표가 정상이어도 영원히 "판단 불가"가 되어 복구 확인이 되지 않습니다. | 부하 생성 주체(예: U0의 부하 스크립트 또는 별도 Pod), 메모리 영향, 확정 단계를 spec이나 rules에 적어 Q4의 조건을 충족하세요. 0.5~1건/초 구간의 처리(정상 판정의 요청량 기준을 알림 기준과 맞추거나 판단 불가 시 동작을 정의)를 정하세요. | New |
| R-05 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR6.6, BR6.2, BR6.3 | recovered_after_action과 natural_recovery의 구분이 "실행 완료 시각에 지표가 정상 범위 밖이었는지"에 달려 있지만, 감시는 실행 완료를 발견한 뒤에 시작하고 15초마다 현재 값만 읽으므로(BR6.2) 완료 시각의 값과 그 이전의 진입 시각을 관찰할 수단이 없습니다. normalEnteredAt은 항상 감시 시작 이후가 되어 "진입이 실행 완료 이전"인 경우를 판정할 수 없고, 복구 시간(BR6.5)도 늘어납니다. | 실행 완료 시각 이전 지표를 어떻게 읽는지(예: 지표 소스의 범위 질의로 진입 시각을 소급 계산) 또는 구분 기준을 관찰 가능한 값으로 바꾸세요. | New |
| R-06 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR6.4 | 10분 기한이 "3분 유지의 확정 시점"인지 "정상 진입 시점"인지 적지 않았습니다. 9분에 진입해 12분에 확정되는 경우를 [복구 실패]로 볼지 정해지지 않았고, 기한 직전의 경계에서 T7과 T8이 다투는 처리도 없습니다. | 기한 판정 기준(확정 시각 또는 진입 시각)을 한 가지로 정하고, 같은 시점에 T7과 T8이 모두 가능할 때의 우선순위를 적으세요. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| aidlc engine sensor-traceability | 실행하지 않음 (지시에 따라 traceability.json을 덮어쓰므로 금지) | traceability.json을 직접 읽어 확인했습니다. 대상 AC 대부분은 실존하는 BR을 가리켰고 N/A와 Deferred 사유는 정당해 보였습니다. 다만 AC6.1.1(복구 확정)의 대상 BR6.2가 위 Critical 문제로 실제 동작하지 않을 수 있습니다. 모든 규칙이 reverse 또는 coverage에 나타나는지는 전수 대조하지 못했습니다. |

### Summary

U1 설계는 하드 제약 세 가지를 검사 순서, 단일 트랜잭션, 멱등 키, 쓰기 권한 분리로 대체로 잘 막았지만, 실행 성공이 Incident.version을 올리지 않아 복구 감시가 시작되지 않는 문제(Critical), 거부된 Decision의 재처리 규칙 부재, 롤백 일치 비교가 쿠버네티스 동작과 맞지 않는 문제, Q4 조건 누락이 남아 개발자가 추측 없이 구현할 수 없습니다.

### Suggestions

- BR4.6은 Slack 실패를 AuditEntry에 남기지 않는다고 하는데, 승인 안내 실패가 승인 이력 추적에 영향을 주지 않는지 NFR Design에서 확인하세요.
- Decision.candidateRank의 allowed_values를 [1]로 고정했으므로 U3가 값을 추가할 때의 계약 변경 방식을 C1 변경 목록에 같이 적어 두면 좋습니다.
