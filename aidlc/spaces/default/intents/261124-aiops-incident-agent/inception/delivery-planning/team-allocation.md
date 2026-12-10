# Team Allocation

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/delivery-planning/bolt-plan.md` (Bolt 순서). 이 파일만 열어도 읽히도록 Bolt와 mob을 아래에 풀어 적었습니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (Unit 정의)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work-dependency.md` (병렬 후보)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (제약: 1인 프로젝트)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/practices-discovery/team-practices.md` (팀 방식)
- `delivery-planning-questions.md` Q1~Q7 [Q1] [Q4]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 용어

- **Bolt**: Construction을 한 번 통과하는 한 묶음입니다. 하나 이상의 Unit을 설계부터 테스트까지 만들어 확인할 수 있게 끝냅니다.
- **mob**: 여러 명이 한 가지 일을 같은 시간에 함께 하는 방식입니다. 이 프로젝트는 1인 개발이라 사람 mob은 없고, 사람 한 명이 AI 개발 에이전트와 일합니다.
- **Program Board**: 팀이 둘 이상일 때 팀별 Bolt 배정을 한 표로 보는 방식입니다. 팀이 하나라 쓰지 않습니다.

## 팀 구성

- 팀은 하나입니다. 사람 한 명(개인 포트폴리오 프로젝트, 온콜 엔지니어이자 평가 운영자)이 모든 결정과 승인을 합니다. (requirements.md 제약)
- 이 워크플로우는 mvp 범위라 팀 구성 단계를 건너뛰었습니다. 그래서 모든 Bolt를 AI 개발 에이전트(aidlc-developer-agent)가 만들고, 사람이 각 단계의 승인과 확인을 합니다.

## Bolt와 담당

한 Unit씩 순서대로 만듭니다. 이 결정은 Units Generation에서 사람이 정했고, 이번 단계에서 Unit 하나가 Bolt 하나임을 확인했습니다. [Q4]

| Bolt | Unit | 만드는 쪽 | 사람이 하는 일 |
|------|------|-----------|----------------|
| B1 | U0 로컬 환경과 위험 확인 | AI 개발 에이전트 | 시작 전에 GitHub 저장소와 Bedrock 접근을 준비하고, 메모리 실측 결과와 대상 앱 전환을 판단 |
| B2 | U1 얇은 전체 흐름 | AI 개발 에이전트 | 시작 전에 Slack 앱과 전용 채널을 준비, 첫 조각 승인 |
| B3 | U3 승인과 실행 완성 | AI 개발 에이전트 | 단계별 승인 |
| B4 | U2 분석 완성 | AI 개발 에이전트 | 단계별 승인, 예비 정확도 확인 |
| B5 | U4 복구 감시와 장애 종료 경로 | AI 개발 에이전트 | 단계별 승인 |
| B6 | U5 평가 도구와 보고서 | AI 개발 에이전트 | 단계별 승인, 직접 대응 기준 시간 측정, 평가 회차 실행 |
| B7 | U6 EKS 시연 인프라 | AI 개발 에이전트 | 단계별 승인, 시연 때 수동 배포와 삭제, 예산 알림 설정 |

## 병렬성

- 같은 시간에 만드는 Bolt는 없습니다. U1 이후 U2~U5는 서로 의존하지 않아 동시에 만들 수 있는 후보이지만, 사람이 한 Unit씩 만들기로 했으므로 B3~B6은 순서대로 갑니다. [Q1] [Q4]
- 동시에 만들지 않으므로 IncidentLifecycleManager처럼 여러 Unit이 같은 구성 요소를 고치는 곳에서 같은 파일 충돌이 생기지 않습니다. (unit-of-work-dependency.md)

## 병목과 부하

- 사람 한 명이 모든 승인, 외부 준비(GitHub, Bedrock, Slack, AWS), 평가 회차의 직접 대응 측정을 맡습니다. 사람의 시간이 일정의 가장 좁은 곳입니다. [assumption]
- 사람이 준비해야 하는 외부 항목은 Bolt 시작 전에 끝나야 합니다(B1 전에 GitHub와 Bedrock, B2 전에 Slack, B7 전에 AWS 예산 알림). 상세는 `external-dependency-map.md`에 있습니다.

## Assumptions & Open Questions

- AI 개발 에이전트가 Bolt 하나를 혼자 만들고 사람이 단계별로 승인하는 방식은 mvp 범위의 기본값이며, 사람이 별도로 mob 구성을 바꾸지 않았습니다. [assumption]
- 사람의 시간 배분(하루 몇 시간)은 정하지 않았습니다. 일정 목표(2027년 1월 11~17일 첫 조각 완성)가 이 가정에 달려 있습니다. [assumption]
