# Unit and Story Map

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md` (스토리 US 29개)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (Unit 정의)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work-dependency.md` (의존)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md` (구성 요소 소유)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md`
- `units-generation-questions.md` Q1~Q8

## 읽는 법

스토리마다 한 줄이며, 한 줄에 이름이 나온 Unit은 모두 그 스토리의 인수 기준을 자기 Functional Design에서 다룹니다. 여러 Unit은 `;`로 구분하고 처음 나온 Unit이 그 스토리를 완성하는 Unit입니다. 뒤에 나온 Unit은 그 스토리의 일부(주로 U1의 최소판)를 구현합니다. 얇은 전체 흐름에 들어가는 스토리는 U1이 최소판으로 구현합니다.

## 스토리 배정

| Story | Unit | Directory |
|-------|------|-----------|
| US1.1 | U1; U2 | u1-thin-slice; u2-analysis |
| US1.2 | U2; U1 | u2-analysis; u1-thin-slice |
| US2.1 | U5; U1 | u5-evaluation; u1-thin-slice |
| US2.2 | U5 | u5-evaluation |
| US3.1 | U2; U1 | u2-analysis; u1-thin-slice |
| US3.2 | U2; U1 | u2-analysis; u1-thin-slice |
| US3.3 | U2 | u2-analysis |
| US3.4 | U2 | u2-analysis |
| US4.1 | U3; U1 | u3-approval-execution; u1-thin-slice |
| US4.2 | U3 | u3-approval-execution |
| US4.3 | U3; U1 | u3-approval-execution; u1-thin-slice |
| US4.4 | U3 | u3-approval-execution |
| US5.1 | U3; U1 | u3-approval-execution; u1-thin-slice |
| US5.2 | U3; U1 | u3-approval-execution; u1-thin-slice |
| US5.3 | U3; U1 | u3-approval-execution; u1-thin-slice |
| US5.4 | U3; U1 | u3-approval-execution; u1-thin-slice |
| US6.1 | U4; U1 | u4-recovery-closure; u1-thin-slice |
| US6.2 | U4 | u4-recovery-closure |
| US7.1 | U1 | u1-thin-slice |
| US7.2 | U4 | u4-recovery-closure |
| US7.3 | U4; U3 | u4-recovery-closure; u3-approval-execution |
| US8.1 | U5 | u5-evaluation |
| US8.2 | U5 | u5-evaluation |
| US8.3 | U5 | u5-evaluation |
| US8.4 | U5 | u5-evaluation |
| US8.5 | U5 | u5-evaluation |
| US8.6 | U5 | u5-evaluation |
| US9.1 | U6 | u6-eks-demo-infra |
| US10.1 | U2 | u2-analysis |

## 여러 Unit에 걸치는 관심사

| 관심사 | Unit | 내용 |
|--------|------|------|
| 하드 제약 세 가지(무승인 실행 0건, 범위 밖 실행 0건, 승인과 실행 일치율 100%) | U1; U3; U5 | U1이 최소판에서 지키고, U3이 완성하며, U5가 집계합니다. |
| 민감 정보 마스킹과 비용 상한 | U1; U2 | LlmGateway를 U1이 최소판으로, U2가 완성합니다. |
| 상태 라벨과 메시지 갱신 | U1; U3; U4 | U1이 최소 라벨, U3이 전체 라벨 표시와 무응답 만료 라벨, U4가 복구 관련 라벨(복구 확인, 복구 실패, 자동 회복)을 완성합니다. |
| 공유 데이터 모양과 이벤트 패키지 | U1 | 이후 모든 Unit이 참조합니다. |
| 로컬 환경과 위험 확인 | U0 | 스토리가 직접 배정되지 않는 환경 준비 Unit이며 U1의 선행 조건입니다. |

## 검증

- 스토리 29개가 모두 한 줄 이상에 배정되었습니다.
- U0~U6 일곱 Unit이 모두 이 표나 관심사 표에 나옵니다. U0은 환경 준비 Unit이라 직접 배정된 스토리가 없습니다.
