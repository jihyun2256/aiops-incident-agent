# 세션 리뷰 (2026-12-14 ~ 2026-12-15)

> 학습용 개인 기록입니다. AI-DLC 단계 산출물이 아니며 워크플로 상태와 관계가 없습니다.
> 범위: 지난 리뷰(`261211-session-review.md`) 이후부터 2026-12-15까지, 두 세션.
> 작업 기록: `aidlc/spaces/default/intents/261124-aiops-incident-agent/`
> 근거: `docs/u0-verification.md`, 커밋 4건(`ade7c44`, `e4b71df`, `717c99e`, `ebb19f7`), 두 세션의 대화 기록. 위에서 확인되지 않은 내용은 "미확인"으로 표시했습니다. "본인 보고"는 사용자가 직접 실행해 알려 준 결과이고, 이 세션에서는 직접 보지 못했다는 뜻입니다.
> 비밀 값(AWS 계정 ID, 액세스 키, 비밀번호), 사용자 폴더 전체 경로, 배포판 ID는 적지 않았습니다. 저장소가 공개입니다.

## 1. 이틀간의 목표와 결과

| 항목 | 내용 |
|------|------|
| 목표 | U0 로컬 환경 확인 절차(`docs/u0-verification.md`)의 0~7단계를 사람이 직접 실행해 결과를 기록하고, 승인 전에 U0 Unit 확인 질문의 의문을 풀기 |
| 결과 | 0~7단계의 결과를 표에 채움. 7단계는 U1 항목(태그 갱신 방식, GHCR 공개 전환)을 뺀 나머지가 통과. 모든 실측 결과는 본인 보고입니다. 이 세션은 클러스터에 접근하지 않았고, 사용자가 알려 준 값을 문서에 옮겼습니다 |
| 남은 것 | 8단계(로그 조회, 대상 앱 결정, 첫 동기화), 2단계 시나리오 (a) 메모리 측정과 Pod 메모리 합계 알림(4.5GB) 확인, 0단계의 도구 버전 중 일부(아래 2절) |
| 코드 쪽 결과 | pytest 20개 통과(건너뜀 0), 커버리지 90.57%, `ruff check`와 `ruff format --check` 통과(이 PC에서 마지막으로 실행한 값) |
| 워크플로 상태 | U0 Unit 확인(checkpoint) 승인 질문은 열려 있습니다. 사용자는 8단계와 시나리오 (a)까지 채운 뒤 승인하기로 했습니다. 승인 전에 확인 명령을 다시 `verify`해야 하는지는 승인 시점에 나오는 질문을 따릅니다(미확인) |

커밋은 다음과 같습니다(시각은 커밋 기록 기준, 모두 12/15). 12/14에 한 작업의 기록과 수정도 12/15에 커밋됐습니다.

| 커밋 | 시각 | 제목 |
|------|------|------|
| `ade7c44` | 21:54 | U0: 검증 절차 결과 기록, down의 Docker 연결 확인, 측정 스크립트 보완 |
| `e4b71df` | 21:54 | AI-DLC: U0 Code Generation 진행 기록과 세션 리뷰 갱신 |
| `717c99e` | 21:57 | U0: 7단계 push protection 확인 결과 기록 |
| `ebb19f7` | 22:12 | U0: 7단계 첫 PR의 CI 통과와 브랜치 보호 설정 결과 기록 |

`ade7c44`, `e4b71df`, `717c99e`는 PR #3으로, `ebb19f7`은 PR #4로 `main`에 병합됐습니다(병합은 사용자가 했습니다). 이 리뷰를 쓰는 시점에 커밋되지 않은 변경은 `docs/u0-verification.md`(브랜치 보호 칸 비고와 8단계 준비 소절), 이 파일, 감사 기록 파일입니다.

## 2. 단계별 결과

날짜는 문서에 기록된 값입니다. 숫자는 모두 본인 보고입니다.

