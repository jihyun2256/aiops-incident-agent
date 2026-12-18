# U0 확인 절차와 결과 기록

사람이 직접 실행하는 절차입니다. 0단계와 1단계 첫 `up`은 2026-12-11에, 1단계 `down` 후 `up`과 2단계 유휴 측정은 2026-12-14에, 3~7단계는 2026-12-14~15에, 8단계와 2단계 시나리오 (a) 측정은 2026-12-16에 확인한 결과를 채웠습니다. 실행하지 못한 항목은 통과로 적지 않고 "미실행"으로 표시했습니다(8단계 첫 동기화, 7단계 U1 항목 2개). 결과는 실행한 사람이 채웁니다.

**먼저 할 일**: `config/versions.yaml`의 버전은 온라인 확인 없이 정했습니다. 아래 0번에서 각 버전이 실제로 존재하고 서로 호환되는지 확인하고, 바꿨다면 `deploy/`의 이미지 태그와 `deploy/argocd/apps/chaos-mesh.yaml`의 차트 버전도 같은 값으로 고친 뒤 `.venv\Scripts\python.exe -m pytest tests/u0 -q`(가상 환경은 `docs/u0-environment.md`의 "Python 가상 환경" 참고)가 통과하는지 봅니다.

## 알려진 한계 (확인 전에 읽기)

- 로컬 kind에서는 NetworkPolicy가 강제되지 않습니다. 토큰, 계정과 Secret 분리, Decision 재확인으로 보완합니다. EKS에서는 강제합니다.
- Secret 마운트는 Pod 명세가 정하며 ServiceAccount의 RBAC가 아닙니다. 통제의 신뢰 기반은 ArgoCD 권한, `main` 병합, PR 검토, `check-secret-refs`입니다.
- 알림 웹훅(계약 C6)에는 호출자 인증이 없습니다. 인증은 U1과 U3 설계에서 정합니다.

## 0. 도구 버전 확인 (NFR11.1)

| 도구 | versions.yaml 값 | 존재 확인 | 호환 확인 | 바꾼 값 |
|------|------------------|-----------|-----------|---------|
| kind / Kubernetes 노드 이미지 | v0.25.0 / v1.31.2 | kind v0.25.0, kubectl v1.31.2 확인 (2026-12-11) | | |
| helm | (versions.yaml 값 없음) | v3.22.2 확인 (2026-12-11) | | |
| docker 서버 | (versions.yaml 값 없음) | linux/amd64 확인 (2026-12-11) | | |
| WSL 메모리 | 기록만 | total 7.8Gi 확인 (2026-12-11) | | |
| PostgreSQL pgvector 이미지 | 0.8.0-pg16 | | | |
| ArgoCD (core-install) | v2.13.2 | | | |
| Chaos Mesh 차트 | 2.7.0 | | | |
| Prometheus / Alertmanager | v3.0.1 / v0.27.0 | | | |
| kube-state-metrics | v2.14.0 | | | |
| Loki / Promtail | 3.3.2 / 3.3.2 | | | |
| Bedrock 모델 ID (`check-bedrock` 기본값) | us.anthropic.claude-haiku-4-5-20251001-v1:0 | | | |

표의 빈 칸은 기록하지 않았거나 실행하지 않은 항목이며 통과가 아닙니다(미실행). 대상 앱용 이미지(mysql 8.0.40, redis 7.4.1-alpine, busybox 1.37.0)는 2026-12-16에 실제로 받아 구동해 존재를 확인했고, 이 표에는 아직 행을 추가하지 않았습니다(호환 확인은 미실행).

## 1. 환경 재생성 (NFR11.1)

1. `scripts/up`을 실행하고 모든 Pod가 정상이 되는지 봅니다.
2. `scripts/down`으로 지운 뒤 `scripts/up` 한 명령으로 다시 만들어 모든 Pod가 정상이 되는지 확인합니다.

| 항목 | 기준 | 결과 | 날짜 |
|------|------|------|------|
| 첫 `up` | 모든 Pod 정상 | 최종 실행에서 "모든 플랫폼 Pod 가 정상입니다" 확인 (아래 비고의 문제 5건을 고친 뒤) | 2026-12-11 |
| `down` 후 `up` | 한 명령으로 모든 Pod 정상 | 통과. `down` 후 `up`을 실행해 "모든 플랫폼 Pod 가 정상입니다"로 완료, 소요 약 10분. 완료 직후 모든 Pod의 AGE가 10분 이내(이전 클러스터는 3d)라 재생성을 확인함. 새 클러스터라 이미지를 다시 받아 대기가 길었음(loki 이미지 약 3분). chaos-mesh는 첫 배포 중 ReplicaSet이 3번 교체된 뒤 안정됨 | 2026-12-14 |

