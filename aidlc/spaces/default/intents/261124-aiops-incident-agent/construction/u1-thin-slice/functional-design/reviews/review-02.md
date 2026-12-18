## Review

**Verdict:** READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-18T06:31:46Z
**Iteration:** 2
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Critical | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR5.12, BR6.2, BR8.3; functional-spec.md > W6 단계 1, 상태 전환 표 | 실행이 성공하면 실행 서비스는 ExecutionResult(succeeded)만 저장하고 장애 상태는 [실행 중]으로 그대로 둡니다. 상태 전환 표에도 "실행 완료" 전환이 없고, BR5.12는 Incident.version을 올리라고 적지 않았습니다. 그런데 에이전트는 BR8.3에 따라 "마지막으로 확인한 Incident.version보다 바뀐 장애"만 조회합니다. 그대로 만들면 에이전트가 성공한 실행을 발견하지 못하고, RecoveryWatch가 시작되지 않으며(BR6.2), 복구 확인과 10분 기한(BR6.3, BR6.4)이 모두 동작하지 않아 장애가 [실행 중]에 멈춥니다. 첫 조각의 정상 경로가 끊깁니다. | 실행 성공을 저장할 때 Incident.version을 올리는 갱신(상태는 유지)을 BR5.12의 같은 트랜잭션에 넣고, 이를 전환 표나 규칙에 명시하세요. 또는 BR8.3의 변경 감지 대상에 ExecutionResult 신규 행을 명시적으로 더하세요. 이 경로를 검증하는 시나리오도 적어 두세요. | Resolved (reviewer) |
| R-02 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR5.4, BR5.6, BR5.16; functional-spec.md > W4 단계 3~6; entities.md > Decision 제약 | Decision은 장애당 하나이고 한 번 저장하면 바꾸지 않습니다. Q3의 조건은 "전환이 없는 건은 같은 Decision ID로 다시 요청하면 이어진다"인데, 규칙은 두 번째 승인에서 "그 Decision을 쓰며 이미 처리 중 안내"만 하고, 실행 서비스를 다시 호출하는지 적지 않았습니다. 또 실행 서비스가 403(NOT_ALLOWED_USER, 허용 목록이 그 사이 바뀐 경우), 422(UNSUPPORTED_IN_U1 등), 5xx 소진으로 거부하면 Decision은 남고 장애는 [승인 대기]에 머뭅니다. 이후 허용 목록에 있는 다른 사람이 승인해도 기존 Decision(decidedBy가 앞사람)이 재사용되어 같은 거부가 반복되고, 승인 이력의 주체도 실제 승인자와 달라집니다. 장애는 스크립트로만 닫힙니다. | 기존 Decision이 있을 때 (a) 실행 서비스를 같은 decisionId로 다시 호출하는지, (b) 거부된 Decision을 어떻게 다루는지(예: 거부된 Decision에 상태를 두거나 새 승인자의 Decision으로 대체하는 허용 규칙), (c) 새 승인자가 눌렀을 때 decidedBy가 누구인지를 BR5.4에 명시하세요. 승인-실행 일치와 감사 이력을 해치지 않는 방식이어야 합니다. | Resolved (reviewer) |
| R-03 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR5.12, BR5.7, BR3.4; entities.md > Action.value, ExecutionResult.observedValue | 롤백의 승인값을 "대상 리비전 번호"로 두고 실행 뒤 "실제 리비전"을 조회해 finalValue와 같을 때만 성공으로 봅니다. 쿠버네티스에서 특정 리비전으로 롤백하면 그 템플릿이 새 리비전 번호로 만들어지고 이전 번호는 이력에서 사라지므로, 관찰한 리비전 번호는 대상 번호와 같을 수 없습니다. BR5.11은 "현재 템플릿이 대상 리비전과 같으면"이라고 템플릿 비교를 쓰고 BR5.12는 번호 비교를 써서 두 규칙이 서로 맞지 않습니다. 이대로면 정상 롤백도 failed가 되어 일치율 100% 검증이 의미를 잃습니다. | 승인-실행 일치를 무엇으로 비교하는지(예: 롤백 대상 리비전의 이미지와 템플릿 해시, 또는 롤백 직후 현재 템플릿과 대상 리비전의 템플릿 비교)를 BR5.12와 entities의 observedValue에 정하고, BR5.11과 맞추세요. 값의 타입(번호 대 템플릿 식별자)을 Decision, ExecutionResult에서 통일하세요. | Resolved (reviewer) |
| R-04 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-design-questions.md > Q4 답변 조건; rules.md > BR6.1; functional-spec.md > Assumptions | Q4에서 사람이 "평소 부하를 누가 만드는지와 메모리 영향, 알림 기준값과 도착 10초 기준을 어느 단계에서 확정하는지 알려 달라"는 조건을 달았습니다. 산출물에는 도착 10초 기준(NFR Requirements)과 알림 기준값(U5 결과를 보고 조정)만 있고, 정상 판정에 필요한 요청량 초당 1건 이상을 누가 만드는지와 메모리 영향은 어디에도 없습니다. 또 알림은 0.5건/초부터 발생하는데 정상은 1건/초 이상이라, 0.5~1건/초 구간에서는 지표가 정상이어도 영원히 "판단 불가"가 되어 복구 확인이 되지 않습니다. | 부하 생성 주체(예: U0의 부하 스크립트 또는 별도 Pod), 메모리 영향, 확정 단계를 spec이나 rules에 적어 Q4의 조건을 충족하세요. 0.5~1건/초 구간의 처리(정상 판정의 요청량 기준을 알림 기준과 맞추거나 판단 불가 시 동작을 정의)를 정하세요. | Resolved (reviewer) |
| R-05 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR6.6, BR6.2, BR6.3 | recovered_after_action과 natural_recovery의 구분이 "실행 완료 시각에 지표가 정상 범위 밖이었는지"에 달려 있지만, 감시는 실행 완료를 발견한 뒤에 시작하고 15초마다 현재 값만 읽으므로(BR6.2) 완료 시각의 값과 그 이전의 진입 시각을 관찰할 수단이 없습니다. normalEnteredAt은 항상 감시 시작 이후가 되어 "진입이 실행 완료 이전"인 경우를 판정할 수 없고, 복구 시간(BR6.5)도 늘어납니다. | 실행 완료 시각 이전 지표를 어떻게 읽는지(예: 지표 소스의 범위 질의로 진입 시각을 소급 계산) 또는 구분 기준을 관찰 가능한 값으로 바꾸세요. | Resolved (reviewer) |
| R-06 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR6.4 | 10분 기한이 "3분 유지의 확정 시점"인지 "정상 진입 시점"인지 적지 않았습니다. 9분에 진입해 12분에 확정되는 경우를 [복구 실패]로 볼지 정해지지 않았고, 기한 직전의 경계에서 T7과 T8이 다투는 처리도 없습니다. | 기한 판정 기준(확정 시각 또는 진입 시각)을 한 가지로 정하고, 같은 시점에 T7과 T8이 모두 가능할 때의 우선순위를 적으세요. | Unresolved |
| R-07 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md > 엔티티 관계 (erDiagram and its text fallback) | The diagram draws Incident to Decision as zero-or-one (`\|\|--o\|`) and the fallback says each of those entities appears "최대 한 건". entities.md and BR5.4 define Decision as one per approver (1:0..*), and only one of them is executed. | Change the Incident to Decision line to zero-or-many and fix the fallback sentence. | New |
| R-08 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/functional-spec.md > W5 step 6 | "3~6단계의 거부는 모두 같은 경로" uses the wrong step numbers. Step 3 is the idempotent 200 reply. The rejecting steps are 4 (403), 5 and 6 (422) and 7 (RECOMMENDATION_MISMATCH, 422), so step 7 is left out. | Change the range to steps 4 to 7. | New |
| R-09 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u1-thin-slice/functional-design/rules.md > BR5.16 and BR5.13 | BR5.16 says the same approver's retry "같은 거부를 받으며". A 403 caused by an unreadable allow list (BR5.13) or a transient failure is not stored as an ExecutionRequest, so BR5.6 step 1 does not stop the retry, and it is judged again. The wording contradicts BR5.13 and the actual flow. | Say that a retry is judged again from the start and gets the same rejection only when the cause has not changed. | New |

