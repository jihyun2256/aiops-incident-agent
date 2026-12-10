# Units Generation Questions

도메인 설계에서 확정한 구성 요소 13개(SlackInterface, IncidentLifecycleManager, SignalCollector, LlmGateway, CauseAnalyzer, SimilarCaseRetriever, PermissionChecker, ActionExecutor, RecoveryMonitor, IncidentRecordStore, ScenarioInjector, RoundRunner, ReportBuilder)를 구현 단위(Unit)로 묶는 방법을 정합니다. Unit은 따로 만들고 테스트할 수 있는 작업 덩어리입니다. 아래 답은 Unit 경계, 의존 방향, 첫 조각의 범위를 정하는 데 씁니다. 구현 순서와 우선순위는 이 단계가 아니라 Delivery Planning에서 정합니다.

**Mode:** chat

## Q1. [아키텍처] Unit 경계를 무엇을 기준으로 나눌까요?

A. 기능 묶음 기준: 기록과 상태, 분석, Slack과 승인, 조치 실행, 복구 감시, 평가 도구, 시연 인프라로 나눕니다(Unit 7개 안팎).
B. 구성 요소 한 개당 Unit 한 개로 나눕니다(Unit 13개 안팎).
C. 첫 조각(장애 주입 1개에서 알림, 분석, Slack 제안, 사람 승인, 기록까지)을 세로로 얇게 먼저 만들고, 나머지는 기능 묶음으로 나눕니다.
X. Other (please specify)

[Answer]: C. 첫 조각을 세로로 얇게 먼저 만들고, 나머지는 기능 묶음으로 나눕니다.

## Q2. [개발] 첫 Unit(얇은 전체 흐름)은 어디까지 만들까요?

A. 첫 Unit 하나가 이 흐름에 필요한 구성 요소를 최소 기능으로 모두 포함합니다. 이후 Unit이 각 구성 요소를 완성합니다.
B. 첫 Unit은 기록과 상태 전환만 만들고, 흐름 전체가 처음 도는 시점은 뒤쪽 Unit이 됩니다.
X. Other (please specify)

[Answer]: A. 첫 Unit 하나가 시나리오 (a)의 흐름에 필요한 구성 요소를 최소 기능으로 모두 포함합니다.

## Q3. [아키텍처] Unit 크기는 어느 쪽이 좋을까요?

A. 굵게: Unit 5~7개
B. 잘게: Unit 10개 이상
X. Other (please specify)

[Answer]: A. 굵게 5~7개로 나눕니다.

## Q4. [운영] 배포 모델은 어떻게 할까요?

A. 에이전트 쪽은 FastAPI 프로세스 하나로 배포하되, 조치 실행은 실행 전용 최소 권한 계정으로 분리하고, 평가 도구는 별도 프로세스(CLI 또는 잡)로 배포합니다.
B. 조치 실행(ActionExecutor)만 별도 서비스로 두고, 나머지 에이전트 구성 요소는 프로세스 하나로 배포합니다. 평가 도구는 별도입니다.
C. 모든 Unit이 독립 서비스로 배포됩니다.
X. Other (please specify)

[Answer]: B. 조치 실행은 별도 서비스(별도 Pod)로 분리하고 실행 전용 최소 권한 ServiceAccount를 붙입니다. 나머지 에이전트 구성 요소는 FastAPI 프로세스 하나에서 조회 전용 ServiceAccount로 실행하고, 평가 도구는 별도 프로세스로 둡니다. 실행 서비스는 요청을 받으면 Decision을 저장소에서 직접 다시 확인한 뒤 실행합니다.

## Q5. [개발] 서로 의존하지 않는 Unit을 동시에 만들 수 있게 할까요?

A. 가능한 한 병렬을 허용합니다. Unit 사이 계약은 Contract Design 단계에서 정하므로 이 단계에서는 의존 방향만 정합니다.
B. 위상 순서만 지켜 하나씩 만듭니다(병렬 없음).
X. Other (please specify)

[Answer]: B. 위상 순서를 지켜 하나씩 만듭니다.

## Q6. [운영] 시연 인프라와 CI를 별도 Unit으로 둘까요?

A. 별도 Unit(packaging)으로 둡니다. 대상 앱과 장애 주입 환경은 시연 인프라 Unit에 함께 둡니다.
B. 대상 앱과 장애 주입 환경은 평가 도구 Unit에 두고, kind, ArgoCD, GitHub Actions, Terraform은 별도 Unit(packaging)으로 둡니다.
C. Unit으로 만들지 않고 Code Generation과 CI 단계에서 다룹니다.
X. Other (please specify)

[Answer]: X. Other (please specify) 로컬 환경(kind, 경량 관측 구성, ArgoCD, 대상 앱, Chaos Mesh, GitHub Actions CI)은 첫 Unit 앞의 별도 Unit 0으로 둡니다. 미뤄 둔 위험 확인(메모리 실측, us-east-1 Bedrock Claude 호출 확인)과 대상 앱 전환 판단도 Unit 0에서 합니다. EKS 시연 인프라(Terraform)는 마지막 Unit으로 따로 둡니다.

