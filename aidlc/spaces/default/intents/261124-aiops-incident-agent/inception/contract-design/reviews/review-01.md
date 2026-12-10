## Review

**Verdict:** NOT-READY
**Reviewer:** aidlc-architecture-reviewer-agent
**Date:** 2026-12-10T06:54:09Z
**Iteration:** 1
**Verdict Dictated:** no

### Findings

| ID | Severity | Location | Finding | Required action | Status |
|---|---|---|---|---|---|
| R-01 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md > C3 (본문 설명, openapi), C1 state_transitions, 열린 질문 표 첫 행 | 승인 처리가 "Decision 저장"과 "전환 + ExecutionRequest 저장" 두 트랜잭션으로 나뉘었는데, 같은 승인을 두 번 누를 때(FR5.5) 어떻게 Decision 하나로 모이는지 계약에 없습니다. 멱등 키는 `decisionId`인데, 이 ID를 누가 어떻게 만드는지(클릭마다 새로 만드는지, 장애와 후보로 정해지는지) 적혀 있지 않습니다. 클릭마다 새 ID가 생기면 Decision이 둘 저장되고, 처음 것을 에이전트가 재요청하는 동안 수정값이 담긴 두 번째 것이 먼저 전환에 성공해 실행될 수 있습니다. 이러면 사람이 마지막으로 확인한 값과 다른 값이 실행될 수 있어 NFR2의 "승인 내용과 실행 내용 일치율 100%"가 위험합니다. 기존 ADR-009 구조에서는 한 트랜잭션이라 이 틈이 없었습니다. C3의 접수 응답도 이미 다른 Decision이 전환에 성공한 경우를 구분하지 않습니다. | 장애 한 건에 유효한 승인 Decision은 하나뿐이라는 규칙(예: 장애당 승인 Decision 유일 제약)과 `decisionId` 생성 규칙을 C1 또는 C2에 명시하세요. 두 번째 Decision은 거절하거나 첫 Decision으로 수렴한다고 적고, 이 상황을 NFR2 시나리오 테스트 대상에 넣으세요. | New |
| R-02 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md > C1 재시작 처리 표의 `[실행 중]` 행, C3, 경계 실패 표 | 재시작 처리 표는 "에이전트가 재시작하면" 기준인데, `[실행 중]` 행은 에이전트가 쿠버네티스 실제 상태를 조회해 "적용 안 됨이면 `[실행 실패]`로 전환"하게 합니다. 실제 실행은 별도 Pod인 실행 서비스가 하므로, 에이전트만 재시작되고 실행 서비스가 아직 실행 중이면 에이전트가 "미적용"으로 보고 `[실행 실패]`를 먼저 쓸 수 있고, 뒤이어 실행이 완료되어 상태와 실제 클러스터가 어긋납니다. 반대로 실행 서비스가 재시작될 때 `대기`/`전송` 상태에 멈춘 ExecutionRequest를 누가 확정하는지는 표에 없습니다. components.md는 이 확정 책임을 ActionExecutor에 두었는데 이 계약은 그 책임을 실행 서비스로 옮기지 않았습니다. 또한 에이전트는 분석 권한만 가져야 하는데(실행 권한 분리), 이 행은 에이전트가 실행 결과를 쓰게 합니다. | `[실행 중]` 복구 책임을 실행 서비스 쪽으로 옮기세요(실행 서비스 재시작 시 `대기`/`전송` ExecutionRequest 확정, R-08 방식). 에이전트는 `[실행 중]`에서 읽기만 하고 일정 시간이 지날 때까지 실패로 전환하지 않는다는 규칙과 그 시간 값을 정하세요. | New |
| R-03 | Major | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md > C8 (scope, on_change), C1 events, 재시작 처리 표 `[복구 확인]` 행 | 실행 완료와 실행 실패 전환은 실행 서비스가 저장소에 쓰고 에이전트는 2초 주기 조회로 알게 됩니다. 그런데 (1) 실행 완료 전환과 같은 트랜잭션에서 RecoveryWatch, Timer를 누가 만드는지 정하지 않았습니다. 에이전트가 조회 뒤에 만든다면, 만들기 전에 에이전트가 죽을 경우 `[복구 확인]` 상태인데 RecoveryWatch가 없고, 재시작 처리 표는 "열린 RecoveryWatch를 복원"만 말하므로 이 경우를 다루지 않습니다. (2) C8은 "마지막으로 확인한 버전보다 바뀐 건"만 대상으로 하고 "바뀐 전환을 보고" 이벤트를 만든다고 하지만, 전환 이력을 저장하는 엔티티가 C1에 없어, 2초 안에 두 번 이상 바뀐 장애는 중간 전환을 볼 수 없습니다. (3) 승인 15분 재알림과 30분 만료 Timer가 에이전트 시작 전에 이미 필요한 경우(실행 서비스가 쓴 `[승인 대기]` 아님)는 문제없지만, `[실행 중]`으로 바뀐 장애의 승인 Timer를 취소하는 주체가 적혀 있지 않습니다. | 실행 완료 전환 트랜잭션에서 RecoveryWatch를 함께 만든다고 하거나, 조회가 현재 상태와 ExecutionResult를 보고 없는 RecoveryWatch를 만들어 내는 규칙(재시작 처리 표의 `[복구 확인]` 행 포함)을 적으세요. 중간 전환을 건너뛰어도 상태만으로 이벤트를 만들 수 있다고 명시하거나 AuditEntry 같은 이력을 조회 근거로 지정하고, 상태가 바뀔 때 대기 중인 승인 Timer를 닫는 주체를 정하세요. | New |
| R-04 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md > ActionExecutor behaviour와 IncidentLifecycleManager behaviour, aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work-dependency.md > 통합 지점 "승인 처리 트랜잭션" | 계약은 ADR-009의 한 트랜잭션 구조를 두 트랜잭션으로 바꿨지만, 상류 문서(components.md의 한 트랜잭션 서술, 의존 문서의 "ActionExecutor가 연 트랜잭션" 통합 지점)는 그대로입니다. 열린 질문 표도 ADR-009를 고칠지 확인을 요청한 채로 남았습니다. 이 구조는 실행 전에 Decision, 권한, 상태 전환 성공을 요구하므로 NFR2와 NFR3의 "무승인 실행 0건"은 지켜진다고 봅니다. 다만 ActionExecutor 구성 요소가 에이전트와 실행 서비스 둘로 나뉘는 경계(누가 Decision을 쓰고 누가 전환하는지)는 계약 문서에 한 줄도 없어 구현자가 components.md를 따르면 계약과 어긋납니다. | 승인 게이트에서 ADR-009를 두 트랜잭션 구조로 고치는지 결정하고, ActionExecutor의 에이전트 쪽(권한 확인, Decision 저장)과 실행 서비스 쪽(재확인, 전환, 실행) 책임 분담을 C3에 적으세요. | New |
| R-05 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md > C3 설명, C2 access | 실행 서비스는 "승인자 권한(PermissionChecker)을 저장소에서 직접 다시 확인"한다고 되어 있는데, 허용 목록은 저장소가 아니라 설정 파일 하나가 단일 출처입니다(components.md PermissionChecker). 별도 Pod인 실행 서비스가 같은 파일을 어떻게 읽는지(같은 ConfigMap 공유 여부)가 계약에 없습니다. 읽지 못하면 "권한 없음"이므로 안전한 쪽으로 실패하지만, 목록 변경이 두 프로세스에 다르게 반영되면 버튼은 통과하고 실행이 403이 되는 일이 생깁니다. 또한 C2는 실행 서비스에 DB 전체 read-write를 주어 실행 권한 최소화 취지와 어긋납니다. | 허용 목록 전달 방식을 한 줄로 정하고, 실행 서비스의 DB 권한을 필요한 테이블(Decision 읽기, Incident, ExecutionRequest, ExecutionResult, AuditEntry 쓰기)로 좁히세요. | New |
| R-06 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md > C1 contract_version, 계약 소유 규칙 > 버전 | 에이전트와 실행 서비스는 별도 Pod이라 GitOps 배포에서 이미지가 동시에 바뀌지 않습니다. 이전 버전을 유지하지 않고(Q6) 상태 전환 표를 양쪽이 각자 코드로 갖는데, 실행 시점에 두 쪽의 `contract_version`이 같은지 확인하는 규칙이 없습니다. 버전이 다르면 전환 표가 달라 한 쪽이 허용한 전환을 다른 쪽이 거절하거나 반대가 될 수 있습니다. | 저장소에 스키마 버전을 기록하고 시작 시 일치하지 않으면 실행 서비스와 에이전트가 기동하지 않거나 전환을 거절한다고 적으세요. | New |
| R-07 | Minor | aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md > C5와 열린 질문 표 C5 행, C6 openapi | C5의 제공 Unit은 U3인데 U5는 U3에 의존하지 않아(의존 문서 그래프) U5의 시험 근거가 "대체 서버"와 U1 최소 SlackInterface 가정에만 있습니다. C6 웹훅은 중복 알림(같은 서비스와 알림 규칙)의 응답 규칙과 저장소 장애 시 5XX 응답이 없고, 호출자 인증 없이 클러스터 내부 접근에만 의존합니다. | C5는 U1 최소판이 제공하는 계약인지 확정하세요. C6에는 중복 알림에도 202를 돌려주는지와 저장소 장애 때의 응답을 적고, 내부 접근 제한 방식(NetworkPolicy 등)을 계약이나 Functional Design 과제로 지정하세요. | New |

### Validation Tool Results

| Tool | Result | Interpretation |
|---|---|---|
| 도구 없음 (이 단계 정의에 검증 도구가 전달되지 않음) | 실행하지 않음 | 구성 요소 이름, 엔티티 속성, 이벤트 목록을 components.md, 의존 문서와 직접 대조했고, C1 엔티티와 이벤트 6개는 일치했습니다. Unit 의존 순환은 없습니다. |

### Summary

C1부터 C8까지 경계와 엔티티, 이벤트는 상류 문서와 일치하며, 승인 없이 실행되지 않는다는 보장은 전환 성공 조건으로 유지됩니다. 다만 ADR-009를 두 트랜잭션으로 나누면서 생긴 틈(중복 Decision, 실행 중 복구 책임, 실행 완료 뒤 RecoveryWatch 생성 주체)이 계약에 없어 구현자가 추측해야 하므로, 사람이 승인하기 전에 위 세 가지를 확인해야 합니다.
