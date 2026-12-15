# 세션 리뷰 (2026-12-11)

> 학습용 개인 기록입니다. AI-DLC 단계 산출물이 아니며 워크플로 상태와 관계가 없습니다.
> 범위: 지난 리뷰(`261210-session-review.md`) 이후부터 2026-12-11까지.
> 작업 기록: `aidlc/spaces/default/intents/261124-aiops-incident-agent/`
> 근거: 이 세션의 대화 기록, 오늘 커밋 4건(`5a2f6a1`, `06527e4`, `4c4b346`, `d93e042`), 변경된 파일. 대화 기록이나 저장소에서 확인되지 않은 내용은 "미확인"으로 표시했습니다.
> 비밀 값(AWS 계정 ID, 액세스 키, 비밀번호 등)은 적지 않았습니다. 저장소가 공개입니다.

## 1. 오늘의 목표와 결과

| 항목 | 내용 |
|------|------|
| 목표 | U0 로컬 환경을 처음으로 실제로 띄워 보고(`scripts/up`), U0 확인 절차(`docs/u0-verification.md`)의 1단계를 통과시키기 |
| 결과 | 본인 보고: 최초 `up` 통과(검증 1단계). 이 세션에서는 `up` 실행 결과를 직접 보지 못했고, 아래 문제 5가지에 대한 증상 설명과 수정 요청으로만 확인했습니다. 따라서 "통과"는 미확인(본인 보고)입니다 |
| 코드 쪽 결과 | 문제 5가지와 검토 Major 2건을 수정하고 커밋 4건으로 반영. 마지막 실행 기준 pytest 16개 통과(건너뜀 0), 커버리지 90.57%, `ruff check`와 `ruff format --check` 통과 |
| 워크플로 상태 | U0 Code Generation의 Unit 확인(checkpoint) 승인 게이트는 열려 있습니다. 확인 명령 `.venv\Scripts\python.exe -m pytest tests/u0 -q --cov=tools/aiops_env`는 승인되어 한 번 통과했고(9개 통과, 1개 건너뜀, 커버리지 91.35%), 이후 코드를 고쳤지만 승인 자체는 아직 하지 않았습니다 |
| 승인 보류 이유 | 본인이 `docs/u0-verification.md`의 기준(로컬 환경 구동, 메모리 실측 5GB 이하, Bedrock 호출 확인, 대상 앱 전환 판단)을 직접 확인한 뒤에 승인하기로 했습니다 |

오늘 커밋은 다음과 같습니다(시각은 커밋 기록 기준).

| 커밋 | 시각 | 제목 |
|------|------|------|
| `5a2f6a1` | 14:30 | U0: Secret 점검 보완, 생성 파일 제외 규칙 추가 |
| `06527e4` | 16:11 | U0: repoURL 교체, up 검사 수정, Bedrock 모델 교체 |
| `4c4b346` | 16:54 | U0: default AppProject 추가, ArgoCD 컨트롤러 메모리 상향 |
| `d93e042` | 17:04 | U0: promtail HOSTNAME을 노드 이름으로 설정 |

## 2. Kiro 밖에서 직접 한 준비 작업

이 항목은 모두 본인이 Kiro 밖에서 한 일이며, 이 세션에서는 수행도 확인도 하지 않았습니다. 본인이 알려 준 내용을 그대로 옮겼고, 각 항목의 확인 상태는 "미확인(본인 보고)"입니다.

| 작업 | 내용 | 확인 |
|------|------|------|
| WSL 메모리 상한 | `.wslconfig` 생성, `memory=8GB` (`docs/u0-environment.md`의 처음 준비 1번과 같은 값) | 미확인(본인 보고) |
| WSL 배포판 | Ubuntu 24.04 설치 | 미확인(본인 보고) |
| Docker | Docker Desktop의 WSL Integration 활성화 | 미확인(본인 보고) |
| 도구 설치 | kubectl 1.31, kind v0.25.0, helm, AWS CLI | 미확인(본인 보고). kind 버전은 `config/versions.yaml`의 `v0.25.0`과 같고, kubectl 1.31은 `kubernetes` 항목 `v1.31.2`와 맞는 계열입니다 |
| Bedrock 전용 IAM 사용자 | `InvokeModel`만 허용하는 IAM 사용자 생성. 교차 리전 추론 프로필이라 us-east-1, us-east-2, us-west-2의 모델 ARN과 추론 프로필 ARN을 허용 | 미확인(본인 보고). 필요한 ARN 범위는 `docs/u0-environment.md`의 "Bedrock 모델과 IAM 정책 범위"에 적었습니다(계정 ID는 자리 표시) |
| 비밀 값 파일 | `~/.aiops/secrets.env` 작성, 권한 600, `/mnt` 밖(WSL 홈) | 미확인(본인 보고). `scripts/up`과 `scripts/secrets-apply`가 `/mnt` 경로와 600이 아닌 권한을 거부하도록 되어 있습니다 |