비고: `bash scripts/up`을 반복 실행하며 발견해 고친 문제 5건입니다.

1. Bedrock 모델 ID 수정
2. `example-owner` 검사가 `repoURL` 줄만 보도록 수정
3. default AppProject 설정 수정
4. ArgoCD 컨트롤러 OOM 해결 (메모리 요청/한도 조정)
5. promtail의 HOSTNAME 문제 수정

## 2. 메모리와 디스크 (NFR6.1, NFR6.2, NFR6.4)

절차: `.wslconfig`에 `memory=8GB`를 설정하고 WSL을 재시작하며 다른 프로그램을 종료합니다. `scripts/up` 뒤 10분 기다립니다. Windows PowerShell에서 `.\scripts\measure-memory.ps1 -OutFile .\measure-idle.csv`로 유휴 값을 잰 뒤 Ctrl+C로 멈춥니다. 이어서 시나리오 (a)를 주입하는 동안 `-OutFile .\measure-scenario-a.csv`로 기록하고, 대상 앱 오류율이 알림 기준을 넘어 알림이 발생하고 5분 지날 때까지 둡니다. 5GB를 넘으면 관측 보존과 한도를 낮추거나 대상 앱을 Online Boutique로 바꿉니다(NFR6.3).

| 항목 | 기준 | 측정값 | 판정 |
|------|------|--------|------|
| VmmemWSL 유휴 최대 | 5120MB 이하 | 2153MB (2026-12-14, `up` 완료 10분 후, 20회 측정) | 통과 |
| VmmemWSL 시나리오 (a) 주입 중 최대 | 5120MB 이하 | 2099MB (2026-12-16, 주입 15:39:23부터 측정 끝 15:46:18까지 82회, 알림 발생 후 5분 이상 포함). 같은 파일 전체(15:34:17~15:46:18, 143회)의 최대는 2440MB로 주입 전 구간(15:37:34)에 나옴. 파일 `measure-scenario-a.csv`는 `.gitignore` 대상이라 저장소에 없음 | 통과 |
| Windows 메모리 여유 | 기록만 | 2302MB / 전체 16116MB | - |
| WSL2 가상 디스크 사용량 | 기록만 | docker_data.vhdx 11.95GB, docker-desktop ext4.vhdx 0.09GB, Ubuntu 배포판 AppData\Local\wsl\{배포판 ID}\ext4.vhdx 3.02GB (2026-12-14 재측정에서 확인) | - |
| 호스트 C: 남은 디스크 | 10GB 이상 | 31.2GB | 통과 |
| Pod 메모리 합계 알림(4.5GB) 발생 여부 | 기록만 | 발생하지 않음 (2026-12-16). 대상 앱(target-app) Pod 합계 약 293MB(Prometheus로 측정, 지난 25분 최대 451MB), 대상 앱을 포함한 전체 Pod 합계 약 739MB. 대상 앱 예산 1.2GB 대비 여유. 장애 시험은 에이전트가 없는 상태이며 U1 이후 전체 합계는 다시 재야 함 | - |
| cAdvisor 지표 수집 여부 | 수집됨(아니면 `kubectl top`으로 대체) | 수집됨. `kubectl top pods -A`는 "Metrics API not available"(metrics-server 미설치, 예상된 결과)이라 아래 대체 절차로 확인 | 통과 |

네임스페이스별 Pod 메모리(유휴, 2026-12-14, MB): kube-system 676, argocd 351, aiops 276, chaos-mesh 37, local-path-storage 8, 합계 약 1349.

**`kubectl top` 대체 절차**: metrics-server가 없으므로 Prometheus에서 네임스페이스별 `container_memory_working_set_bytes` 합계를 조회합니다. 결과 값의 단위는 바이트입니다.

```
kubectl -n aiops exec statefulset/prometheus -- wget -qO- 'http://localhost:9090/api/v1/query?query=sum%20by%20(namespace)(container_memory_working_set_bytes%7Bcontainer!%3D%22%22%7D)'
```

## 3. 백업과 복원 (NFR8.1)

