## Review

**Verdict:** NOT-READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md > IncidentLifecycleManager responsibilities, RecoveryMonitor behaviour, RecoveryWatch entity; decisions.md > ADR-006, ADR-007 | 복구 기한 타이머의 소유자가 둘로 갈라져 있습니다. ADR-006은 "15분, 30분, 10분 타이머, 3분 유지"를 IncidentLifecycleManager가 소유한다고 쓰고, IncidentLifecycleManager의 책임 목록에도 "10분 복구 기한 타이머"가 있습니다. 그런데 RecoveryMonitor의 behaviour는 "실행 완료 후 10분 안에 3분 유지를 확인하지 못하면 복구 실패로 전환을 요청한다"와 "3분 확인을 처음부터 다시 센다"를 스스로 판정하고, RecoveryWatch에 holdStartedAt을 둡니다. 10분 기한이 두 곳에서 계산되면 에이전트 재시작 때 어느 쪽이 이어서 세는지 정해지지 않고(AC7.3.3), 두 구성 요소가 서로 다른 시각에 복구 실패를 요청할 수 있습니다. 사람이 확정한 결정 [Q6]("타이머는 IncidentLifecycleManager가 소유")과도 어긋납니다. | 10분 기한과 3분 유지 타이머를 한 구성 요소에만 둡니다. 예를 들어 Timer(10분 기한)는 IncidentLifecycleManager가 소유하고 만료를 이벤트로 알리며, RecoveryMonitor는 지표가 정상 범위인지 판정만 하도록 책임을 나눕니다. 3분 유지 타이머를 RecoveryMonitor에 둔다면 ADR-006 문구를 고치고, RecoveryWatch가 재시작 후 어떻게 복원되는지(어디에 저장되는지)를 components.md에 적습니다. | New |
| R-02 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md > ReportBuilder depends_on, behaviour ("정답 판정은 시나리오에 기록된 정답 원인 유형과 ... 일치") | ReportBuilder가 정답 판정에 ScenarioDefinition(correctCauseType, correctActionType)이 필요한데, 이 엔티티의 소유자인 ScenarioInjector에 대한 depends_on이 없습니다. RoundRunner의 Attempt는 scenarioId만 갖고 있어서 정답 원인 유형을 읽을 방법이 카탈로그에 나와 있지 않습니다. 구현하는 사람이 정답 값을 어디서 가져올지 추측해야 합니다. | ReportBuilder가 ScenarioInjector(읽기 전용)에 의존한다고 depends_on과 dependents, 다이어그램, 요약 표에 추가합니다. 또는 RoundRunner가 정답 값을 Attempt에 담아 돌려준다고 정하고 그 계약을 적습니다. | New |
| R-03 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md > LlmGateway entities (LlmCallLog), ReportBuilder depends_on LlmGateway, ExecutionRequest vs Decision / ExecutionResult | "장애 기록은 IncidentRecordStore 하나가 소유한다" [Q2]와 "평가 도구는 읽기 전용" [Q3]이 설계에서 일관되게 지켜지지 않습니다. (1) LlmCallLog(비용, 시도, 결과)가 LlmGateway 안에 있고 ReportBuilder가 LlmGateway를 직접 호출해 읽습니다. 평가 도구가 에이전트 쪽 구성 요소를 호출하는 경로이며 읽기 전용이라는 제약도 적혀 있지 않습니다. (2) ExecutionRequest(approverId, aiValue, finalValue, outcome)가 ActionExecutor에 있는데, 같은 값이 Decision(aiValue, finalValue, decidedBy)과 ExecutionResult(outcome)에도 있어, 통제 지표(승인 내용과 실행 내용 일치율 100%)를 계산할 때 어느 쪽이 기준인지 정해지지 않았습니다. (3) Timer, AnalysisRun, RecoveryWatch, SignalSnapshot도 해당 구성 요소가 소유하는데 어디에 저장되어 재시작 후 복원되는지 적혀 있지 않습니다. | 비용 기록은 IncidentRecordStore를 통해 읽도록 하거나, LlmGateway의 조회가 읽기 전용임을 명시합니다. ExecutionRequest와 Decision, ExecutionResult 중 승인과 실행 값의 기준이 되는 엔티티를 하나로 정하고 나머지는 참조만 하게 합니다. 재시작 후 복원이 필요한 엔티티(Timer, RecoveryWatch)가 저장되는 위치를 한 줄로 적습니다. | New |
| R-04 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md > SlackInterface depends_on, ActionExecutor depends_on, IncidentRecordStore Decision entity | 거절 결정과 승인 결정의 기록 경로가 정해지지 않았습니다. Decision(kind, decidedBy, aiValue, finalValue)은 IncidentRecordStore가 소유하지만, 이를 쓰는 구성 요소가 어디에도 명시되어 있지 않습니다. SlackInterface는 거절을 IncidentLifecycleManager에 전환 요청으로만 보내고(저장소에는 실제 조치 기록만 씀), ActionExecutor는 "승인, 실행 결과, AI 추천값과 최종 값을 저장한다"고만 되어 있습니다. 거절과 "값 수정 후 승인"의 감사 기록(누가 언제 무엇을)이 비는 경로가 생깁니다. 감사 추적은 이 시스템의 승인 통제의 근거입니다. | 승인, 거절, 값 수정 각각의 Decision을 쓰는 구성 요소를 정해 behaviour와 depends_on에 적습니다. 예를 들어 거절은 IncidentLifecycleManager가 전환과 함께 기록하거나, SlackInterface가 저장소에 직접 기록한다고 명시합니다. | New |
| R-05 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md > ActionExecutor behaviour, IncidentLifecycleManager dependents | ActionExecutor가 상태를 확인(sync)한 뒤 쿠버네티스 API를 호출하고, 그 뒤에 "실행 중" 전환을 요청하는 순서가 정해지지 않았습니다. 확인과 전환이 분리되면 같은 승인이 동시에 두 번 오는 경우 둘 다 확인을 통과할 수 있습니다(중복 실행 방지는 idempotencyKey만 언급). | 실행 전에 "실행 중" 전환을 먼저 성공시키고(거절되면 실행하지 않음) 그 뒤 호출한다고 순서를 적습니다. 구체 방식은 Functional Design으로 넘겨도 됩니다. | New |
| R-06 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md > Assumptions & Open Questions (승인 허용 목록), SlackInterface behaviour, ActionExecutor behaviour | 허용 목록 검사가 SlackInterface(버튼 단계)와 ActionExecutor(실행 직전)에 모두 있는데 목록의 소유자와 위치가 미정입니다. 두 곳이 서로 다른 목록을 읽으면 버튼은 열리는데 실행은 거절되는 상황이 생깁니다. | 목록을 읽는 단일 출처를 정하고, 실행 가능 여부의 최종 판단은 ActionExecutor에만 있다고 명시합니다. | New |
| R-07 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md > RecoveryMonitor 분리 (ADR-007), SlackInterface 분리 (ADR-008) | 두 분리 모두 구성 요소 경계로는 타당합니다. 다만 RecoveryMonitor는 판정 규칙을 갖지만 타이머와 전환 규칙은 IncidentLifecycleManager에 있어 첫 번째 Major 항목이 정리되지 않으면 분리의 이점(규칙 변경 이유가 다르다)이 사라집니다. SlackInterface는 문제 없습니다. | 첫 번째 Major 항목을 정리한 뒤에도 RecoveryMonitor가 타이머를 가지지 않는다면 별도 구성 요소로 유지하고, 가지게 된다면 ADR-007의 "합칠 수 있다" 옵션을 다시 검토합니다. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| (none listed) | 해당 없음 | 검증 도구가 없어 yaml 카탈로그를 직접 읽어 확인했습니다. 이름은 고유하고, 참조된 구성 요소는 모두 선언되어 있으며, 자기 의존은 없고, depends_on과 dependents는 대칭입니다. 모든 엔티티는 소유자와 식별자가 하나씩 있고 references.entity는 owned_by 구성 요소 아래에 선언되어 있으며, 의존 그래프는 비순환입니다. 인프라는 external_dependencies에만 있습니다. 구조 규칙 위반은 찾지 못했고, 위 Major 항목은 모두 의미상 일관성에 대한 것입니다. |

### Summary

yaml 카탈로그는 구조 규칙을 모두 만족하지만, 사람이 확정한 경계 결정([Q2], [Q3], [Q6])이 설계 안에서 일관되게 전달되지 않습니다. 복구 기한 타이머의 이중 소유, ReportBuilder의 정답 값 경로 누락, 기록 소유와 읽기 전용 경계의 예외, 결정 기록 경로 부재 네 건은 개발자가 추측해야 하는 부분이므로 승인 전에 고치는 것을 권합니다.
