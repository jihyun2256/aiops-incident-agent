# Risk and Sequencing Rationale

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/delivery-planning/bolt-plan.md` (Bolt 순서와 정의). 이 파일만 열어도 읽히도록 Bolt와 용어를 아래에 풀어 적었습니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work-dependency.md` (의존 그래프, 위상 순서)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (Unit 정의, 크기)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (NFR2, NFR3, NFR6, NFR11)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md` (스토리와 인수 기준)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (계약과 열린 질문)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/practices-discovery/team-practices.md` (팀 방식)
- `delivery-planning-questions.md` Q1~Q7 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6] [Q7]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 용어

- **Bolt**: Construction을 한 번 통과하는 한 묶음입니다. 하나 이상의 Unit을 설계부터 테스트까지 만들어 확인할 수 있게 끝냅니다. 이 계획에서는 Unit 하나가 Bolt 하나입니다(B1=U0, B2=U1, B3=U3, B4=U2, B5=U4, B6=U5, B7=U6). [Q4]
- **얇은 전체 흐름(walking skeleton)**: 아키텍처가 끝에서 끝까지 이어지는지 보이는 가장 작은 구현입니다. B2(U1)가 그 Bolt입니다.
- **위험 우선(risk-first)**: 불확실성이 큰 일을 먼저 해서 뒤의 일이 그 결과 위에 서게 하는 순서 기준입니다(Boehm의 Spiral Model).
- **WSJF**: 가치와 시급성과 위험 감소를 작업 크기로 나눈 점수로 순서를 매기는 모델입니다. 이 계획에서는 쓰지 않았습니다.

## 사용한 기준

얇은 전체 흐름 먼저, 그다음 위험 우선입니다. [Q1]

- **얇은 전체 흐름 먼저(Cockburn)**: 팀 방식이 정했습니다. 알림에서 기록까지 한 번 돌려 아키텍처(에이전트와 별도 실행 서비스, 공유 PostgreSQL, Slack, LLM)가 이어지는지 먼저 봅니다. (team-practices.md Walking Skeleton)
- **위험 우선(Boehm)**: 얇은 전체 흐름 뒤에는 가장 치명적인 위험부터 다룹니다. 이 프로젝트에서 가장 치명적인 위험은 AI가 승인 없이 또는 승인과 다르게 실행하는 것입니다. [Q7]
- **WSJF는 쓰지 않았습니다**: 1인 프로젝트이고 Unit이 7개뿐이라 점수 계산이 순서를 바꾸지 않습니다. [Q1]

## 순서와 이유

| 순서 | Bolt | Unit | 이 자리에 오는 이유 |
|------|------|------|----------------------|
| 1 | B1 | U0 | 모든 Unit의 선행 조건입니다. 메모리(PostgreSQL 포함), Bedrock 호출, 대상 앱 구동은 U1의 범위를 바꿀 수 있는 위험이라 U1 설계 전에 확인합니다. [Q7] |
| 2 | B2 | U1 | 얇은 전체 흐름입니다. 실행 서비스 분리, 공유 저장소, 상태 전환이 이어지는지와 하드 제약 세 가지의 최소판을 먼저 확인합니다. |
| 3 | B3 | U3 | 하드 제약 세 가지(무승인 실행 0건, 범위 밖 실행 0건, 승인과 실행 일치율 100%)를 완성합니다. 이 프로젝트의 안전 위험이 가장 큰 곳이라 분석 정확도보다 먼저 합니다. [Q1] [Q7] |
| 4 | B4 | U2 | 분석 완성입니다. 안전 장치가 완성된 뒤에 분석 품질을 올리면 정확도 측정이 안전한 환경 위에서 이루어집니다. |
| 5 | B5 | U4 | 복구 판정과 종료입니다. 평가의 복구 시간 측정 근거라 평가 도구보다 먼저 합니다. |
| 6 | B6 | U5 | 평가 도구입니다. U2, U3, U4가 있어야 통과 기준을 실제로 판정할 수 있습니다. |
| 7 | B7 | U6 | EKS 시연입니다. kind에서 완성한 구성을 옮기는 일이라 마지막입니다. 월 50달러 예산을 쓰는 시연 기간을 줄입니다. |

## 위상 순서와의 비교