비밀 값 파일의 내용, IAM 사용자의 키, 계정 번호는 이 기록에도 대화에도 나오지 않았습니다.

## 3. 실행하며 발견한 문제 5가지

문제는 본인이 `scripts/up`과 확인 절차를 실제로 실행하다가 찾아 알려 준 것입니다. 증상은 본인 설명이고, 원인 가운데 "추정"이라고 적은 것은 이 세션에서 클러스터로 확인하지 못했습니다.

| # | 증상 | 원인 | 해결 | 재발 방지 |
|---|------|------|------|-----------|
| 1 | us-east-1 Bedrock에서 `claude-3-5-haiku-20241022` 모델을 더 이상 선택할 수 없음 | 계획 때 정한 기본 모델 ID가 가정이었고(`docs/u0-verification.md`와 지난 리뷰에도 "접근 미확인"으로 남겨 둠), 이 모델은 더 이상 쓸 수 없게 됨. 쓸 수 없게 된 시점과 이유는 미확인 | 기본 모델을 Claude Haiku 4.5(`us.anthropic.claude-haiku-4-5-20251001-v1:0`)로 교체. `config/versions.yaml`에 `bedrock-model` 항목 추가, `scripts/check-bedrock` 기본값과 `docs/u0-verification.md` 0번 표를 같은 값으로 수정. 호출 방식은 `InvokeModel`(Anthropic Messages 형식 본문, Converse 아님). 교차 리전 추론 프로필이라 IAM 범위(추론 프로필 ARN과 세 리전의 기반 모델 ARN)를 `docs/u0-environment.md`에 적음 | `test_check_bedrock_default_model_matches_versions_yaml`: 스크립트 기본값이 `versions.yaml`과 같은지 검사. 실제로 호출되는지는 테스트가 못 보므로 `check-bedrock` 실행이 확인 수단(미확인, 남은 작업) |
| 2 | `scripts/up`이 "deploy/argocd의 repoURL에 example-owner가 남아 있다"며 멈춤. 확인해 보니 `repoURL`은 모두 실제 주소였음 | `up`의 검사가 `grep -rq 'example-owner' deploy/argocd`라서 줄 종류를 가리지 않고 매칭함. `root-app.yaml`의 주석에 그 단어가 있었음. 이 주석은 바로 앞 수정에서 제가 쓴 것이라 제가 만든 문제임 | 검사를 `grep -rEq '^[[:space:]]*repoURL:.*example-owner' deploy/argocd`로 바꿔 `repoURL` 줄만 보게 함. 주석에서 그 단어를 뺌 | `test_up_placeholder_check_looks_only_at_repo_url_lines`: `up`에 이 패턴이 있는지, 패턴이 `repoURL` 줄은 잡고 주석은 안 잡는지, 실제 `deploy/argocd` 파일에 해당 줄이 없는지 검사 |
| 3 | root Application이 "Application referencing project default which does not exist" 오류로 동기화되지 않음 | ArgoCD `core-install.yaml`에는 `argocd-server`가 없어 `default` AppProject가 자동으로 만들어지지 않음 | `deploy/argocd/default-project.yaml` 추가(`apps/` 밖에 두어 root가 관리하지 않음). `up`이 ArgoCD 설치와 `appprojects` CRD 대기 뒤, root Application 적용 전에 적용. `sourceRepos`는 이 저장소와 `https://charts.chaos-mesh.org`, `destinations`는 `https://kubernetes.default.svc`로 좁힘 | `test_default_app_project_is_narrow_and_applied_before_root_app`: 프로젝트 내용과 `up`의 적용 순서(설치, 프로젝트, root 순)를 검사. 참고: 요청에 없던 `clusterResourceWhitelist`(모든 그룹과 종류)를 제가 추가했습니다. 없으면 Chaos Mesh의 CRD와 ClusterRole 같은 클러스터 범위 자원이 거부될 것으로 보고 넣었으며, 이것도 클러스터에서 확인하지는 못했습니다 |
| 4 | `argocd-application-controller`가 시작 직후 OOMKilled로 CrashLoopBackOff를 반복. 손으로 512Mi로 올려도 `up`을 다시 실행하면 192Mi로 되돌아감 | `up`이 설치 뒤 `kubectl set resources`로 컨트롤러 상한을 192Mi로 다시 씀. 설계 때의 메모리 예상(ArgoCD 0.4GB)이 컨트롤러에 모자랐음 | `up`의 값을 요청 256Mi, 상한 512Mi로 수정. `infrastructure-specification.md`의 자원 배분 표와 `docs/u0-environment.md` 메모리 예산을 갱신: ArgoCD 행 0.4GB에서 0.7GB(상한 합계 512+128+32+48 = 720Mi), 합계 약 4.55GB에서 약 4.85GB, 5GB 기준 여유 0.45GB에서 약 0.15GB | `test_up_sets_argocd_controller_memory_to_256Mi_512Mi`: `up`의 해당 줄 값을 검사. 이 테스트는 스크립트의 글자만 보므로 512Mi가 충분한지는 알려 주지 않음. 충분한지는 메모리 실측이 확인함(남은 작업) |
| 5 | promtail이 Ready가 되지 않아 `up`이 멈춤. 로그는 "Unable to find any logs to tail", `/var/log/pods`에는 Pod별 폴더가 보이고 쿠버네티스 연결 오류는 없음 | 추정(본인 진단, 제가 클러스터로 확인하지 못함): promtail이 `kubernetes_sd`에 `spec.nodeName=$HOSTNAME` 조건을 자동으로 붙이는데, 컨테이너의 `HOSTNAME`은 노드 이름이 아니라 Pod 이름이라 대상이 0개가 됨 | `deploy/platform/loki/loki.yaml`의 promtail DaemonSet에 환경 변수 `HOSTNAME`을 `fieldRef: spec.nodeName`으로 추가. `relabel_configs` 맨 앞에 `__meta_kubernetes_pod_node_name`을 `__host__`로 넣는 규칙 추가 | `test_promtail_scrapes_pods_on_its_own_node`: DaemonSet의 `HOSTNAME`과 relabel 규칙이 있는지 검사. 수정 뒤 promtail이 Ready가 되었는지는 미확인(본인 보고에서는 최초 `up`이 통과했다고만 들었음) |