> R-01 Reviewer note: BR5.12 now raises Incident.version in the same transaction that saves ExecutionResult(succeeded). BR8.3 polls by version and names this case. BR6.2 starts the RecoveryWatch from that discovery. W5 step 10, W6 step 1 and row T6a of the state table say the same. The BDD scenario "실행 성공이 저장된다" covers it. The agent-restart case is covered by BR8.3 (first poll covers all open incidents) and W8 step 2.

> R-02 Reviewer note: BR5.4 now saves one Decision per approver with a deterministic decisionId. The agent checks the allow list before saving (denied clicks leave only AuditEntry approval_denied). The executor re-checks Decision and approver permission from the store (BR5.5, BR5.6 step 2). BR5.9 and BR5.12 judge the match against the Decision that ExecutionRequest.decisionId points to. entities.md (Decision constraints, Incident to Decision 1:0..*) and the decisions.md ADR-009 amendment agree with this. The only leftover is the stale ER diagram in functional-spec.md, reported below as a new Minor finding.

> R-03 Reviewer note: The rollback value is now the pod template identifier (templateId), with the revision number kept for display only. BR3.4, BR5.7, BR5.11, BR5.12, entities.md (Action.value, ExecutionResult.observedValue) and the functional-spec scenarios all compare templateId. BR5.11 and BR5.12 no longer disagree.

