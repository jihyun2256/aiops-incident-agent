# Infrastructure Design Questions: U0 로컬 환경과 위험 확인

U0의 인프라 설계는 로컬 kind 환경(kind, PostgreSQL, Prometheus와 Alertmanager, Loki, ArgoCD, Chaos Mesh, 대상 앱, GitHub Actions CI)의 배치, 자원 배분, 관측, CI 파이프라인을 정합니다. 이전 단계에서 이미 정한 것(비밀 값, 접근 권한, 백업, 측정, 재생성 순서, 도구 선택)은 다시 묻지 않습니다. 산출물은 `infrastructure-specification.md`, `monitoring-design.md`, `cicd-pipeline.md`, `traceability.json`입니다. 아직 정하지 않은 세 가지만 묻습니다.

**Mode:** chat

## Q1. [개발] 서비스 컨테이너 이미지는 어디에 두고 클러스터가 어떻게 가져올까요?

U1 이후 에이전트, 실행 서비스, 평가 도구가 컨테이너 이미지로 배포됩니다. ArgoCD는 저장소 `main`의 매니페스트를 반영하는데, 매니페스트가 가리키는 이미지가 클러스터에서 받아져야 합니다. 환경을 지우고 한 명령으로 다시 만들어도(NFR11.1) 이미지가 남아 있어야 합니다. EKS 시연에서는 ECR을 쓰게 됩니다.

A. 로컬 레지스트리 컨테이너를 호스트(WSL의 Docker)에 하나 띄우고 kind 노드가 이를 가져오게 합니다(kind 문서의 권장 구성). 이미지는 호스트에서 빌드해 그 레지스트리에 올리고, 클러스터를 지우고 다시 만들어도 레지스트리와 이미지가 남습니다. 메모리는 약 50MB 정도 더 씁니다.
B. GitHub Actions가 병합 때 이미지를 GHCR(GitHub 컨테이너 저장소)에 올리고, 매니페스트의 이미지 태그를 커밋 SHA로 고쳐 ArgoCD가 반영합니다. 진짜 GitOps에 가깝지만 비공개 저장소면 클러스터에 이미지 가져오기 비밀 값이 하나 더 필요하고 CI 단계가 늘어납니다.
C. 호스트에서 이미지를 빌드해 `kind load`로 노드에 직접 넣습니다. 레지스트리가 없어 가장 단순하지만 클러스터를 다시 만들 때마다 이미지를 다시 넣어야 하고 `up` 한 명령에 빌드와 로드를 포함해야 합니다.
X. Other (please specify)

[Answer]: B. 저장소와 GHCR 이미지를 공개로 두어 이미지 가져오기 비밀 값 없이 씁니다. 병합 시 GitHub Actions가 이미지를 빌드해 GHCR에 올리고, 매니페스트의 이미지 태그를 커밋 SHA로 고쳐 커밋하면 ArgoCD가 반영합니다. 태그 갱신 커밋이 CI를 다시 실행하지 않도록 [skip ci] 또는 매니페스트 경로 제외 규칙을 둡니다. 이유는 "병합 시 반영"을 GitOps로 지키기로 한 Practices Discovery 결정과 맞추기 위해서입니다. EKS에서도 GHCR을 그대로 쓸지, ECR로 바꿀지는 U6에서 정합니다.

## Q2. [운영] Prometheus와 Loki는 데이터를 얼마나 보관할까요?

보관 기간이 길수록 메모리와 디스크를 더 씁니다(NFR6: U0 환경 5GB 이하, 디스크 여유 10GB 이상). 이 시스템이 지표와 로그를 쓰는 곳은 분석 입력(알림 전후 수십 분)과 복구 판단(10분 기한)이고, 평가 결과는 장애 기록 저장소(PostgreSQL)에 따로 남습니다.

A. Prometheus와 Loki 모두 3일 보관합니다. 평가 회차 하나(시나리오 20건)를 며칠에 걸쳐 돌려도 전후 비교를 볼 수 있습니다.
B. 둘 다 1일 보관합니다. 메모리와 디스크를 가장 적게 쓰며, 하루 안에 끝나는 회차만 지표로 되돌아볼 수 있습니다.
C. Prometheus 3일, Loki 1일입니다. 로그가 더 크므로 짧게 둡니다.
X. Other (please specify)

[Answer]: C. Prometheus 3일, Loki 1일입니다.

## Q3. [운영] ArgoCD는 어떤 것을 자동으로 맞추고, 대상 앱은 어떻게 다룰까요?

ArgoCD에는 저장소와 다르게 바뀐 클러스터 상태를 자동으로 되돌리는 기능(self-heal)이 있습니다. 그런데 이 시스템은 두 가지로 클러스터를 직접 바꿉니다. (1) 평가 시나리오 주입(잘못된 이미지 태그 배포, replica 변경, 장애 주입)과 기준 상태 복원, (2) 사람이 승인한 롤백, 재시작, 스케일 조정 실행입니다. 대상 앱을 self-heal로 두면 ArgoCD가 이 변경을 곧바로 되돌려 시나리오와 조치가 무효가 됩니다.

A. 플랫폼 도구(PostgreSQL, 관측 도구, Chaos Mesh, 에이전트와 실행 서비스 등 우리가 배포하는 것)는 자동 동기화에 self-heal과 prune(저장소에서 지운 것은 클러스터에서도 지움)을 켭니다. 감시 대상 앱은 별도 Application으로 두고 자동 동기화를 끕니다. 대상 앱은 사람이 처음에 한 번 동기화하고, 기준 상태 복원은 평가 도구가 기준 버전과 replica를 직접 되돌립니다.
B. 모든 Application에서 self-heal은 끄고 자동 동기화와 prune만 켭니다. 대상 앱의 직접 변경은 ArgoCD가 곧바로 되돌리지는 않지만, 다음 동기화 때 저장소 상태로 돌아갈 수 있어 평가 중 동기화를 멈추는 규칙이 필요합니다.
C. 모든 Application을 수동 동기화로 둡니다. 가장 안전하지만 "병합 시 반영"(팀 방식)이 자동이 아니게 됩니다.
X. Other (please specify)

[Answer]: A.

## Consolidated Summary Confirmation

Does this all look correct before I generate the artifact?

- Looks correct
- Request changes

[Answer]: Looks correct