`scripts/restore-check`를 실행합니다. 성공하면 테이블 목록, 행 수, pgvector 거리 질의가 일치한 것입니다. 이어서 `scripts/backup-db u0-check`로 `~/.aiops/backups/`에 파일이 생기는지 봅니다.

| 항목 | 기준 | 결과 | 날짜 |
|------|------|------|------|
| `restore-check` | 목록, 행 수, pgvector 질의 일치 | 통과. 새 클러스터에서 테이블 목록, 행 수, pgvector 거리 질의 일치, 종료 코드 0. 재생성 전 클러스터에서도 같은 결과 | 2026-12-14 |
| `backup-db` 저장 파일 | 파일 생성, 권한 600 | 통과. `backup-db u0-check` 종료 코드 0, `~/.aiops/backups/`에 파일 생성, 폴더 700, 파일 600 | 2026-12-14 |

## 4. Bedrock 호출 (NFR1.2, NFR7.7)

`scripts/check-bedrock`을 실행합니다. 막히면 같은 계정의 다른 Claude 모델이나 다른 리전을 쓰며, 다른 리전이면 NFR11도 함께 고칩니다.

| 항목 | 기준 | 결과 |
|------|------|------|
| 모델 ID | 기록 | us.anthropic.claude-haiku-4-5-20251001-v1:0 (리전 us-east-1, 2026-12-14) | |
| 소요 시간 | 20초 이내 | 4.6초 (통과) | |
| 성공 여부 | 성공 | 성공, `bash scripts/check-bedrock` 종료 코드 0 | |
| IAM 정책 | 모델 호출 권한만(`bedrock:InvokeModel` 등) | 충족. Bedrock 전용 IAM 사용자, 허용 권한은 `bedrock:InvokeModel`만. 리소스는 교차 리전 추론 프로필 1개와 us-east-1, us-east-2, us-west-2의 Haiku 4.5 파운데이션 모델 ARN 3개 (2026-12-14) |

## 5. 알림 지연 (NFR1.1)

`kubectl -n aiops create configmap alert-path-test-switch`로 테스트 알림을 켭니다. `kubectl -n aiops logs deploy/alert-receiver`의 `arrivedAt`와 `startsAt` 차이를 잽니다. 끝나면 ConfigMap을 지우고 5회 반복합니다. `for:` 대기와 평가 간격은 이 예산에 넣지 않습니다.

| 회차 | startsAt | arrivedAt | 지연(초) | 10초 이내 |
|------|----------|-----------|----------|-----------|
| 1 | (기록 안 함) | (기록 안 함) | 5.50 | 예 |
| 2 | (기록 안 함) | (기록 안 함) | 5.57 | 예 |
| 3 | (기록 안 함) | (기록 안 함) | 5.64 | 예 |
| 4 | (기록 안 함) | (기록 안 함) | 5.73 | 예 |
| 5 | (기록 안 함) | (기록 안 함) | 5.83 | 예 |

결과: 통과(5회 모두 10초 이내, 2026-12-14). 지연은 `arrivedAt - startsAt`이며 `group_wait` 5s와 일치합니다. 회차 사이에 180초 기다렸고, 매 회차 `alert-path-test-switch` ConfigMap을 지웠으며 지금은 남아 있지 않습니다.

## 6. 권한 확인 (NFR7.6)

```
kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-agent -n aiops
kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-executor -n aiops
kubectl auth can-i get secret/postgres-admin --as=system:serviceaccount:aiops:sa-evaluator -n aiops
```

| ServiceAccount | 기준 | 결과 |
|----------------|------|------|
| sa-agent | no | no (통과, 2026-12-15. ServiceAccount 존재 확인) |
| sa-executor | no | no (통과, 2026-12-15. ServiceAccount 존재 확인) |
| sa-evaluator | no | no (통과, 2026-12-15. ServiceAccount 존재 확인) |
| `scripts/check-secret-refs` | 통과 | 통과. "통과: Secret 참조가 표와 일치합니다", 종료 코드 0 (2026-12-15) |
| 로그와 화면에 비밀 값이 나오지 않음 | `secrets-apply` 출력 확인 | 통과. `secrets-apply` 재실행 출력에 Secret 이름과 키 이름만 나오고 비밀 값은 나오지 않음 (2026-12-15) |

## 7. 저장소 설정 (NFR7.2, NFR9.1)

