# Team-Level Rules

> This team's affirmed practices and corrections. Loaded after `org.md` as
> strict-additive guidance.
> Populated by the practices-discovery affirmation gate. Edit at the gate,
> not directly.

## Way of Working

- `main`과 짧은 기능 브랜치를 함께 씁니다. 기능 브랜치는 1~2일 안에 PR로 병합합니다. [Q1]
- PR에서 GitHub Actions로 테스트와 린트를 실행하고, 둘 다 통과해야 병합합니다. [Q1]
- 현재 작업 폴더는 git 저장소가 아니므로 저장소를 새로 초기화하고 GitHub 원격 저장소를 연결합니다. [Q1]
- 커밋은 지금 있는 브랜치에서 하며, 기능 브랜치는 위 방식에 따라 만듭니다.
- **Integration branch**: main

## Walking Skeleton

- 얇은 전체 흐름(walking skeleton)을 먼저 만듭니다. [Q2]
- 첫 조각은 장애 주입 1개에서 알림, 분석, Slack 제안, 사람 승인, 기록까지 이어지는 흐름이며, 중간 목표는 12월 셋째 주입니다. [scope]
- 확인 방법과 검증 명령은 Construction 시작 시 사람이 정하며, 여기서 정하지 않습니다.

## Testing Posture

- **Methodology**: custom
- **Methodology evidence**: 하드 제약(무승인 실행 0건, 범위 밖 실행 0건, 승인 내용과 실행 내용 일치율 100%)은 시나리오를 먼저 작성하는 BDD로 검증하고, 나머지는 구현 후 테스트를 작성하는 test-after로 진행한다고 본인이 확정했습니다. 두 방식을 섞으므로 custom입니다. [Q3]
- **Ordering**: 하드 제약 세 가지는 구현 전에 시나리오를 먼저 작성하고 그 통과를 병합 조건으로 하며, 나머지 계층은 구현한 뒤 테스트를 작성합니다.
- 전체 코드에는 커버리지 하한을 두지 않습니다. [Q3, Q7]
- 승인 확인과 조치 실행 모듈(승인자 권한 확인, 실행 직전 상태 재확인, 화이트리스트 검증, 실행)에만 라인 커버리지 80% 하한을 병합 조건으로 적용합니다. [Q7]
- 전체 커버리지는 PR마다 측정해 표시하되 병합 조건은 아닙니다. [Q7]
- LLM 호출은 테스트에서 대체(mock)할 수 있어야 하며, 구체 방식은 설계 단계에서 정합니다.

## Guard Policy

<!-- Affirmed by the team. Mode: strict, relaxed, or off. Strict here holds for every intent, whatever one person asks in chat; relaxed or off here applies to every intent whose policy came from its scope, unless project.md or the person sets another; changing this line changes it. A section under the retired Change Control heading, written by an earlier release, is still read. -->

## Deployment

- 개발과 검증은 kind 로컬 클러스터에서 하고, kind 안의 ArgoCD가 GitHub 저장소의 `main`을 감시해 병합 시 반영합니다(GitOps). [Q4]
- EKS는 시연 때 수동으로 배포하고, 시연 후 Terraform destroy로 삭제합니다. [Q4, intent-statement Q13]
- EKS는 월 50달러 안의 예산과 예산 알림을 전제로 합니다. [scope C11]
- 조치 실행 권한은 분리하고, 승인된 화이트리스트 조치(롤백, 재시작, 스케일 조정)만 실행합니다. [scope C6]

## Code Style

- 구현 언어는 Python(FastAPI)입니다. [Q5]
- 포매터와 린터는 Ruff, 테스트는 pytest를 쓰고 PR에서 실행합니다. 린트나 테스트가 실패하면 병합하지 않습니다. [Q5]
- Terraform 코드는 terraform fmt와 terraform validate를 실행합니다. [Q5]
- 이름 규칙은 Python 관용(snake_case 등)을 따릅니다.
- 비밀 값은 코드에 두지 않고 환경 변수 또는 비밀 관리 도구를 씁니다. LLM에 보내기 전 민감 정보 마스킹을 거칩니다. [scope C10]
## Forbidden

<!-- Team-specific forbidden patterns -->

## Mandated

<!-- Team-specific mandates -->

## Corrections

<!-- Self-learning loop appends here. -->
