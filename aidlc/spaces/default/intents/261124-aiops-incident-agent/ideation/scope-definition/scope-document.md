# Scope Document

## 근거 문서

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/ideation/intent-capture/intent-statement.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/ideation/feasibility/feasibility-assessment.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/ideation/feasibility/constraint-register.md`
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/ideation/feasibility/raid-log.md`
- `scope-definition-questions.md` (Q1~Q5)

## 최소 실행 범위 (MVP)

첫 버전은 **주입한 장애 시나리오 3개에서, AI가 원인 후보와 조치를 Slack으로 제안하고 사람이 승인한 화이트리스트 조치만 실행되며, 그 결과가 기록되어 다음 분석에 유사 사례로 쓰이는 흐름**이 동작하고, 그 효과를 수치로 보여 주는 것입니다. (intent-statement.md, Q1, Q2)

## 범위 안 (In)

| ID | 기능 | 우선순위 | 첫 버전 기준 | 근거 |
|----|------|---------|-------------|------|
| C1 | 지표·로그 수집과 알림 발생 | Must | 트레이스 수집 제외 | 초안 FR-1, constraint-register TC-04 |
| C2 | 장애 시나리오 주입 | Must | 3개로 시작해 늘림 | 초안 FR-2, Q2 |
| C3 | 원인 분석: 지표, 로그, 배포 이력으로 원인 후보 상위 3개와 근거, 신뢰도 제시 | Must | 알림 후 1분 이내 Slack 도착 목표 | 초안 FR-3, intent-statement.md |
| C5 | Slack 조치 제안과 승인/거절, 거절 시 실제 수행 조치와 결과 입력 | Must | 직접 입력은 최소 형태(텍스트 모달) | 초안 FR-5, Q4 |
| C6 | 승인된 화이트리스트 조치(롤백, 재시작, 스케일 조정)만 실행, 실행 권한 분리 | Must | 사람이 직접 입력한 조치는 화이트리스트 안이라도 실행하지 않음 | 초안 FR-6, Q4, constraint-register TC-05, TC-06 |
| C7 | 장애 기록과 감사 기록 저장 (알림, AI 추천, 사람의 선택, 실행 결과, 복구 시간) | Must | 누가 무엇을 결정했는지 추적 가능 | 초안 FR-7, 감사 요구 |
| C8 | 해결된 장애 기록을 유사 사례로 검색해 다음 분석에 반영 | Must | 학습 효과를 보여 주는 핵심 기능 | 초안 FR-8, Q1 |
| C9 | 평가: 상위 1개 정답률, 복구 시간과 비교 기준, 통제 지표, 신뢰도 보정, 채택·수정·거절 비율 | Must | 비교 기준은 같은 시나리오를 AI 없이 대응해 측정 | 초안 FR-9, intent-statement.md |
| C10 | LLM 전송 전 민감 정보 마스킹 | Must | 테스트 데이터만 쓰지만 실무 적용을 가정 | constraint-register RC-02 |
| C11 | EKS 시연 배포와 삭제, 예산 알림 | Must | 마지막 단계에서 시연 기간에만 운영, 월 50달러 안 | intent-statement.md, constraint-register OC-03 |
| C4 | 런북 참조 | Should | 시간이 남으면 추가 | 초안 FR-4, Q1 |

## 범위 밖 (Out)

| 항목 | 근거 |
|------|------|
| 롤백, 재시작, 스케일 조정 밖의 조치를 AI가 실행 | intent-statement.md |
| 사람 승인 없는 완전 자동 실행 | intent-statement.md |
| 사람이 Slack에서 직접 입력한 조치의 시스템 실행 | Q4 |
| 모델 파인튜닝 (개선은 사례 축적과 검색 방식으로만) | intent-statement.md |
| 다중 클러스터, 멀티 클라우드 | intent-statement.md |
| Slack 이외의 알림·승인 채널 | intent-statement.md |
| 트레이스 수집 (EKS 단계의 확장 항목) | constraint-register TC-04 |
| 위험 추천 건수 지표 | intent-statement.md |

## 순서와 중간 목표

1. **위험 확인**: Bedrock 모델 호출 확인, 경량 구성의 메모리 실측, 감시 대상 앱의 하루 안 구동 판단. (Q3, feasibility-assessment.md 판단 시점)
2. **끝까지 이어지는 흐름**: 시나리오 1개로 알림부터 기록까지 연결. **중간 목표는 12월 셋째 주**이며, 이때 시연 영상과 블로그 첫 글을 작성합니다. (Q3, Q5)
3. **넓히기**: 시나리오 3개, 유사 사례 반영, 평가 회차 측정. (Q2)
4. **EKS 시연**: 마지막 단계에서 시연 기간에만 운영한 뒤 삭제. (intent-statement.md)

기능별 확정 마감은 없습니다. (Q5)

## 가치 흐름

```mermaid
flowchart LR
  A["장애 주입"] --> B["지표·로그 수집과 알림"]
  B --> C["민감 정보 마스킹"]
  C --> D["원인 분석 (유사 사례 참조)"]
  D --> E["Slack 제안"]
  E --> F{"사람의 결정"}
  F -->|"승인"| G["화이트리스트 조치 실행"]
  F -->|"거절"| H["실제 수행 조치와 결과 입력"]
  G --> I["장애 기록과 감사 기록"]
  H --> I
  I --> J["평가 지표 집계"]
  I --> D
```

<!-- Text fallback: 장애 주입 -> 지표·로그 수집과 알림 -> 민감 정보 마스킹 -> 원인 분석(유사 사례 참조) -> Slack 제안 -> 사람의 결정. 승인이면 화이트리스트 조치 실행, 거절이면 실제 수행 조치와 결과 입력. 두 경우 모두 장애 기록과 감사 기록으로 저장되고, 기록은 평가 지표 집계와 다음 원인 분석의 유사 사례로 쓰입니다. -->

## 일정 대비 범위 확인

- 중간 목표(12월 셋째 주)까지 약 3~4주이며, 이 안에 처음 다루는 관측 도구, 장애 주입, LLM 연동을 거쳐야 해 빠듯합니다. 전체 일정(1~2개월)과는 충돌하지 않습니다. (Q5, feasibility-assessment.md)
- 시나리오를 3개로 시작하고 런북 참조를 Should로 둔 것이 일정 위험을 줄이는 주된 조치입니다. (Q1, Q2)

## Assumptions & Open Questions

- 중간 목표 시점의 일정 압박은 위험으로만 기록하며, 범위 조정이 필요한지는 위험 확인 단계가 끝난 뒤 판단합니다. [assumption]
