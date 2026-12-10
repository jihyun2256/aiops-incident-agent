# Unit Dependencies

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (Unit 정의)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md` (구성 요소 사이 의존과 이벤트)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/decisions.md` (ADR-001~ADR-010)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md`
- `units-generation-questions.md` Q1~Q8 [Q5] [Q7] [Q8]

이 문서는 무엇이 무엇에 의존하는지(위상)만 정합니다. 만드는 순서와 임계 경로는 Delivery Planning이 정합니다.

## 의존 그래프

한 Unit이 의존한다는 것은 그 Unit의 코드나 테스트가 만들어지고 통과하려면 의존 대상 Unit의 코드가 필요하다는 뜻입니다. 실제 코드 의존만 간선으로 둡니다.

```mermaid
graph TD
  U1[U1 u1-thin-slice] --> U0[U0 u0-local-env]
  U2[U2 u2-analysis] --> U1
  U3[U3 u3-approval-execution] --> U1
  U4[U4 u4-recovery-closure] --> U1
  U5[U5 u5-evaluation] --> U1
  U6[U6 u6-eks-demo-infra] --> U0
  U6 --> U1
```

<!-- Text fallback: U1은 U0에 의존한다. U2, U3, U4, U5는 각각 U1에 의존한다. U6은 U0과 U1에 의존한다. 순환이 없다. -->

| Unit | 의존 대상 | 이유 |
|------|-----------|------|
| U0 u0-local-env | 없음 | 환경과 위험 확인이라 다른 Unit의 코드가 필요 없습니다. |
| U1 u1-thin-slice | U0 | 대상 앱, 장애 주입 환경, kind 클러스터 위에서 흐름을 돌립니다. 위험 확인 결과가 U1 설계에 영향을 줍니다. [Q8] |
| U2 u2-analysis | U1 | U1의 공유 패키지와 장애 기록 저장소 위에서 수집, 분석, 장애 생성 규칙을 완성합니다. |
| U3 u3-approval-execution | U1 | U1의 공유 패키지(후보와 Decision 모양)와 장애 기록 저장소 위에서 승인과 실행, 상태 전환을 완성합니다. 후보 3개와 유사 사례는 공유 패키지의 데이터 모양으로 읽으므로 U2의 코드 없이 시험할 수 있습니다. |
| U4 u4-recovery-closure | U1 | U1의 공유 패키지와 장애 기록 저장소 위에서 복구 판정과 종료를 완성합니다. 실행 완료 이벤트는 U1의 공유 패키지에 정의된 모양을 씁니다. |
| U5 u5-evaluation | U1 | 장애 기록 저장소를 읽기 전용으로 읽고(ADR-003) 공유 패키지의 데이터 모양을 씁니다. |
| U6 u6-eks-demo-infra | U0, U1 | U0의 환경 구성과 U1의 컨테이너 이미지가 필요합니다. |

## 통합 지점

| 지점 | 제공 Unit | 사용 Unit | 내용 |
|------|-----------|-----------|------|
| 공유 데이터 모양과 이벤트 패키지 | U1 | U2, U3, U4, U5, 실행 서비스 | Incident, Decision 등 엔티티 모양과 IncidentCreated, IncidentStatusChanged, ReminderDue, RecoveryWatchStarted, RecoveryStateRequested, RecoveryObserved 이벤트. [Q7] |
| 장애 기록 저장소 | U1 | U2, U3, U4, U5 | 트랜잭션 저장과 버전 비교 갱신. 평가 도구는 읽기 전용입니다. (ADR-002, ADR-003) |
| 승인 처리 트랜잭션 | U3 | U4 | ActionExecutor가 연 트랜잭션 안에서 IncidentLifecycleManager가 상태를 전환합니다. 두 구성 요소의 계약은 Contract Design에서 정합니다. (ADR-009) |
| 실행 서비스 요청 | U1 최소판, U3 완성판 | 에이전트 프로세스 | 에이전트가 별도 Pod의 실행 서비스에 요청을 보내고, 실행 서비스는 Decision을 저장소에서 직접 다시 확인합니다. [Q4] |
| 지표 조회 | U1 최소판, U2 완성판 | U4 | RecoveryMonitor가 SignalCollector로 알림 지표의 현재 값과 꺼져 있던 구간의 범위를 조회합니다. (ADR-007) |
| 한 줄 요약 게시 | U3 | U5 | ReportBuilder가 SlackInterface에 회차 요약 게시를 요청합니다. (ADR-003) 이 호출은 U1의 최소 SlackInterface 위에서 시험하고, U3의 완성판을 쓸지는 Contract Design에서 확인합니다. |
| 환경과 대상 앱 | U0 | U1, U5, U6 | kind 클러스터, 대상 앱, Chaos Mesh 위에서 흐름과 평가를 돌립니다. |

## 같은 구성 요소를 여러 Unit이 확장하는 곳

IncidentLifecycleManager는 U1이 최소판을 만들고 U2(장애 생성 규칙), U3(상태 전환 표와 승인 타이머, 실제 조치 기록), U4(복구 판정과 종료)가 각각 완성합니다. 이 Unit들 사이에는 간선이 없지만 같은 구성 요소의 코드를 고칩니다. 같은 파일을 함께 고치지 않도록 하는 방법은 Delivery Planning이 정합니다.

## 병렬 개발 기회

U1이 끝나면 U2, U3, U4, U5는 서로 간선이 없어 동시에 만들 수 있는 후보 묶음입니다. U6은 U0과 U1이 끝나면 가능합니다. 실제로 동시에 만들지 한 Unit씩 만들지, 어떤 순서로 만들지는 Delivery Planning이 정합니다. 사람이 Q5에서 한 Unit씩 만들겠다고 한 결정도 그 단계에서 순서로 다룹니다. [Q5]

## 첫 조각

의존 순서상 맨 앞에는 환경 준비 Unit U0이 오고, 얇은 전체 흐름을 돌리는 Unit은 U1입니다. U0은 서비스 코드가 없는 환경 준비 Unit이며, 의존 순서상 첫 Unit이 흐름을 돌려 보는 규칙의 예외입니다. 예외의 이유는 위험 확인(메모리 실측, Bedrock 호출 확인)과 대상 앱 전환 판단이 U1의 기능 설계에 영향을 줄 수 있고, U0에 서비스 코드가 없어 부품 연결을 일찍 확인한다는 취지가 U1에서 지켜지기 때문입니다. 흐름 확인과 첫 조각 승인은 U1에서 받습니다. U1은 U0이 마련한 환경 위에서 시나리오 (a)의 알림부터 기록까지를 최소 기능으로 실제로 돌립니다. [Q2] [Q8]

```yaml
units:
  - name: u0-local-env
    kind: packaging
    depends_on: []
  - name: u1-thin-slice
    kind: service
    depends_on: [u0-local-env]
  - name: u2-analysis
    kind: service
    depends_on: [u1-thin-slice]
  - name: u3-approval-execution
    kind: service
    depends_on: [u1-thin-slice]
  - name: u4-recovery-closure
    kind: service
    depends_on: [u1-thin-slice]
  - name: u5-evaluation
    kind: service
    depends_on: [u1-thin-slice]
  - name: u6-eks-demo-infra
    kind: packaging
    depends_on: [u0-local-env, u1-thin-slice]
```