## Q7. [아키텍처] Unit이 함께 쓰는 데이터 모양과 이벤트를 별도 Unit(spec)으로 둘까요?

A. 별도 spec Unit(공유 계약)으로 두고 다른 Unit이 이를 참조합니다.
B. 두지 않고 기록과 상태 Unit(IncidentRecordStore, IncidentLifecycleManager)이 공유 정의를 소유합니다.
X. Other (please specify)

[Answer]: X. Other (please specify) 별도 Unit을 만들지 않고, 공유 데이터 모양과 이벤트를 첫 Unit(얇은 전체 흐름)에서 별도 Python 패키지로 만들어 이후 Unit과 실행 서비스가 참조합니다.

## Q8. [개발] 첫 번째로 만드는 Unit이 환경 준비(U0)여도 괜찮을까요?

답하신 구성에서는 U0(로컬 환경과 위험 확인)이 의존 순서상 가장 먼저 옵니다. 그런데 팀 방식은 "의존 순서상 첫 Unit이 얇은 전체 흐름(시나리오 (a)의 알림부터 기록까지)을 실제로 돌려 보는 조각"이어야 하고, 그 확인 뒤에 사람이 첫 조각 승인을 합니다. U0은 환경만 준비하고 이 흐름을 돌리지 않습니다.

A. U0을 의존 순서상 첫 Unit으로 두되, 얇은 전체 흐름 확인과 첫 조각 승인은 U1에서 받습니다. U0은 환경 준비(packaging)로 보고 U1이 의존합니다. 이 경우 첫 조각 승인 전에 U0이 먼저 완료되고, 팀 방식의 "첫 Unit이 얇은 전체 흐름" 규칙에서 U0은 예외로 취급합니다.
B. U0의 최소 환경(kind 클러스터, 대상 앱, 장애 주입 1개)을 U1 안으로 합쳐 U1을 첫 Unit으로 만들고, 위험 확인과 나머지 환경(ArgoCD, 경량 관측, CI)은 U1의 일부 단계로 둡니다. Unit은 U1~U6 여섯 개가 됩니다.
X. Other (please specify)

[Answer]: A. U0을 첫 Unit으로 두고 U1이 U0에 의존합니다. 흐름 확인과 첫 조각 승인은 U1에서 받습니다. U0을 규칙의 예외로 두는 이유: (1) U0의 위험 확인(메모리 실측, Bedrock 호출 확인)과 대상 앱 전환 판단 결과가 U1의 기능 설계에 영향을 줄 수 있어 U1 설계 전에 확인을 끝내야 합니다. (2) U0에는 서비스 코드가 없으므로 "부품 연결을 일찍 확인한다"는 규칙의 취지는 U1에서 지켜집니다. U0은 환경 준비 Unit이므로 Construction 단계 중 해당하지 않는 단계(예: 기능 설계)는 생략하거나 간단히 처리합니다.

## Consolidated Summary Confirmation

- Unit 경계: 첫 조각을 세로로 얇게 먼저 만들고 나머지는 기능 묶음으로 나눕니다(Q1). Unit은 7개(U0~U6)로 굵게 나눕니다(Q3).
- 첫 Unit: U1 하나가 시나리오 (a)의 흐름(알림, 분석, Slack 제안, 승인, 기록)에 필요한 구성 요소를 최소 기능으로 모두 포함하고, 이후 Unit이 완성합니다(Q2).
- 공유 데이터 모양과 이벤트는 U1에서 별도 Python 패키지로 만들고 이후 Unit과 실행 서비스가 참조합니다(Q7).
- 배포: 조치 실행은 별도 Pod와 실행 전용 최소 권한 ServiceAccount, 실행 서비스는 Decision을 저장소에서 직접 다시 확인한 뒤 실행합니다. 나머지 에이전트 구성 요소는 FastAPI 프로세스 하나에서 조회 전용 ServiceAccount로, 평가 도구는 별도 프로세스입니다(Q4).
- 의존: 위상 순서를 지켜 한 Unit씩 만듭니다(Q5).
- U0: 로컬 환경(kind, 경량 관측, ArgoCD, 대상 앱, Chaos Mesh, GitHub Actions CI)과 위험 확인(메모리 실측, Bedrock 호출 확인), 대상 앱 전환 판단입니다. 첫 Unit이지만 예외로 둡니다. 이유는 위험 확인 결과가 U1 기능 설계에 영향을 줄 수 있고, U0에는 서비스 코드가 없어 연결 확인 규칙의 취지는 U1에서 지켜지기 때문입니다. 해당하지 않는 Construction 단계는 생략하거나 간단히 처리합니다(Q6, Q8).
- U6: EKS 시연 인프라(Terraform)입니다(Q6).

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