| 단계 | 확인 방법 | 결과 수치 | 판정 |
|------|-----------|-----------|------|
| 0. 도구 버전 | 버전 명령 실행 | kind v0.25.0, kubectl v1.31.2, helm v3.22.2, docker 서버 linux/amd64, WSL 메모리 total 7.8Gi (12/11) | kind와 kubectl은 `versions.yaml`과 같은 값. 나머지 도구(ArgoCD, pgvector 이미지, Chaos Mesh 차트, Prometheus, Alertmanager, kube-state-metrics, Loki, Promtail, Bedrock 모델 ID)의 "존재 확인"과 "호환 확인" 칸은 비어 있음. 노드 이미지 v1.31.2도 확인하지 않음(미확인) |
| 1. 환경 재생성 | `scripts/up`, `scripts/down` 후 `scripts/up` | 첫 `up`(12/11)과 `down` 후 `up`(12/14) 모두 "모든 플랫폼 Pod 가 정상입니다". 재생성은 약 10분, 완료 직후 모든 Pod의 AGE가 10분 이내(이전 클러스터는 3d). 이미지 재다운로드로 대기가 길었고(loki 이미지 약 3분), chaos-mesh는 ReplicaSet이 3번 교체된 뒤 안정 | 통과 |
| 2. 메모리와 디스크 (유휴) | `measure-memory.ps1`로 20회 측정(`up` 완료 10분 후), Prometheus 쿼리 | VmmemWSL 최대 2153MB(기준 5120MB 이하), Windows 메모리 여유 2302MB / 전체 16116MB, C: 남은 디스크 31.2GB(기준 10GB 이상), Pod 메모리 합계 약 1349MB(kube-system 676, argocd 351, aiops 276, chaos-mesh 37, local-path-storage 8), 가상 디스크 docker_data.vhdx 11.95GB, docker-desktop ext4.vhdx 0.09GB, Ubuntu 배포판 ext4.vhdx 3.02GB, cAdvisor 지표는 Prometheus로 수집 확인 | 유휴 항목 통과. 시나리오 (a) 주입 중 측정과 Pod 합계 알림(4.5GB)은 대상 앱이 없어 미실행 |
| 3. 백업과 복원 | `scripts/restore-check`, `scripts/backup-db u0-check`, 권한 확인 | `restore-check`: 테이블 목록, 행 수, pgvector 거리 질의 일치, 종료 코드 0. `backup-db`: 종료 코드 0, 파일 생성, 폴더 700, 파일 600. 재생성 전 클러스터에서도 같은 결과(본인 보고) | 통과 |
| 4. Bedrock 호출 | `scripts/check-bedrock` | 모델 `us.anthropic.claude-haiku-4-5-20251001-v1:0`, 리전 us-east-1, 4.6초(기준 20초 이내), 종료 코드 0. IAM: Bedrock 전용 사용자, 허용 권한은 `bedrock:InvokeModel`만, 리소스는 교차 리전 추론 프로필 1개와 세 리전(us-east-1, us-east-2, us-west-2)의 Haiku 4.5 파운데이션 모델 3개 | 통과 |
| 5. 알림 지연 | ConfigMap `alert-path-test-switch`로 `AlertPathTest`를 켜고 `arrivedAt - startsAt` 계산, 5회, 회차 사이 180초 대기 | 5.50, 5.57, 5.64, 5.73, 5.83초(기준 10초 이내). `startsAt`과 `arrivedAt` 원값은 기록하지 않음 | 통과. 값이 `group_wait` 5s와 일치 |
| 6. 권한 확인 | `kubectl auth can-i`, `check-secret-refs`, `secrets-apply` 출력 확인 | `sa-agent`, `sa-executor`, `sa-evaluator` 모두 `postgres-admin` 읽기 `no`. 세 ServiceAccount 존재 확인. `check-secret-refs`는 "통과: Secret 참조가 표와 일치합니다", 종료 코드 0. `secrets-apply` 출력에 Secret 이름과 키 이름만 있고 비밀 값 없음 (12/15) | 통과 |
| 7. 저장소 설정 | GitHub 화면과 PR | push protection 켜짐. 첫 PR(#3)에서 `lint-test`와 `secret-scan` 통과. 브랜치 보호 `protect-main`(Active, 대상 main), 필수 검사 두 개, PR 필수(승인 0명), force push 차단, 삭제 제한, Bypass list 비움. `repoURL`에 `example-owner` 없음 (12/15) | 통과. 태그 갱신 방식과 GHCR 공개 전환은 U1에서 결정 |
| 8. 로그 조회와 대상 앱 | 아직 실행하지 않음 | 없음 | 미실행 |

## 3. 검증 중 발견해 고친 문제

| 증상 | 원인 | 해결 | 재발 방지 |
|------|------|------|-----------|
| Docker Desktop이 꺼진 상태에서 `scripts/down`이 "클러스터 없음"으로 정상 종료하고, 이어서 `up`은 실패함. 클러스터가 지워진 줄 알고 재생성을 확인했다고 착각할 뻔했음. Pod AGE가 3d였던 것으로 이전 클러스터가 그대로임을 알아챔(본인 보고) | `down`이 `kind get clusters`만 보고, Docker에 연결되지 않아 목록이 비는 경우와 클러스터가 정말 없는 경우를 구분하지 못했음. `down`이 아무것도 지우지 않았는데도 성공으로 끝남 | `scripts/down`이 먼저 `docker info`를 실행하고, 실패하면 "Docker에 연결할 수 없다, 아무것도 지우지 않았다" 메시지와 함께 종료 코드 1로 끝남. 정상일 때는 이전처럼 "클러스터 없음"이면 종료 코드 0 | 테스트 2개: Docker 연결 실패 시 종료 코드 1과 메시지에 "Docker", Docker가 정상이고 클러스터가 없으면 종료 코드 0(`docker`와 `kind`를 셸 함수로 바꿔 실제 Docker 없이 분기만 확인). 이 PC에서 Docker를 실제로 끈 상태로는 확인하지 않음(미확인). `docs/u0-environment.md`의 알려진 한계에 "PC 재시작 후 Docker Desktop을 먼저 실행하고 Engine running 확인"을 추가. `scripts/up`은 Docker 연결을 확인하지 않고 도구 존재만 확인하며, 이번에 고치지 않음 |
| `scripts/measure-memory.ps1`의 한글 출력이 Windows PowerShell 5.1에서 깨짐 | 파일이 BOM 없는 UTF-8이라 PowerShell 5.1이 CP949로 읽는 것으로 추정(본인 진단) | UTF-8 BOM을 붙임. 줄바꿈은 LF 그대로 유지 | `test_powershell_scripts_have_utf8_bom`: `scripts/*.ps1`이 모두 BOM으로 시작하는지 검사. 수정 뒤 한글이 정상 출력됨(본인 보고) |
| 측정 결과에 Ubuntu 배포판의 가상 디스크가 빠지고 Docker Desktop 디스크 2개만 표시됨 | 스크립트가 `Docker`와 `Packages` 폴더만 검색했는데, 이 배포판의 디스크는 다른 폴더(`AppData\Local\wsl\{배포판 ID}`)에 있었음. 레지스트리에 배포판별 `BasePath`가 있음을 확인 | 레지스트리 `Lxss`의 `BasePath`를 읽어 검색 경로에 추가 | `test_measure_memory_lists_distro_disks`: 스크립트에 `Lxss`와 `BasePath` 조회가 있는지 검사(글자만 보는 테스트). 수정 뒤 Ubuntu 디스크 3.02GB가 표시됨(본인 보고) |
| `kubectl top pods -A`가 "Metrics API not available" | metrics-server가 설치되어 있지 않음(예상된 결과) | Prometheus에서 `container_memory_working_set_bytes`를 네임스페이스별로 합산해 조회(`docs/u0-verification.md` 2단계에 명령 기록). cAdvisor 지표가 수집됨을 함께 확인 | 문서에 대체 절차로 남김. 자동화나 테스트는 없음 |
| PR #3이 브랜치 보호 설정 전에 병합됨. 그 뒤 만든 기록 커밋이 `main`에 없었음 | 보호 규칙을 CI 통과 뒤에 만들도록 안내했고, 설정 전에 병합이 먼저 일어남 | 기록 커밋(`ebb19f7`)을 새 PR(#4)로 올려 병합. 브랜치 보호의 실제 동작은 PR #4에서 확인 | 문서의 순서(첫 CI 통과, 그 뒤 필수 검사 지정)를 지킴. 자동화나 테스트는 없음 |
| 보호 규칙의 필수 검사 목록에 규칙 이름 3개(Block force pushes, Require a pull request before merging, Restrict deletions)를 잘못 넣어 PR #4 병합이 막힘 | 체크박스 규칙과 필수 검사(status check)를 혼동해, 규칙 이름을 존재하지 않는 검사 이름으로 등록함. 필수 검사는 통과해야 병합되는데 이 이름의 검사는 실행되지 않음 | 필수 검사에서 3개를 지우고 체크박스 규칙으로만 켬(본인이 GitHub 화면에서 수정) | `docs/u0-verification.md` 브랜치 보호 칸의 비고로 남김. 필수 검사 목록에는 CI 작업 이름(`lint-test`, `secret-scan`)만 넣는다는 점을 기억 |

## 4. 다시 쓸 만한 확인 방법

| 방법 | 쓰임 | 주의 |
|------|------|------|
| `kubectl auth can-i get secret/<이름> --as=system:serviceaccount:<네임스페이스>:<계정> -n <네임스페이스>` | 서비스 계정의 권한이 없음을 확인 | 계정이 존재하지 않아도 `no`가 나옵니다. 그래서 먼저 `kubectl get serviceaccount`로 계정이 있는지 확인해야 `no`가 의미를 가집니다. `no`는 종료 코드 1이지만 정상입니다 |
| `kubectl -n aiops exec statefulset/prometheus -- wget -qO- '<Prometheus 쿼리 URL>'`로 `sum by (namespace)(container_memory_working_set_bytes{container!=""})` 조회 | metrics-server 없이 네임스페이스별 Pod 메모리 합계 | 값은 바이트입니다. 컨테이너 이름이 빈 값인 시리즈(Pod 합산용)를 `container!=""`로 뺍니다 |
| ConfigMap `alert-path-test-switch`로 `AlertPathTest` 켜고 끄기 | 대상 앱 없이 알림 경로의 지연 측정 | 지연은 `startsAt` 기준이라 Prometheus 평가 간격과 `for:` 대기는 포함되지 않습니다. Alertmanager의 `group_wait`(5s)이 하한이고, 같은 알림 그룹이 남아 있으면 `group_interval`(1m)까지 걸려 회차 사이에 3분을 기다렸습니다 |
| `docker info` 먼저 실행하고 성공할 때만 클러스터를 조회 | 스크립트 안에서 Docker 연결 실패와 클러스터 없음을 구분 | `down`에 반영됨 |
| Pod AGE 확인 | 재생성이 실제로 일어났는지 | 성공 메시지 대신 결과로 확인합니다 |
| 필수 검사 이름은 CI 작업 이름으로만 지정 | 브랜치 보호 | 첫 CI 실행 뒤에야 검사 목록에 나타납니다 |

## 5. 배운 점

| 배운 점 | 이틀의 근거 |
|---------|-------------|
| 결과 숫자보다 그 결과가 무엇을 증명하는지 확인한다 | `down`의 "클러스터 없음" 정상 종료는 클러스터가 지워졌다는 증거가 아니었고, `can-i`의 `no`는 계정이 없어도 나옵니다. Pod AGE처럼 결과를 직접 보여 주는 값으로 교차 확인했습니다 |
| 알림 지연은 `startsAt` 기준이라 수집과 평가 시간은 빠져 있다 | 5.50~5.83초는 `group_wait` 5s와 일치합니다. 사용자가 느끼는 전체 지연은 여기에 평가 간격과 수집 간격이 더해집니다(이번에는 재지 않음, 미확인) |
| 브랜치 보호는 `main`을 지키는 것이 곧 클러스터를 지키는 것이기 때문에 한다 | ArgoCD가 `main`을 보고 동기화하므로(GitOps) `main`에 병합된 변경이 클러스터 상태가 됩니다. 필수 검사와 PR 필수로 검증 안 된 변경이 `main`에 들어가지 않게 합니다 |
| 자동화 도구가 저장된 자격 증명을 쓰지 않고 멈추는 것이 맞다 | PR 생성에 쓸 `gh`와 토큰 환경 변수가 이 PC에 없었고, 저장된 자격 증명을 꺼내 API를 호출하지 않았습니다. 대신 제목과 본문이 채워진 PR 작성 링크를 만들어 주었고, PR 생성과 병합은 사람이 했습니다. 병합은 CI 결과를 사람이 확인한 뒤에 한다는 원칙을 지켰습니다 |
| 오래된 검증 결과를 그대로 승인 질문에 쓰지 않는다 | 승인 질문의 "9개 통과, 1개 건너뜀"은 12/11 14:16(KST)의 검증 결과였고, 그 뒤 테스트 파일이 수정됐습니다(이 세션에서 다시 실행하니 16개 통과). 사용자가 지난 값과 달라서 물었기 때문에 드러났습니다. 검증 증거가 "변경 없음"으로 표시된 이유는 확인하지 못했습니다(미확인) |
| 설정 단계의 순서가 결과를 바꾼다 | PR #3이 보호 설정 전에 병합돼 "보호 규칙이 실제로 걸리는지"를 첫 PR에서 확인하지 못했고, PR #4가 그 확인이 됐습니다 |
| 비밀 값 검사는 패턴 출력을 제한한다 | 12자리 숫자, `AKIA`, `aws_secret`, `password=` 패턴으로 커밋 전에 검사하면서 파일 경로와 줄 번호만 보고했습니다. 일치는 모두 코드 안의 정규식이나 변수 이름이었고, 검사 명령 자체가 감사 기록에 남아 일치로 잡히기도 했습니다 |

## 6. 남은 작업

### 먼저 할 확인

| 항목 | 기준 또는 확인 방법 |
|------|--------------------|
| 8단계: Loki 로그 조회 | `kubectl -n aiops port-forward svc/loki 3100:3100`로 열고 `/loki/api/v1/query_range`에서 로그 1줄 이상. 명령은 문서의 예시이며 실행하지 않음 |
| 8단계: 대상 앱 결정 | 기존 이커머스 MSA를 하루 안에 정상 구동하지 못하면 Online Boutique. 판단 기준은 Pod Running 여부, 소요 시간, 메모리(5GB 초과 시 Online Boutique), 장애 주입 대상 서비스 유무 |
| 8단계: 첫 동기화 | 매니페스트를 `deploy/target-app/`에 넣어 PR로 `main`에 병합한 뒤 `argocd app sync target-app --core`. 현재 폴더에는 `README.md`만 있음 |
| 2단계 시나리오 (a) | 대상 앱이 생긴 뒤 `measure-memory.ps1 -OutFile .\measure-scenario-a.csv`로 측정, 알림 발생 뒤 5분. 기준 5120MB 이하, Pod 합계 알림(4.5GB) 기록 |
| 0단계 나머지 | 도구 버전별 "존재 확인"과 "호환 확인" 칸 |

### 그 뒤

1. 위 확인이 끝나면 U0 Unit 확인(checkpoint) 승인.
2. U1 진입. U1에서 결정할 것은 태그 갱신 방식(우회 허용 주체, 태그 갱신 PR 자동 병합, `deploy` 브랜치 중 선택. 팀 방식 변경이라 사람이 결정)과 GHCR 공개 전환(U1의 첫 이미지 게시 때)입니다. 브랜치 보호의 Bypass list는 이때 다시 검토합니다.

### 알고 있는 미해결 항목

| 항목 | 상태 |
|------|------|
| 2단계 문서의 `startsAt`, `arrivedAt` 원값 | 기록하지 않았고 5회 지연(초)만 있음 |
| `scripts/up`의 Docker 연결 확인 | 도구 존재만 확인. 필요하면 `down`처럼 `docker info` 확인을 넣을 수 있음. 아직 하지 않음 |
| 지난 리뷰의 Minor R-04(설정값 고정 테스트), R-05(`check-secret-refs`의 PyYAML 가정), R-06(CI `build-and-tag`의 쓰기 권한) | 이번에도 고치지 않음(미확인: 처리 여부를 따로 확인하지 않음). R-03(BOM)은 이번에 해결 |
| `default-project.yaml`의 `clusterResourceWhitelist` | 필요성을 클러스터에서 확인하지 않은 상태 그대로(지난 리뷰와 같음) |
| 승인 질문 때의 오래된 검증 결과 | 위 5절. 검증 증거가 "변경 없음"으로 표시된 이유는 미확인 |

## 7. 다음 세션에서 바로 이어갈 첫 명령

1. Docker Desktop을 먼저 실행하고 Engine running을 확인한 뒤, WSL에서 `docker info > /dev/null && kubectl get pods -A`로 클러스터와 Pod 상태를 봅니다. 클러스터가 없으면(`kind get clusters`가 비어 있으면) `bash scripts/up`.
2. Kiro에서 `/aidlc`를 입력합니다. 열려 있는 U0 Unit 확인 질문(Approve, Request Changes)이 다시 나옵니다. 8단계(로그 조회, 대상 앱 결정, 첫 동기화)는 `docs/u0-verification.md`의 "다음 세션 준비 (8단계)" 소절을 따릅니다.
