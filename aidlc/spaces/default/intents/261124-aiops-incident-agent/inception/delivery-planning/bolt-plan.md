# Bolt Plan

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work.md` (Unit 정의). Unit은 `U0`~`U6`으로 인용합니다.
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work-dependency.md` (의존 간선, 병렬 후보)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/units-generation/unit-of-work-story-map.md` (스토리 배정)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/user-stories/stories.md` (스토리 US, 인수 기준 AC)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/requirements-analysis/requirements.md` (FR, NFR)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/refined-mockups/mockups.md` (화면 M1~M13)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/domain-design/components.md` (구성 요소)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (계약 C1~C8)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/practices-discovery/team-practices.md` (팀 방식)
- `delivery-planning-questions.md` Q1~Q7 [Q1] [Q2] [Q3] [Q4] [Q5] [Q6] [Q7]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 읽는 법

- **Bolt**는 Construction을 한 번 통과하는 한 묶음입니다. 하나 이상의 Unit(독립적으로 구현할 수 있는 작업 단위)을 설계, 구현, 테스트까지 만들어 눈으로 확인할 수 있게 끝냅니다. 이 계획에서는 Unit 하나가 Bolt 하나입니다. [Q4]
- **얇은 전체 흐름(walking skeleton)**은 아키텍처가 실제로 이어지는지 보이는 가장 작은 끝에서 끝까지의 구현입니다. 이 계획에서는 B2(U1)가 그 Bolt입니다. [Q2]
- **확신 가설**은 그 Bolt를 끝내면 확인되는 사실입니다.
- 순서는 의존 관계(U1은 U0 뒤, U2~U5는 U1 뒤, U6은 U0과 U1 뒤)가 허용하는 범위 안에서 정했습니다. 위상 순서와 다른 선택은 `risk-and-sequencing-rationale.md`에 있습니다. 실제로 어떤 Unit을 먼저 만드는지는 워크플로우가 의존 관계와 사람이 고른 진행 방식으로 정하며, 이 문서의 순서는 그 근거입니다.

## Bolt 순서

| Bolt | Unit | 이름 | 얇은 전체 흐름 | 목표 시기 |
|------|------|------|----------------|-----------|
| B1 | U0 u0-local-env | 로컬 환경과 위험 확인 | 아니오 | 2026년 12월 셋째 주(15~21일) 안에 완료 [Q5] |
| B2 | U1 u1-thin-slice | 얇은 전체 흐름 | 예 | 설계는 12월 셋째 주 안에, 첫 조각 완성은 2027년 1월 둘째 주(11~17일) [Q5] |
| B3 | U3 u3-approval-execution | 승인과 실행 완성 | 아니오 | 미정 [assumption] |
| B4 | U2 u2-analysis | 분석 완성 | 아니오 | 미정 [assumption] |
| B5 | U4 u4-recovery-closure | 복구 감시와 장애 종료 경로 | 아니오 | 미정 [assumption] |
| B6 | U5 u5-evaluation | 평가 도구와 보고서 | 아니오 | 미정 [assumption] |
| B7 | U6 u6-eks-demo-infra | EKS 시연 인프라 | 아니오 | 미정 [assumption] |

B3~B7의 날짜는 B2 이후 실제 속도를 보고 정합니다. [assumption]

## Bolt 상세

### B1. U0 로컬 환경과 위험 확인