문제 다섯 건 모두 기존 pytest(마지막 검증 시점 9개 통과, 1개 건너뜀)가 통과하는 상태에서 나왔습니다. 그 테스트들은 저장소의 파일만 읽고 클러스터, Bedrock, ArgoCD를 부르지 않기 때문입니다.

## 4. 오늘 추가로 반영된 변경

Unit 확인(checkpoint) 질문 전에 본인이 "승인 전에 고쳐 달라"고 한 Code Generation 검토의 Major 2건입니다(커밋 `5a2f6a1`). 검토 기록은 `construction/u0-local-env/code-generation/reviews/review-01.md`입니다.

| 항목 | 내용 |
|------|------|
| `secret_refs`의 `serviceAccountName` 누락 검사 | 이전에는 `serviceAccountName`이 표의 ServiceAccount일 때만 검사해서, 그 필드를 생략한 서비스 Pod가 `executor-db` 같은 Secret을 참조해도 통과했습니다. `tools/aiops_env/secret_refs.py`를 고쳐, `config/secret-map.yaml`의 `secrets`에 있는 Secret을 참조하는 Pod는 ServiceAccount가 없거나 표에 없으면 위반으로 보고합니다(메시지에 "serviceAccountName 없음" 표시). 표에 없는 Secret은 표의 ServiceAccount를 쓰는 Pod에서만 위반으로 봅니다 |
| 테스트와 테스트 데이터 | `tests/u0/data/secret-refs-no-serviceaccount/deployment.yaml`과 `test_detects_service_pod_without_service_account`를 추가했습니다 |
| `.gitignore` 보강 | `.coverage`, `.pytest_cache/`, `.ruff_cache/`, `*.egg-info/` 추가. 검토가 지적한 것은 앞의 둘과 `*.egg-info/`이고, `.pytest_cache/`와 `.ruff_cache/`는 제가 같이 넣었습니다 |
| 추적 해제 | 커밋 `5a2f6a1`의 변경 목록에서 `.coverage`와 `tools/aiops_env.egg-info/` 파일 5개가 삭제로 기록되어 있습니다. 즉 저장소 추적에서는 빠졌습니다. 로컬 디스크에서 지웠는지는 이 기록으로 확인되지 않습니다(미확인) |
| 변경 범위 기록 | `source-manifest.json`에서 egg-info 항목을 빼고 `.gitignore`를 넣었습니다 |
| 포맷 | `ruff format`이 지적한 줄 길이 한 곳을 정리했습니다 |