> R-04 Reviewer note: BR6.1 now lowers the normal request floor to 0.5 per second, which matches the alert floor. It also says who generates the load (the U0 target-app loadgen) and its memory impact, and that a stopped loadgen means "판단 불가". decisions.md records the Q4 change. Q7 is reflected faithfully. See Suggestions for the unsourced load numbers.

> R-05 Reviewer note: RecoveryWatch.normalAtCompletion (in_range, out_of_range, unknown) is added in entities.md. BR6.2 sets it from a range query. BR6.6 maps out_of_range to recovered_after_action and in_range or unknown to natural_recovery. A BDD scenario covers it.

> R-06 Reviewer note: The deadline basis (the observation time of the 3-minute confirmation) and the T7-before-T8 priority are now defined in BR6.4. But row T8 and W6 step 4 describe the failure only as "the confirming observation is later than 10 minutes". They do not state the main failure path, where the metrics never get confirmed normal within 10 minutes. BR6.4 covers that path ("10분이 지났는데 확정하지 못했다"). The state table is declared the source of truth for transitions, so it should say the same.

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| sensor-traceability | Not run (it overwrites traceability.json, as the brief says). | Checked by hand instead. |
| traceability.json (read by hand) | All 53 upstream ACs are in coverage. Every OK target names an existing BR (BR1.1 to BR8.3). The N/A and Deferred rows name the owning unit or stage. The six reverse rows (BR6.6, BR7.4 to BR7.7, BR8.3) each have a reason. | Pass. No unexplained orphan rule. |
| Cross-document consistency (read by hand) | Enums, response codes (200, 202, 401, 403, 404, 409, 422), reason codes, the AuditEntry events used and the state labels agree across the three files. The exceptions are the minor items above. | Pass with the minor findings. |
| Hard constraints (read by hand) | No execution without approval: BR5.1 to BR5.6, BR5.10, BR5.15. No out-of-whitelist execution: BR5.6 to BR5.8. Approval-execution match: BR5.9 and BR5.12, judged against the Decision that ExecutionRequest.decisionId points to. A BDD scenario is written first for each. | Pass. |
| Q1 to Q8 faithfulness (read by hand) | Q1 (rollback only, "U1 미지원" rejection), Q2, Q3 (with the ADR-009 amendment), Q4 and Q7 (0.5 per second, recorded in decisions.md), Q5, Q6 (close reasons, host-only script) and Q8 (all three conditions) are reflected. | Pass. |

### Suggestions

- BR6.1 gives loadgen rates (about 3.8, 1.9 and 1.9 requests per second per service) and a memory figure (8Mi request, 32Mi limit, 293MB total from U0). Name the U0 artifact they come from, or mark them `[assumption]`, so a reader can check them.
- The alert request floor is written "0.5건/초 이상" in functional-spec.md Assumptions and "0.5건 초과" in decisions.md. The two readings only differ at exactly 0.5. Use one wording.
- BR5.7 allows a rollback target from the 5 most recent revisions "excluding the current one", while BR2.1 collects 5 revisions including the current one. Say whether the target candidates are 4 or 5.
- BR5.5 says a 401 leaves an AuditEntry, but the AuditEntry event list has no event for a token failure, and the BR5.6 reason codes do not cover it. Add an event or reason so the 401 and 404 cases can be recorded.

### Summary

The Critical finding R-01 and the Major findings R-02, R-03 and R-04 are fixed, and R-05 is fixed too. The three hard constraints, the traceability and Q1 to Q8 hold up under review. The open items are one Minor finding (R-06, the wording of T8 and W6 step 4 for the case where the metrics are never confirmed normal) and three new Minor wording and diagram inconsistencies. None of them blocks implementation, so a developer can build U1 from these documents.