- **포함 Unit**: U0
- **얇은 전체 흐름 표시**: 아니오. 서비스 코드가 없는 환경 준비 Bolt입니다. 워크플로우가 이 Bolt에 첫 조각 승인 절차를 적용하면 확인 기준을 "로컬 환경이 모두 떴고, 메모리 실측과 Bedrock 호출 확인, 대상 앱 전환 판단이 끝났다"로 정해 통과시킵니다. [Q2]
- **Definition of Done**
  - kind 클러스터에 경량 관측 구성, PostgreSQL(pgvector 확장 포함, 경량 설정), ArgoCD, 대상 앱, Chaos Mesh가 모두 뜹니다.
  - 메모리 실측이 PostgreSQL을 포함해 끝나고 U0 환경(에이전트와 실행 서비스 제외)이 WSL2 상한 8GB 안에서 5GB 이하인지 결과가 기록됩니다(NFR6, 작업 관리자 VmmemWSL 값).
  - Amazon Bedrock us-east-1의 Claude 호출이 확인됩니다. 막히면 같은 계정의 다른 Claude 모델이나 다른 리전을 씁니다(다른 리전을 쓰면 NFR11도 함께 고칩니다). [Q6]
  - 대상 앱(기존 이커머스 MSA)이 kind에서 하루 안에 정상 구동하는지 판단이 끝납니다. 구동하지 못하면 Online Boutique로 전환합니다. [Q6]
  - GitHub Actions CI(Ruff, pytest)가 PR에서 한 번 통과합니다. 저장소 생성, git init, 첫 커밋은 이 Bolt 시작 전에 합니다. [Q6]
- **확신 가설**: 로컬 자원 안에 모든 구성이 들어가고, LLM을 호출할 수 있으며, 대상 앱이 쓸 만합니다. 이 결과가 U1 설계의 범위를 바꿀 수 있어 U1 설계 전에 끝냅니다. [Q7]
- **예상 시연**: 클러스터의 모든 Pod가 정상이라는 목록, 메모리 측정표, Bedrock 호출 응답 한 번, 대상 앱 응답 한 번.
- **스토리**: 직접 배정된 스토리 없음 (환경 준비 Unit, `unit-of-work-story-map.md`).

### B2. U1 얇은 전체 흐름 (얇은 전체 흐름 Bolt)

- **포함 Unit**: U1
- **얇은 전체 흐름 표시**: 예. 이 Bolt가 증명하는 아키텍처 부분은 알림 웹훅(C6), 에이전트와 별도 실행 서비스 Pod의 분리(C3), 같은 PostgreSQL 저장소를 쓰는 상태 전환(C1, C2), 에이전트의 저장소 변경 감지(C8), Slack 제안과 승인(C7)입니다.
- **Definition of Done**
  - 시나리오 (a)(잘못된 배포 후 오류율 급증)를 수동 스크립트로 주입하면 알림, 분석, Slack 제안, 사람 승인, 롤백 실행, 복구 확인, 기록까지 한 번 끝까지 돕니다. 이때 Slack 메시지에는 `[ 승인 ]`만 있습니다(거절, 자세히 보기는 U3). [Q3]
  - 하드 제약 세 가지(무승인 실행 0건, 범위 밖 실행 0건, 승인 내용과 실행 내용 일치율 100%)의 시나리오 테스트가 구현 전에 먼저 작성되어 통과합니다. (NFR2, team-practices Testing Posture)
  - 승인자 권한 확인, 실행 직전 상태 재확인, 화이트리스트 검증, 원자적 상태 전환, LLM 전송 전 마스킹이 최소판에서도 동작합니다. (`unit-of-work.md` U1 책임)
  - 같은 승인을 두 번 눌러도 조치가 한 번만 실행됩니다. (AC5.4.2)
  - 실행 서비스의 Pod 외부 접근이 막혀 있습니다(클러스터 내부만). (C3)
- **확신 가설**: 에이전트와 실행 서비스가 분리된 Pod로 같은 PostgreSQL을 쓰면서도 상태 전환이 한 번만 일어나고, 무승인 실행이 없습니다. Contract Design 검토에서 지적된 Major 세 건(Decision 중복, `[실행 중]` 재시작 복구 책임, RecoveryWatch 소유)을 이 Bolt의 Functional Design에서 풀 수 있는지 확인합니다. [Q7]
- **예상 시연**: 시나리오 (a)를 주입한 뒤 Slack에 올라온 메시지에서 승인을 누르면 롤백이 실행되고 `[복구 확인]`으로 바뀌며, 장애 기록 조회에서 알림부터 복구까지가 한 건으로 보입니다.
- **스토리**: US1.1, US1.2, US2.1(시나리오 (a)), US3.1, US3.2, US4.1, US4.3, US5.1, US5.2, US5.3, US5.4, US6.1, US7.1 (U1이 최소판으로 구현, 스토리 표의 "예").
- **크기에 대한 결정**: U1은 XL이며 사람이 받아들였습니다. 줄이는 방안은 Functional Design에서 "반드시 포함"과 "제외" 목록으로 최소 범위를 좁히는 것입니다. [Q5]
- **중간 목표**: 12월 셋째 주(15~21일)는 U0 완료와 U1 설계 완료이고, 첫 조각 완성은 2027년 1월 11~17일입니다. [Q5]