이 세션의 변경이 `aidlc` 상태 파일과 감사 기록(`audit/...md`)에도 같이 커밋된 것은 커밋 변경 목록에서 확인했습니다. 그 내용은 읽지 않았습니다.

## 5. 배운 점

| 배운 점 | 오늘의 근거 |
|---------|-------------|
| 테스트 통과와 실제 동작은 다르다 | 문제 5가지 모두 pytest가 통과하는 상태에서 `up`을 실제로 돌려서 나왔습니다. 오늘 만든 테스트는 "같은 실수를 파일에서 다시 잡는" 장치이고, 클러스터에서 동작함을 보장하지 않습니다. 동작은 실측과 확인 절차가 확인합니다 |
| 스크립트가 덮어쓰는 수동 조치는 사라진다 | 컨트롤러 메모리를 손으로 512Mi로 올려도 `up`을 다시 실행하면 `set resources`가 192Mi로 되돌렸습니다(대화 기록으로 확인). 고칠 곳은 클러스터가 아니라 `up` 스크립트와 설계 표였습니다 |
| GitOps에서는 저장소가 유일한 진실이다 | 본인이 정리한 항목입니다. self-heal 때문에 수동 수정이 되돌려졌다는 경험은 이 세션의 대화 기록에서는 확인되지 않아 미확인입니다. 저장소 쪽 근거로는 플랫폼 Application이 `selfHeal`과 `prune`을 켠 상태이고(`deploy/argocd/apps/platform.yaml`), ArgoCD는 `main`만 보므로 고친 것이 `main`에 병합되어야 반영된다고 `docs/u0-environment.md`에 적었습니다 |
| 로그는 끝까지 읽는다 | promtail은 "연결 오류 없음, 로그 폴더 보임, 대상 0개"라는 세 사실을 같이 읽어야 `HOSTNAME` 문제로 좁혀졌습니다. 오류 첫 줄만으로는 원인을 정하기 어려웠습니다 |
| 검사 패턴은 좁게 쓴다 | `grep 'example-owner'`가 주석까지 잡아 `up`이 멈췄습니다. 검사하려는 대상(`repoURL:` 줄)을 패턴에 그대로 쓰고, 그 경우를 잡는 테스트를 같이 둡니다 |
| 같은 줄에 설명을 덧붙이면 그 설명이 검사에 걸릴 수 있다 | 제가 쓴 주석이 제가 만든 검사에 걸렸습니다. 검사를 바꾸기 전에 "주석과 문서에 같은 단어가 있는가"를 먼저 찾아봤어야 했습니다 |
| 설계 단계의 수치는 예상치다 | ArgoCD 0.4GB는 컨트롤러에 모자랐고, 수정으로 5GB 기준 여유가 0.45GB에서 약 0.15GB로 줄었습니다. 설계 표에 "예상치, 실측으로 확정"이라고 적어 둔 것이 맞았습니다. 실측 전까지 여유는 믿지 않습니다 |
| 요청에 없는 값은 따로 알린다 | `default-project.yaml`의 `clusterResourceWhitelist`는 요청에 없었지만 필요하다고 판단해 넣고 그 사실을 알렸습니다. 이런 보완은 숨기지 않고 보고해야 본인이 되돌릴 수 있습니다 |
| 승인 게이트는 열어 둔 채 고칠 수 있다 | 오늘은 게이트의 "Request Changes"를 고르면서 "승인 전에 고쳐 달라, 다시 게이트에서 멈춰 달라"고 했고, 반려 기록 없이 고친 뒤 게이트를 열어 두었습니다. 고친 뒤 확인 명령을 다시 `verify`하지는 않았습니다(미확인: 승인 전에 다시 `verify`가 필요한지는 승인 시점에 나타남) |

