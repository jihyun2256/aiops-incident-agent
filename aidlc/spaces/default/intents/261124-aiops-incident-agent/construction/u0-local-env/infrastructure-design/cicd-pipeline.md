# CI/CD Pipeline: U0 로컬 환경과 위험 확인

## Sources

- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/infrastructure-design/infrastructure-specification.md` (배치, ArgoCD, 이미지)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-design/security-design.md` (CI와 브랜치 보호, 비밀 값, 재생성)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/construction/u0-local-env/nfr-requirements/tech-stack-decisions.md` (NFR9.1, NFR7.2, NFR11.1)
- `aidlc/spaces/default/intents/261124-aiops-incident-agent/inception/contract-design/contract-summary.md` (계약 C3, C6)
- `infrastructure-design-questions.md` Q1, Q3 [Q1] [Q3]
- `[assumption]`은 사람이 아직 확정하지 않은 가정입니다.

## 범위

이 문서는 저장소의 CI(PR 검사)와 병합 시 배포 흐름의 설계입니다. 서비스 이미지는 U1부터 생기므로 U0에서는 PR 검사와 브랜치 보호, 태그 갱신 흐름의 틀을 만들고 이미지 빌드 단계는 서비스가 생기는 Unit이 채웁니다. EKS 배포는 시연 때 수동이며 U6에서 다룹니다.

## 파이프라인 단계

### PR (모든 PR에서 실행)

| 단계 | 내용 | 통과 기준 | 실패하면 |
|------|------|-----------|----------|
| 1. 체크아웃 | 저장소 가져오기 | - | 실패 |
| 2. Ruff | Python 린트와 포맷 검사 | 위반 없음 | PR 병합 불가 (필수 검사) |
| 3. pytest | 설정 검증 테스트: `config/versions.yaml` 읽기, 매니페스트의 버전과 `versions.yaml` 일치, 서비스 Pod 명세의 Secret 참조 점검(`check-secret-refs`). U1부터는 서비스 테스트와 커버리지 측정 추가 | 모두 통과 | PR 병합 불가 (필수 검사) |
| 4. 비밀 값 검사 | 공개 저장소의 secret scanning push protection이 push 단계에서 막음. CI에서는 추가로 비밀 값 패턴 검사를 한 번 더 실행 [assumption] | 발견 없음 | PR 병합 불가 |
| 5. Terraform 검사 (U6부터) | `terraform fmt -check`와 `terraform validate` | 통과 | PR 병합 불가 |

### 병합 후 (`main`에 병합되었을 때)

| 단계 | 내용 | 비고 |
|------|------|------|
| 6. 이미지 빌드 | 서비스 이미지를 빌드한다. 서비스가 생기는 U1부터. 이미지 빌드에서 비밀 값을 빌드 인자나 파일로 넘기지 않는다 | 공개 이미지라 비밀 값이 들어가면 안 됨 |
| 7. GHCR에 올리기 | 이미지를 커밋 SHA 태그로 GHCR에 올린다. 저장소와 이미지는 공개라 클러스터에 이미지 가져오기 비밀 값이 필요 없다 | Q1 |
| 8. 태그 갱신 | 매니페스트(`deploy/`)의 이미지 태그를 커밋 SHA로 고쳐 `main`에 반영한다. 반영 방식(직접 push 또는 자동 병합 PR)은 아래 "태그 갱신 커밋과 브랜치 보호"를 따른다. 이 변경이 이미지 빌드를 다시 실행하지 않게 루프 방지 규칙을 쓴다 | Q1 |
| 9. ArgoCD 반영 | ArgoCD가 `main`의 변경을 감지해 플랫폼 Application을 자동 동기화한다. 감시 대상 앱은 자동 동기화하지 않는다 | Q3 |

단계 7 직후 GHCR 패키지는 첫 게시 때 기본이 비공개이므로, 첫 이미지를 올린 뒤 사람이 패키지 가시성을 공개로 한 번 바꾼다(U1의 첫 이미지 게시 때). 이후 클러스터는 이미지 가져오기 비밀 값 없이 이미지를 받는다. [assumption]

### 태그 갱신 커밋과 브랜치 보호

`main`은 PR과 필수 검사(Ruff, pytest)를 요구하는 브랜치 보호(저장소 규칙, Rulesets)로 지킨다. 병합 뒤 단계 8의 태그 갱신 커밋은 PR 없이 `main`에 올라가야 하므로 충돌이 생긴다. 그리고 GitHub에서는 `GITHUB_TOKEN`으로 만든 push와 PR은 다른 워크플로를 실행시키지 않는다(재귀 방지). 이 두 사실을 전제로 세 가지 방식을 비교한다.

| 우선순위 | 방식 | 필수 검사와의 관계 | 비용과 확인할 것 |
|----------|------|---------------------|------------------|
| 1 (우선 검토) | 저장소 규칙(Rulesets)의 우회 허용 목록에 태그 갱신을 하는 주체를 하나만 둔다(Actions를 쓰는 GitHub 앱 또는 규칙이 허용하는 주체) | 직접 push는 필수 검사를 요구하지 않는다. 필수 검사 때문에 막히지 않는다 | 추가 PR과 CI가 없어 흐름이 단순하다. **개인 계정 저장소에서 `GITHUB_TOKEN`의 Actions를 우회 대상으로 둘 수 있는지는 확인되지 않았다.** 안 되면 우회용 앱 토큰(저장소 Actions 비밀 값)이 필요해지며 "CI는 `GITHUB_TOKEN`만 쓴다"는 원칙을 바꾼다 |
| 2 (차선) | 태그 갱신용 PR을 만들어 자동 병합한다 | 이 PR에는 `[skip ci]`나 경로 제외를 쓰지 않는다. Ruff와 pytest가 정상으로 돌아 필수 검사를 통과해야 병합된다 | `GITHUB_TOKEN`으로 만든 PR은 검사를 실행시키지 않으므로 검사를 실행시킬 수 있는 토큰(앱 토큰 또는 개인 접근 토큰)이 필요하다. PR과 CI가 한 번 더 돌아 흐름이 복잡해진다 |
| 3 (둘 다 막힐 때) | ArgoCD가 `main` 대신 이미지 태그만 담은 별도 브랜치(`deploy`)를 감시한다 | `deploy`는 브랜치 보호 밖이라 충돌이 없다 | "ArgoCD가 `main`을 감시"하는 팀 방식과 달라지므로 사람이 결정해야 한다. 이 선택은 하지 않았다 |

- 어느 방식이 이 저장소에서 가능한지는 U0 구현 때 확인한다. 1번을 먼저 시도하고 막히면 2번으로 가며, 3번은 사람이 팀 방식 변경으로 따로 결정해야 한다. [assumption]
- 루프 방지: 이미지를 빌드하는 워크플로(`push` on `main`)는 `paths-ignore: deploy/**`로 태그 파일 변경에는 다시 실행되지 않게 한다. 직접 push 방식(1번)에서는 커밋 메시지의 `[skip ci]`를 추가로 쓴다. PR 방식(2번)에서는 PR 검사(Ruff, pytest)를 건너뛰면 안 되므로 `[skip ci]`와 PR 트리거의 경로 제외를 쓰지 않는다.
- 동시 실행 제어: 태그 갱신 단계는 `concurrency: deploy-tags`(cancel-in-progress 끔)로 한 번에 하나만 실행하고, push가 거부되면 `main`을 다시 받아 다시 시도한다.
- 워크플로 권한은 단계마다 최소로 둔다. PR 검사 작업은 `contents: read`만, 태그 갱신 작업만 `contents: write`와 `packages: write`를 갖는다. [assumption]

## 배포 전략과 롤백

| 항목 | 설계 |
|------|------|
| 배포 전략 | 쿠버네티스 Deployment의 롤링 업데이트(기본). 블루-그린과 카나리는 이 규모에 맞지 않아 쓰지 않음 |
| 환경 승격 | 환경이 로컬 한 곳이라 승격 단계 없음. EKS 시연은 U6에서 수동 배포 |
| 롤백 | 태그 갱신 커밋을 `git revert`하고 병합하면 ArgoCD가 이전 태그로 되돌린다. 급하면 사람이 `main`을 되돌리는 PR을 올린다 |
| 시나리오 주입과 승인된 조치 | 감시 대상 앱은 자동 동기화를 끄므로 ArgoCD가 이를 되돌리지 않는다. 사람이 처음에 한 번 동기화하고 이후 기준 상태 복원은 평가 도구가 직접 한다 (Q3) |
| 플랫폼 구성의 수동 변경 | self-heal이 켜져 있어 클러스터에서 직접 바꾼 것은 저장소 상태로 되돌려진다. 바꾸려면 저장소를 고쳐 PR로 병합한다 |

## 비밀 값과 CI

| 항목 | 설계 |
|------|------|
| 저장소에 두는 것 | 값이 빠진 템플릿(`secrets.env.example`)과 스크립트. 실제 비밀 값은 두지 않는다 (NFR7.1) |
| CI가 쓰는 자격 | 기본은 `GITHUB_TOKEN`만 쓴다. AWS 자격 증명이나 Slack 토큰은 CI에 넣지 않는다. 태그 갱신 방식(위)에서 우회용 앱 토큰이나 검사를 실행시키는 토큰이 필요해지면 그 토큰만 저장소 Actions 비밀 값으로 둘 수 있으며, 그때 권한과 보관을 사람과 정한다 [assumption] |
| 커밋 방어 | 공개 저장소의 secret scanning push protection 활성(NFR7.2). 확인 결과를 U0 확인 기록에 남긴다 |
| 이미지 | 공개 이미지에 비밀 값이 없다. 비밀 값은 클러스터 Secret으로만 주입한다 |

## 단계와 통과 관문 요약

| 관문 | 시점 | 확인 |
|------|------|------|
| Ruff와 pytest 통과 | PR | 필수 검사로 병합 차단 (NFR9.1) |
| 비밀 값 검사 | push와 PR | 비밀 값 커밋 차단 (NFR7.2) |
| 사람의 PR 검토 | PR | 저장소 변경이 곧 Pod 명세 변경이므로 Secret 참조 점검과 함께 사람이 확인 (NFR7.6) |
| 태그 갱신 | 병합 후 | 직접 push 방식은 CI를 다시 실행하지 않고, PR 방식은 필수 검사를 통과해야 병합됨. 둘 다 이미지 빌드는 `deploy/` 변경에 다시 실행되지 않음 |

## Assumptions & Open Questions

- Rulesets에서 태그 갱신 주체의 우회를 허용하는 방식이 이 저장소(공개, 개인 계정)에서 가능한지는 구현 때 확인합니다. 안 되면 태그 갱신용 PR 자동 병합(검사를 실행시키는 토큰 필요)으로 바꾸고, 둘 다 막히면 사람이 `deploy` 브랜치 방식(팀 방식 변경)을 결정합니다. [assumption]
- 우회용 앱 토큰이나 검사를 실행시키는 토큰이 필요해지면 "CI는 `GITHUB_TOKEN`만 쓴다"는 원칙을 바꿉니다. 이때 그 토큰의 권한과 보관(저장소 Actions 비밀 값)을 U0 구현에서 사람과 정합니다. [assumption]
- CI의 비밀 값 패턴 검사 도구는 구현에서 정합니다. [assumption]
- EKS에서 GHCR을 그대로 쓸지 ECR로 바꿀지는 U6에서 정합니다. [Q1]