| 항목 | 기준 | 결과 | 날짜 |
|------|------|------|------|
| secret scanning push protection | 켜짐(설정 화면 확인). 못 켜면 로컬 pre-commit 비밀 값 검사를 쓰고 기록 | 통과. GitHub 설정 화면에서 켜짐 확인 | 2026-12-15 |
| 첫 PR에서 CI 통과 | `ci` 워크플로의 `lint-test`와 `secret-scan` 통과 | 통과. PR #3에서 `lint-test`와 `secret-scan` 모두 통과 | 2026-12-15 |
| 브랜치 보호(Rulesets) | 첫 CI 통과 뒤 `lint-test`를 필수 검사로 지정. 못 쓰면 사람이 병합 전 CI 통과 확인 | 통과. 규칙 `protect-main`(Active, 대상: 기본 브랜치 main). 필수 검사 `lint-test`, `secret-scan`. PR 필수(승인 0명), force push 차단, 삭제 제한. Bypass list 비움(U1 태그 갱신 방식 결정 때 다시 검토). 비고: PR #3은 설정 전에 병합돼 실제 동작은 PR #4에서 확인함. 처음에 규칙 이름 3개(Block force pushes, Require a pull request before merging, Restrict deletions)를 필수 검사 목록에 잘못 넣어 PR #4 병합이 막혔고, 필수 검사에서 지운 뒤 체크박스 규칙으로만 켜서 해결함 | 2026-12-15 |
| 태그 갱신 방식 결정 | 1) 우회 허용 주체 2) 태그 갱신 PR 자동 병합 3) `deploy` 브랜치(팀 방식 변경이라 사람이 결정). 가능한 방식과 이유 기록 | U1에서 확인(U0에서 검증 불가). 이유: 태그를 갱신할 이미지 게시 워크플로가 아직 없고(`ci.yml`의 `build-and-tag`는 빈 자리), 우회 주체와 `deploy` 브랜치는 팀 방식을 바꾸는 사람의 결정이라 U0의 환경 확인으로 정할 수 없음. 미실행 | |
| GHCR 공개 전환 | U1의 첫 이미지 게시 때 패키지 가시성을 공개로 변경 | U1에서 확인(U0에서 검증 불가). 이유: 게시한 이미지가 없음. 대상 앱 이미지는 로컬 빌드 후 `kind load`만 했고 GHCR에 올리지 않음. 미실행 | |
| `repoURL` 실제 값으로 교체 | `example-owner` 없음 | 통과. `example-owner` 없음, `up`의 placeholder 검사가 같은 값을 확인 | 2026-12-15 |

## 8. 로그 조회와 대상 앱

| 항목 | 기준 | 결과 |
|------|------|------|
| Loki 로그 한 번 조회 | HTTP API 또는 logcli로 로그가 나옴 | 통과 (2026-12-16). 클러스터 안 loadgen Pod에서 `http://loki.aiops:3100/loki/api/v1/query_range?query={namespace="target-app"}` 호출, `status=success`, 로그 스트림 2개(payment-api 54줄, loadgen 46줄). 예시의 port-forward와 curl 방식은 쓰지 않았음 |
| 대상 앱 선택 | 기존 이커머스 MSA를 하루 안에 정상 구동하지 못하면 Online Boutique | 기존 이커머스 MSA로 결정 (2026-12-16). 서비스 3개(product-api, order-api, payment-api)와 MySQL 8.0, Redis, 부하 생성기를 구동. 이유: 모든 Pod가 Ready, 대상 앱 메모리 합계 약 293MB(최대 451MB)로 예산 1.2GB 안, 시나리오 (a)와 DB 장애를 주입할 서비스가 있음. 소요: 이미지 빌드와 kind 적재 4분 23초, MySQL 초기화 약 2분 40초(인증 방식 문제를 고치느라 MySQL을 한 번 더 재시작). 제한: 서비스 3개만 구동, `users`와 `products` 스키마는 추정, 원본과 다른 점은 `target-app/README.md` 참고. Online Boutique 전환은 필요 없었음 |
| 대상 앱 첫 동기화 | `argocd app sync target-app --core` 성공 | 통과 (2026-12-18). `feat/u0-local-env`가 PR #5로 `main`에 병합되고 CI가 통과한 뒤, WSL의 `kind-aiops` 컨텍스트에서 `argocd app sync target-app --core`를 실행함(argocd CLI v2.13.2는 `docs/u0-environment.md` 사전 준비 참고). 개정 `a0ada35`, Phase `Succeeded`, 동기화 1초, 리소스 13개(ServiceAccount, ConfigMap, Service 5개, Deployment 5개, StatefulSet 1개) 모두 `Synced`. 이어서 `target-app` Synced와 Healthy, Pod 6개 모두 Ready, Prometheus 알림 규칙 2개(`TargetAppHighErrorRate`, `TargetAppReplicasNotReady`)와 수집 대상 3개(`target-app` job, 모두 up), `scripts/smoke-target-app` 통과를 확인함. 비고: `--core`는 현재 컨텍스트의 네임스페이스에서 `argocd-cm`을 찾으므로 네임스페이스를 `argocd`로 지정한 임시 kubeconfig 사본(`kind-aiops` 한 컨텍스트만)으로 실행하고 실행 뒤 지움. `target-app`의 동기화 정책은 `Manual`이라 시험용 변경이 되돌려지지 않음 |