### B3. U3 승인과 실행 완성

- **포함 Unit**: U3
- **얇은 전체 흐름 표시**: 아니오
- **Definition of Done**
  - 거절(`[거절됨]`과 실제 조치 입력 모달), 자세히 보기(후보 3개와 유사 사례), 후보별 결정, 승인 확인 화면의 값 수정과 허용 범위 검사, 낮은 신뢰도 화면이 동작합니다. (US4.2, US4.3, US4.4, M5, M6, M10)
  - 15분 재알림과 30분 무응답 만료, 재시작 뒤 저장된 `[승인 대기]` 전환 시각 기준 이어 세기가 동작합니다. (AC4.1.4, AC4.1.5, AC7.3.3)
  - 재시작 뒤 `[실행 중]` 요청을 실제 상태와 비교해 확정합니다(실행 서비스가 맡는 방식은 Functional Design에서 확정). (C1 재시작 처리 표)
  - 승인 확인과 조치 실행 모듈의 라인 커버리지가 80% 이상입니다. (AC5.3.4, NFR9)
- **확신 가설**: 승인되지 않은 어떤 경로로도 실행되지 않고, 승인한 값과 실행한 값이 일치합니다. 평가 전에 안전 장치를 완성해 이후 Bolt가 그 위에서 돕니다. [Q1] [Q7]
- **예상 시연**: 거절 후 실제 조치 기록, 자세히 보기에서 2순위 후보 승인, 15분 재알림과 30분 만료, 에이전트 재시작 뒤 이어서 처리.
- **스토리**: US4.2, US4.4, US4.1(전체 라벨과 타이머), US4.3, US5.1~US5.4(완성), US7.3(승인 타이머 복원 부분).

### B4. U2 분석 완성

- **포함 Unit**: U2
- **얇은 전체 흐름 표시**: 아니오
- **Definition of Done**
  - 지표, 로그, 배포 이력 수집과 누락 소스 표시가 완성됩니다. (US1.2)
  - 원인 후보 상위 3개, 원인 유형, 신뢰도 기준값 적용, 조치 없음 표시(시나리오 (d))가 동작합니다. (US3.1~US3.3)
  - 마스킹, 건당 비용 상한 0.5달러, 외부 호출 제한 시간, 출력 형식 검증이 동작합니다. (US3.4, FR4.1, FR4.2)
  - 유사 사례 검색(pgvector)이 같은 원인 유형의 해결된 기록을 찾습니다. (FR3.2)
  - 같은 서비스와 같은 알림 규칙의 중복 알림은 10분 안에 다시 분석하지 않습니다. (AC1.1.2)
- **확신 가설**: 원인 후보가 4개 시나리오에서 원인 유형을 맞힐 수 있는지는 정확도 평가 전에 시나리오 (a)~(d)를 손으로 주입해 예비로 확인합니다. 통과 기준 70%, 90%의 본 판정은 B6의 평가 회차에서 합니다. [Q7]
- **예상 시연**: 시나리오 (a)~(d)를 각각 주입했을 때 Slack에 올라온 후보 3개, 신뢰도, 참조 사례 건수.
- **스토리**: US1.1(10분 중복 방지), US1.2, US3.1~US3.4, US10.1(시간이 남을 때).

### B5. U4 복구 감시와 장애 종료 경로

- **포함 Unit**: U4
- **얇은 전체 흐름 표시**: 아니오
- **Definition of Done**
  - 알림 지표의 정상 범위 진입과 이탈 관찰, 3분 유지 확인, 10분 기한, `[복구 실패]`, 지연 복구, 자동 회복이 동작합니다. (US6.1, US6.2)
  - 장애 종료 조건(복구 확정 또는 실제 조치 기록)과 기록 보관이 동작합니다. (US7.2)
  - 재시작 뒤 열린 RecoveryWatch를 복원합니다. 실행 완료 시각부터 10분 기한을 계산합니다. (C8, US7.3)
