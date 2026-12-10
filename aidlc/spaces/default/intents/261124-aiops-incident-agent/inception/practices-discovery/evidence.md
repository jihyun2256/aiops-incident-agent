# 근거 (Evidence)

## 확인한 자료

- `aidlc/spaces/default/memory/org.md` 의 다섯 섹션(Way of Working, Walking Skeleton, Testing Posture, Deployment, Code Style): 인터뷰의 제안 기본값으로 사용했습니다.
- `aidlc/spaces/default/memory/team.md`: 비어 있어 재실행 기준이 없습니다.
- `ideation/intent-capture/intent-statement.md`, `ideation/scope-definition/scope-document.md`: 프로젝트 사실(1인 포트폴리오, kind 후 EKS, Slack 승인, 하드 제약)을 가져왔습니다.
- 작업 폴더는 git 저장소가 아니어서 이력, CI 설정은 확인할 수 없었습니다. 그린필드이므로 리버스 엔지니어링 자료는 없습니다.
- 지원 에이전트는 참여하지 않았습니다(Collaborators: off). 기여 파일은 없습니다.

## 추론

- 리드 초안은 org.md 기본값과 1인 작업 규모를 근거로 trunk 기반 단일 `main`, test-after, 병합 시 kind 반영을 제안했습니다. 인터뷰에서 본인이 아래와 같이 일부를 바꿨고, 확정 내용은 인터뷰 결정이 우선합니다.

## 인터뷰 결정

- Q1 (Way of Working): `main`과 짧은 기능 브랜치(1~2일) 병용, PR에서 GitHub Actions 테스트와 린트 통과 필수, 새 git 저장소 초기화와 GitHub 원격 연결. 기준 브랜치는 `main`.
- Q2 (Walking Skeleton): 얇은 전체 흐름을 먼저 만든다.
- Q3 (Testing Posture): 하드 제약 3종(무승인 실행 0건, 범위 밖 실행 0건, 승인과 실행 일치 100%)은 BDD 시나리오 먼저, 통과가 병합 조건. 나머지는 test-after. Methodology는 custom.
- Q4 (Deployment): kind 안의 ArgoCD가 GitHub `main`을 감시하는 GitOps. EKS는 시연 때 수동 배포 후 Terraform destroy.
- Q5 (Code Style): Python(FastAPI), Ruff 포맷과 린트, PR에서 pytest. Terraform은 terraform fmt와 terraform validate.
- Q6 (규칙 승격): 기존 5개 규칙 모두 승격하고 ALWAYS 규칙 2개 추가(실행 직전 장애 상태와 승인자 권한 재확인, 승인 시 값 수정은 화이트리스트 범위 안에서만 허용하고 추천값과 수정값을 모두 기록). 최종 Mandated 5개, Forbidden 2개.
- Q7 (커버리지): 전체 코드에는 하한 없음. 승인 확인과 조치 실행 모듈에만 라인 커버리지 80%를 병합 조건으로 적용. 전체 커버리지는 PR마다 측정해 표시하되 병합 조건 아님.
- 통합 요약 확인: Looks correct.

## 해결되지 않은 불확실성

- 승인 확인과 조치 실행 모듈의 정확한 패키지 경로는 설계와 코드 생성 단계에서 정해지며, 80% 하한 적용 대상은 그때 확정해야 합니다.
- 하드 제약 시나리오 테스트를 실행하는 구체 도구(예: pytest-bdd)와 검증 명령은 Construction 시작 시 정합니다.
- 원격 저장소 이름과 GitHub Actions 워크플로 구성은 아직 정해지지 않았습니다.