### 8단계 실행 기록 (2026-12-16)

환경: kind `aiops`, 네임스페이스 `target-app`. Prometheus 설정(수집 대상 `target-app`과 알림 규칙 2개)을 같은 방식으로 적용하고 Prometheus를 다시 시작함. 시험 동안 ArgoCD 컨트롤러를 replicas 0으로 멈췄다가(자동 동기화가 시험용 변경을 되돌리지 않게) 시험이 끝난 뒤 1로 되돌림.

| 시험 | 결과 |
|------|------|
| 지표 라벨 | `http_request_duration_seconds_count`에 `method`, `path`, `status_code` 라벨이 있고 `path`는 `/products/:id`처럼 라우트 틀로 나옴(ID 정규화). `/health`, `/readiness`, `/metrics` 요청은 빠짐. 라우트에 맞지 않는 요청은 `unmatched` |
| 기본 기능 | `scripts/smoke-target-app` 통과: 상품 목록과 상세, 주문 조회, 토큰 없는 결제 요청(401), 시험 토큰으로 결제 조회 성공 |
| 정상 상태 복구 판정 | 세 서비스 모두 30초 동안 "복구": Ready 1/1, 요청량 product 약 3.8, order 약 1.9, payment 약 1.9건/초, 5xx 0 |
| 시나리오 (a) 주입 | 15:39:23 `scripts/inject-scenario-a inject`(product-api v1 → v2-bad). 약 60초 뒤 `TargetAppHighErrorRate`(product-api)가 발생(`startsAt` 06:40:23Z)해 수신 Pod에 6초 뒤 도착 |
| Pod Ready만으로 판단하지 않는지 | 주입 중 `check-recovery product-api`: Ready 1/1인데 5xx 비율 0.43~0.50이라 **미복구**(종료 코드 1) |
| 롤백 | 15:43:38 `kubectl rollout undo deployment/product-api` 성공, 이미지 v1 확인(리비전 2개가 있어 가능) |
| 복구 판정(유지 시간) | 롤백 뒤 70초 기다렸다가 `check-recovery product-api --window 120`: 9회 모두 Ready 1/1, 요청량 3.5~3.7건/초, 5xx 0 → **복구** |
| DB 장애 감지 | 15:50:44 MySQL replicas 0. payment-api가 0/1이 되어 `TargetAppReplicasNotReady`(payment-api)가 발생. 같은 시각 `TargetAppHighErrorRate`가 product-api와 order-api에서 발생(수신 Pod 도착 06:51:47Z, `startsAt` 06:51:38Z). Ready에서 빠진 payment-api는 5xx가 아니라 Ready replica 부족 규칙으로 감지됨 |
| DB 복구 | MySQL 복구 뒤 `check-recovery`가 product-api와 payment-api에서 60초 동안 "복구" |
| 메모리 | 위 2단계 표 참고 |

### 병합 뒤 시나리오 (a) 재확인 (2026-12-18)

환경: kind `aiops`(WSL 재시작 뒤), `main` 병합 개정 `a0ada35`를 첫 동기화한 상태. Prometheus는 `main`의 설정으로 다시 시작함(`rollout restart statefulset/prometheus`). 이번에는 ArgoCD 컨트롤러를 멈추지 않았음(`target-app`이 `Manual` 동기화).