- **확신 가설**: 복구 판정이 3분 유지, 10분 기한, 재시작을 거쳐도 맞습니다. 이 판정이 평가의 복구 시간 측정 근거가 됩니다.
- **예상 시연**: 복구 확정, 복구 실패, 지연 복구, 자동 회복 각각의 Slack 메시지 변화와, 에이전트 재시작 뒤에도 이어지는 감시.
- **스토리**: US6.1(완성), US6.2, US7.2, US7.3.

### B6. U5 평가 도구와 보고서

- **포함 Unit**: U5
- **얇은 전체 흐름 표시**: 아니오
- **Definition of Done**
  - 시나리오 4개의 주입과 정답 기록, 회차 운영(시나리오마다 유효 시도 5회), 기준 상태 복원, 무효 처리와 재주입, 표본 부족 판정이 동작합니다. (US2.1, US2.2)
  - 정확도, 복구 시간, 통제 지표, 채택 비율, 비용 집계와 통과, 미달, 보류 판정, 보고서 Markdown과 그래프, 한 줄 요약 게시가 동작합니다. (US8.1~US8.6)
  - 장애 기록과 비용 기록은 읽기 전용 뷰로만 읽습니다. (C4)
- **확신 가설**: 통과 기준을 수치로 판정할 수 있고, 첫 회차 비용이 회차당 약 10달러 안에 들어옵니다. 첫 회차 실제 비용으로 이후 회차 수를 정합니다. (US8.6)
- **예상 시연**: 한 회차 20건을 돌린 뒤 보고서 파일과 채널 한 줄 요약.
- **스토리**: US2.1, US2.2, US8.1~US8.6.

### B7. U6 EKS 시연 인프라

- **포함 Unit**: U6
- **얇은 전체 흐름 표시**: 아니오
- **Definition of Done**
  - Terraform 코드가 `terraform fmt`와 `terraform validate`를 통과하고, 장애 기록 저장소용 RDS(PostgreSQL)를 포함합니다.
  - 월 50달러 예산 알림이 설정되어 있고, 시연 후 destroy가 동작합니다. (US9.1)
  - 시연에 평가 도구(U5)까지 배포할지는 이 Bolt 시작 전에 정합니다. [assumption] (`unit-of-work.md`)
- **확신 가설**: kind에서 동작하는 구성이 EKS에서도 같은 방식으로 동작하고 비용이 예산 안에 있습니다. (NFR11)
- **예상 시연**: EKS에 배포한 시나리오 (a) 실행과 시연 후 리소스 삭제 확인.
- **스토리**: US9.1.

## Assumptions & Open Questions

- B3~B7의 날짜는 정하지 않았습니다. B2의 실제 속도를 본 뒤 정합니다. [assumption]
- IncidentLifecycleManager를 B2, B4(U2), B3(U3), B5(U4)가 이 순서로 확장하는 점은 한 Unit씩 만들기 때문에 같은 파일 충돌이 생기지 않습니다. 순서가 U3, U2, U4로 바뀌어도 한 Unit씩이면 마찬가지입니다. [assumption]
- 워크플로우가 의존 순서상 첫 Unit인 U0에 첫 조각 승인 절차를 적용할지는 Construction 시작 때 드러납니다. 적용되면 B1의 확인 기준을 위 정의로 통과시킵니다. [Q2] [assumption]
- 평가 회차 수는 첫 회차의 실제 LLM 비용을 본 뒤 정합니다. (FR9.7)
- Contract Design 검토에서 열린 Major 세 건(R-01 Decision 중복과 `decisionId` 생성 규칙, R-02 `[실행 중]` 재시작 복구 책임, R-03 RecoveryWatch와 Timer 소유)과 Minor 네 건(R-04~R-07)은 B2(U1)와 B3(U3)의 Functional Design에서 풀어야 합니다. [assumption]