## 6. 남은 작업

아래는 `docs/u0-verification.md`의 항목과 오늘 대화에서 남은 것입니다. 모두 이 세션에서는 실행하지 않았고, 결과는 미확인입니다.

### 먼저 할 확인

| 항목 | 기준 또는 확인 방법 |
|------|--------------------|
| 유휴 메모리 실측 | VmmemWSL 5120MB 이하. `scripts/measure-memory.ps1`(Windows PowerShell)와 `docs/u0-verification.md` 2번. 오늘 ArgoCD 상향으로 설계상 여유가 약 0.15GB뿐입니다. 시나리오 (a) 주입 중 실측도 같은 문서에 있습니다 |
| `check-bedrock` | WSL에서 `scripts/check-bedrock`. 20초 안에 응답하는지, 새 기본 모델과 IAM 범위가 맞는지 |
| 대상 앱 결정과 sync | 기존 이커머스 MSA를 먼저 시도하고 하루 안에 안 되면 Online Boutique로 전환 판단. 그 뒤 `argocd app sync target-app --core`(자동 동기화가 꺼져 있어 사람이 한 번 동기화) |
| 백업과 복구 | `scripts/backup-db <label>`, `scripts/restore-check` |
| 알림 지연 | 5회 측정(기준 10초, `docs/u0-verification.md`) |
| `kubectl auth can-i` | 서비스 계정 권한 확인 |
| 저장소 설정 | push protection 활성, 브랜치 보호와 태그 갱신 방식 결정, GHCR 공개 전환(U1 첫 게시 때), 첫 PR에서 CI 통과 |

### 그 뒤

1. 위 확인이 끝나면 U0 Unit 확인(checkpoint) 승인. 승인 전에 확인 명령을 다시 `verify`해야 하는지 승인 단계에서 나오는 질문을 따릅니다.
2. U1(얇은 전체 흐름) Functional Design 진입. Contract Design에서 안고 온 Major 세 건과 공유 토큰 반영을 거기서 풀어야 합니다(지난 리뷰 6절).

### 알고 있는 미해결 항목

| 항목 | 상태 |
|------|------|
| Code Generation 검토 Minor R-03(`measure-memory.ps1`의 BOM 없음으로 Windows PowerShell 5.1에서 한글 깨짐 가능) | 오늘 고치지 않음 |
| R-04(Prometheus 3일, Loki 24시간, PostgreSQL `timezone=UTC`, `CREATE EXTENSION vector`와 `automountServiceAccountToken`을 고정하는 테스트) | 오늘 고치지 않음. 오늘 추가한 테스트는 Bedrock 모델, repoURL, AppProject, ArgoCD 메모리, promtail, ServiceAccount 누락뿐입니다 |
| R-05(`check-secret-refs`가 `python3`에 PyYAML이 있다고 가정) | 오늘 고치지 않음 |
| R-06(CI의 `build-and-tag` 자리 작업에 불필요한 쓰기 권한) | 오늘 고치지 않음 |
| `default-project.yaml`의 `clusterResourceWhitelist` | 필요성은 클러스터에서 미확인. 최초 `up` 통과가 본인 보고대로라면 이 설정이 통과를 막지는 않았습니다. 더 좁힐지는 미결 |
| `config/versions.yaml`의 도구 버전 | 온라인 확인 없이 정함(파일 머리 주석). 최초 `up`이 통과했다면 대부분 존재한다는 뜻이지만, 확인표 0번을 채운 것은 아님(미확인) |
| `team.md`의 Walking Skeleton 중간 목표 | 지난 리뷰의 "본인이 직접 수정"이 끝났는지 이 세션에서는 확인하지 않음(미확인) |

## 7. 다음 세션에서 바로 이어갈 첫 명령

1. Kiro에서 `/aidlc` 를 입력합니다. 열려 있는 U0 Unit 확인 질문(Approve, Request Changes)이 다시 나옵니다.
2. 그 전에 확인할 것이 있으면 WSL에서 `scripts/check-bedrock`, Windows PowerShell에서 `scripts\measure-memory.ps1`을 먼저 실행하고, 코드가 바뀌었는지는 프로젝트 루트에서 `.venv\Scripts\python.exe -m pytest tests/u0 -q`로 확인합니다.