| 시험 | 결과 |
|------|------|
| 주입 | 14:15:01 KST(05:15:01Z) `scripts/inject-scenario-a inject`(product-api v1 → v2-bad), 롤아웃 완료 |
| 알림 발생과 도착 | `TargetAppHighErrorRate`(product-api) `activeAt` 05:15:23Z, `startsAt` 05:15:53Z, 수신 Pod 도착 05:16:08Z(`startsAt`부터 약 15초) |
| 미복구 판정 | 주입 중 `check-recovery product-api`(120초, 9회): 모두 Ready 1/1이고 요청량 3.73~3.82건/초, 5xx 비율 0.5000 → **미복구**(종료 코드 0이 아님. 15초 창으로 다시 실행해 비0 종료 확인) |
| 롤백 | 05:21:06Z `kubectl rollout undo deployment/product-api`, 05:21:08Z 완료, 이미지 `aiops-target/product-api:v1` 확인 |
| 복구 판정 | 롤백 70초 뒤 `check-recovery product-api --window 120`: 9회 모두 Ready 1/1, 요청량 3.78~3.82건/초, 5xx 0.0000 → **복구**(종료 코드 0) |
| 종료 뒤 상태 | `target-app` Synced와 Healthy, 활성 알림 0개 |

알림 도착 지연: 이번 재확인은 `startsAt`부터 약 15초로, 12월 16일 시험의 6초보다 길고 5단계 알림 경로 점검의 기준(10초 이내, `group_wait` 5s 포함)보다도 깁니다. 원인은 측정하지 않아 **추정**입니다. 이 설정에서는 알림이 `startsAt`에 해당하는 평가 시각(평가 간격 15초)에 Alertmanager로 보내지고, 거기서 `group_wait` 5초가 더해지므로 기대값은 약 5초입니다. 남는 약 10초의 후보는 (1) WSL을 다시 켠 직후라 Alertmanager나 수신 Pod의 응답이 느렸을 가능성, (2) Prometheus를 막 다시 시작해 첫 평가와 전송 시각이 평소와 달랐을 가능성, (3) `arrivedAt`이 수신 Pod의 기록 시각이라 웹훅 전달과 기록 지연이 들어간다는 점입니다. 확인하려면 같은 시험을 여러 번 반복하면서 Alertmanager가 받은 시각과 수신 Pod 도착 시각을 따로 기록해야 하며, 이번에는 하지 않았습니다.

**열린 질문 (U1 설계에서 결정)**: 대상 앱 알림(`TargetAppHighErrorRate`, `TargetAppReplicasNotReady`)에도 "발생 후 10초 이내 도착" 기준을 적용할지 정해지지 않았습니다. 지금 10초 기준은 알림 경로 점검용 테스트 알림에만 적용되며, 대상 앱 알림의 도착 지연은 6초(12월 16일)와 15초(12월 18일) 두 번만 있고 기준과 비교한 판정은 하지 않았습니다. 적용하면 평가 간격(15초), `group_wait`, 규칙의 `for`가 기준과 어떻게 맞물리는지 U1에서 같이 정해야 합니다.

미실행과 한계:
- 요청이 없는 서비스의 "판정 불가" 경로(종료 코드 3)는 시험하지 않음.
- payment-api의 DB 오류에 따른 5xx는 시험하지 않음(부하 생성기는 토큰 없는 요청 401만 보냄). payment-api의 DB 장애는 readiness 실패로 감지됨.
- 알림 기준(5xx 5% 초과, 0.5건/초 이상, 30초)과 복구 판정 기준(요청량 1건/초 이상, 5xx 비율 0.01 이하)은 합의된 값이 없어 임시 가정임.
- Prometheus 설정 변경(수집 대상 `target-app`과 알림 규칙 2개)은 이 기록 당시 `main`에 병합되기 전이라 클러스터에 직접 적용했음. 이 문장은 2026-12-18에 해소됨: `feat/u0-local-env`가 PR #5로 `main`에 병합되었고 `platform` 앱이 `main`의 `prometheus-config`와 `prometheus-rules`를 반영한 것을 확인했으며, `target-app` 첫 동기화도 마쳤음(위 8단계 첫 동기화 행과 "병합 뒤 시나리오 (a) 재확인" 참고).
- `restore-check`, `check-bedrock` 등 앞 단계는 이번에 다시 실행하지 않음.

자동 테스트 (2026-12-16, 대상 앱 구현 뒤): `.venv\Scripts\python.exe -m pytest tests/u0 -q --cov=tools/aiops_env` 27개 통과, 건너뜀 0개, 라인 커버리지 90.57%(기준 80%). `ruff check`와 `ruff format --check`도 통과. 이전 기록에는 1개 건너뜀이 있었으나 이번에는 건너뛴 테스트가 없음. `scripts/check-secret-refs`도 통과.