- 위상 순서(의존 그래프가 허용하는 순서)는 U0 → U1 → {U2, U3, U4, U5 어느 순서든} → U6(U6은 U0과 U1 뒤면 어디든)입니다.
- 이 계획의 순서(U0 → U1 → U3 → U2 → U4 → U5 → U6)는 위 허용 범위 안에 있어 의존 간선을 어기지 않습니다.
- 위상 순서에서 고른 부분: U2~U5의 순서(U3, U2, U4, U5)와 U6을 마지막에 둔 것입니다. 이유는 위 표와 같습니다. [Q1]
- 순서가 정해져도 같은 시간에 만드는 Bolt는 없습니다. 한 Unit씩 만들기로 한 결정입니다. [Q4]

## 첫 조각 승인 절차 처리

mvp 범위는 얇은 전체 흐름을 먼저 만들고 사람이 승인하는 절차를 둡니다. 의존 순서상 첫 Unit은 서비스 코드가 없는 U0이고, 흐름을 실제로 돌리는 Unit은 U1입니다. 이 계획은 구성을 그대로 두고, 이 절차가 U0에 적용되면 U0의 확인 기준을 "로컬 환경이 모두 떴고, 메모리 실측과 Bedrock 호출 확인, 대상 앱 전환 판단이 끝났다"로 정해 통과시킵니다. 흐름 확인과 첫 조각 승인은 U1에서 받습니다. [Q2] 이 방식은 U1이 XL인 점을 더 키우지 않는 대신, 첫 Unit에 적용되는 절차를 뜻에 맞게 해석한다는 비용이 있습니다. 해석이 맞지 않으면 사람이 Units Generation으로 돌아가 U0을 U1에 합치는 대안을 쓸 수 있습니다.

## 위험 목록

| 위험 | 가능성 | 영향 | 완화 |
|------|--------|------|------|
| 로컬 메모리 부족: WSL2 상한 8GB 안에서 U0 환경이 5GB 이하여야 하고, 나머지로 에이전트와 실행 서비스가 돌아야 함 (NFR6) | 중간 | 높음 | B1에서 PostgreSQL을 포함해 실측합니다. 모자라면 관측 보존 기간과 한도를 낮추고 대상 앱을 Online Boutique로 전환합니다. [Q7] |
| 에이전트와 실행 서비스의 상태 전환이 어긋나 무승인이나 승인과 다른 실행이 일어남 (NFR2) | 중간 | 치명적 | B2에서 하드 제약 시나리오 테스트를 구현 전에 먼저 작성합니다. Contract Design 검토의 Major 세 건(Decision 중복, `[실행 중]` 재시작 복구 책임, RecoveryWatch 소유)을 U1 Functional Design에서 풀고, B3에서 완성합니다. [Q7] |
| U1이 XL이라 첫 조각이 일정 안에 끝나지 않음 | 높음 | 높음 | 12월 셋째 주 목표를 "U0 완료와 U1 설계 완료"로 낮췄고 첫 조각 완성은 2027년 1월 11~17일입니다. U1 설계에서 최소 범위를 좁힙니다. 첫 조각의 Slack 버튼은 `[ 승인 ]`만 둡니다. [Q3] [Q5] |
| Bedrock Claude 접근이 막히거나 us-east-1에서 안 됨 | 중간 | 높음 | B1 시작 전에 확인합니다. 막히면 같은 계정의 다른 Claude 모델이나 다른 리전을 씁니다. 다른 리전을 쓰면 NFR11도 함께 고칩니다. [Q6] |
| 분석 정확도가 70%에 못 미침 | 중간 | 중간 | B4에서 시나리오 (a)~(d)를 손으로 주입해 예비 확인합니다. 본 판정은 B6에서 합니다. 신뢰도 기준값은 평가 결과로 조정합니다. (FR3.3) |
| 평가 비용이 월 50달러 예산을 넘음 | 중간 | 중간 | 건당 비용 상한 0.5달러와 회차당 약 10달러 최대치를 지키고, 첫 회차 실제 비용을 본 뒤 회차 수를 정합니다. (FR3.5, FR9.7) |
| 외부 준비(GitHub, Slack, AWS)가 Bolt 시작 시점에 안 되어 있음 | 낮음~중간 | 중간 | 사람이 Bolt 시작 전에 준비합니다. 항목별 대안은 `external-dependency-map.md`에 있습니다. [Q6] |

## Assumptions & Open Questions

- 위험의 가능성과 영향은 이 단계에서 정한 판단이며 실측으로 검증된 값이 아닙니다. [assumption]
- 첫 조각 승인 절차가 U0에 어떻게 적용되는지는 Construction 시작 때 드러납니다. [Q2] [assumption]
- U1 크기를 줄이는 구체 방안은 U1 Functional Design에서 정합니다. [Q5]
